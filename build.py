"""Build an offline SPM-ZH overlay. No game files are included in this project."""
# SPDX-License-Identifier: MIT
import argparse
from collections import defaultdict, deque
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ENGINE = "587f2c87ff74f0961e08309c1e18feb6ba4f2a557649f4523552973959884c7c"
SDK = "b49e285cb6951387da01e9dda829eaa5b6d8d191bc20e63bf9ee0ffaef6be751"
GLYPHS = 2039
TOKEN = re.compile(rb"%[0-9.]*[ds]|<(?:NUM|ITEM|AN_ITEM)>")
PRINTF = re.compile(rb"%[0-9.]*[ds]")


def checked(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Version mismatch: {path} (expected SHA-256 {expected})")
    return data


def load_inputs(game, zh):
    with (game / "Disc/DATA/sys/boot.bin").open("rb") as stream:
        if stream.read(8) != b"R8PE01\0\0":
            raise ValueError("Requires R8PE01 Rev 0")
    checked(game / "engine/engine_usa.dll", ENGINE)
    manifest = json.loads((HERE / "inputs.json").read_text(encoding="utf-8"))
    return [{name: checked(root / name, digest) for name, digest in manifest[key].items()}
            for key, root in (("game", game / "Disc/DATA/files"), ("zh", zh))]


def wire_table(mapping):
    """Retain legacy two-byte names where the old byte pair fits our alphabet."""
    size = len(mapping)
    slots = [None] * size
    for code, glyph in mapping.items():
        hi, lo = divmod(code, 256)
        index = (hi - 128) * 64 + lo - 160
        if 128 <= hi < 160 and 160 <= lo < 224 and index < size:
            slots[index] = glyph
    free = iter(sorted(set(range(size)).difference(slots)))
    table = [next(free) if x is None else x for x in slots]
    if sorted(table) != list(range(size)):
        raise ValueError("Non-bijective font map")
    inverse = {glyph: slot for slot, glyph in enumerate(table)}
    return table, {code: inverse[glyph] for code, glyph in mapping.items()}


def font_data(original, font_size=16, ttf=None, charset=None):
    if len(original) != 274528 or original[:8] != b"FONTbfn1":
        raise ValueError("Unsupported BFN")
    mapping = dict(struct.iter_unpack(">HH", original[4176:4176 + GLYPHS * 4]))
    if len(mapping) != GLYPHS or set(mapping.values()) != set(range(GLYPHS)):
        raise ValueError("Unexpected MAP1")
    table, encoding = wire_table(mapping)
    font = bytearray(original)
    # Two unused 16x16 cells become blank glyphs for prefix and US metrics.
    for offset in (74, 12362):
        struct.pack_into(">H", font, offset, GLYPHS + 1)
    font[4154:4158] = bytes(4)
    packed = struct.pack(f"<{GLYPHS}H", *table)
    if font_size == 24:
        from font24 import enlarge
        font = enlarge(font, GLYPHS, ttf, charset)
        packed = b"ZH24" + packed
    elif font_size != 16 or ttf or charset:
        raise ValueError("Custom fonts require --font-size 24")
    return font, packed, encoding


def encode(data, mapping):
    out = bytearray()
    stream = iter(data)
    for first in stream:
        if first < 128:
            out.append(first)
            continue
        second = next(stream, None)
        if second is None:
            raise ValueError("Truncated two-byte character")
        code = first * 256 + second
        if code not in mapping:
            raise ValueError(f"Unmapped code {code:#06x}")
        lead, trail = divmod(mapping[code], 64)
        out.extend((128 + lead, 160 + trail))
    return bytes(out) or b" "  # empty entries can stop the message driver


def adapt(key, value, us):
    # CP932 provides reversible character boundaries, not semantic Chinese text.
    s = value.decode("cp932")
    if s.encode("cp932") != value:
        raise ValueError("CP932 alias")
    s = s.replace("<<k>", "<k>").replace("<scrl_auto\n", "<p>\n").replace("\n>", "\n")
    s = s.translate(str.maketrans({"＿": "", "･": "・", "」": "』", "…": "・・・", "、": "，"}))
    s = re.sub(r"(?<=%s)<![^>]+>", "", s)
    if key == b"shop_009":
        s = s.replace("『%s』\n", "")
    elif key == b"foodnavi_006":
        s = re.sub(r"\n『%s』(?=[^%]*$)", "", s)
    elif key == b"ura_cardshop_028":
        # Move the card label ahead of the purchase price (%s before %d).
        s = re.sub(r"([^\n]*%d[^\n]*)\n(.*?)(『%s』[^\n]*)", r"\3\n\1\2", s)
    elif key == b"stg7_2_133_2_005":
        # The US event passes damage before the target name.
        s = re.sub(r"[^\n]*%s\n([^\n]*%d[^\n]*)", r"\1\n（%s）", s)
    elif key == b"minigame_rank_01":
        s = us.decode("ascii")
    if s.count("<") != s.count(">"):
        raise ValueError("Unbalanced markup")
    tokens = TOKEN.findall(us)
    nums = deque(t for t in tokens if t.endswith(b"d") or t == b"<NUM>")
    items = deque(t for t in tokens if t.endswith(b"s") or t in (b"<ITEM>", b"<AN_ITEM>"))

    def substitute(match):
        queue = nums if match[0].endswith(b"d") else items
        if not queue:
            raise ValueError("Extra placeholder")
        return queue.popleft()

    result = TOKEN.sub(substitute, s.replace("\n\n", "\n").encode("cp932"))
    if nums or items or PRINTF.findall(result) != PRINTF.findall(us):
        raise ValueError("US format string mismatch")
    return result


def records(data):
    fields = data.split(b"\0")
    return [(k, v) for k, v in zip(fields[::2], fields[1::2]) if k]


def convert(us, zh, mapping):
    translations = defaultdict(deque)
    for key, value in records(zh):
        if key == b"an2_04_\x83\xb6\x94b":
            key = b"an2_04_O0c0q0"
        translations[key].append(value)
    buf = bytearray()
    rows = records(us)
    for key, template in rows:
        if not translations[key]:
            raise ValueError(f"Missing entry {key!r}")
        try:
            text = adapt(key, translations[key].popleft(), template)
            buf.extend(key + b"\0" + encode(text, mapping) + b"\0")
        except ValueError as error:
            raise ValueError(f"{key!r}: {error}") from error
    buf.append(0)
    if any(translations.values()) or len(buf) > len(us):
        raise ValueError("Extra messages or US size limit exceeded")
    return buf, len(rows)


def generate(us, zh, font_size=16, ttf=None, charset=None):
    font, table, mapping = font_data(zh["font/papermarioset_JPN.bfn"], font_size, ttf, charset)
    output = {"glyphs.bin": table, "files/font/papermarioset_US.bfn": font}
    total = 0
    for path, original in us.items():
        data, count = convert(original, zh[path.replace("/US/", "/JP/")], mapping)
        output["files/" + path] = data
        total += count
    if total != 8527:
        raise ValueError(f"Unexpected message count: {total}")
    for name in ("filesel", "nameent", "pause"):
        output[f"files/win/us/{name}.tpl"] = zh[f"win/jp/{name}.tpl"]
    return output


def plugin(game, work, compile_source):
    if not compile_source:
        path = HERE / "zh.dll"
        if not path.is_file():
            raise ValueError("Missing zh.dll. Use the release kit or --compile in an x64 Native Tools prompt.")
        return checked(path, "9844cdf688a19f74d90e2d944ef91dcec5c59526506cb4eb0426e254bd26aa98")
    checked(game / "mod-sdk/spm_mod_api.h", SDK)
    compiler = shutil.which("cl.exe")
    if not compiler:
        raise ValueError("Run in x64 Native Tools Command Prompt for VS 2022")
    subprocess.run([compiler, "/nologo", "/O2", "/W4", "/MT", "/LD",
                    "/I" + str(game / "mod-sdk"), str(HERE / "zh.c"),
                    "/link", "/MACHINE:X64", "/OUT:zh.dll", "/Brepro"], cwd=work, check=True)
    return (work / "zh.dll").read_bytes()


def build(game, zh, output, compile_source=False, check=False, font_size=16, ttf=None, charset=None):
    target = output / "SPM-ZH"
    if not check and target.exists():
        raise ValueError(f"Refusing to overwrite {target}. Choose a new --output directory.")
    data = generate(*load_inputs(game, zh), font_size, ttf, charset)
    print(f"OK: 10 message files, 8527 entries, 2039 glyphs ({font_size}x{font_size}), 3 menu resources")
    if check:
        return
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        work = Path(tmp).resolve()
        data["code/zh.dll"] = plugin(game, work, compile_source)
        for name, payload in data.items():
            path = work / "SPM-ZH" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload)
        (work / "SPM-ZH").rename(target)
    print(f"Built: {target.resolve()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", required=True, type=Path, help="New Super Paper Bros. root")
    parser.add_argument("--zh", required=True, type=Path, help="Extracted R8PC01 files directory")
    parser.add_argument("--output", type=Path, default=Path("out"), help="Parent of SPM-ZH")
    parser.add_argument("--check", action="store_true", help="Validate and convert in memory only")
    parser.add_argument("--compile", action="store_true", help="Compile zh.c with MSVC x64")
    parser.add_argument("--font-size", type=int, choices=(16, 24), default=16,
                        help="Glyph cell size (default: 16). 24 uses three texture pages.")
    parser.add_argument("--ttf", type=Path, help="Optional local font for 24px mode (requires Pillow)")
    parser.add_argument("--charset", type=Path, help="ACG char_list.txt matching the original BFN, for --ttf")
    args = parser.parse_args()
    try:
        build(args.game.resolve(), args.zh.resolve(), args.output.resolve(), args.compile, args.check,
              args.font_size, args.ttf, args.charset)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Error: {exc}")


if __name__ == "__main__":
    main()
