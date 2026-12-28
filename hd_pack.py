"""Offline importer for the optional Dolphin-format Chinese texture pack."""
# SPDX-License-Identifier: MIT
import hashlib
import io
import re
import zipfile

from font24 import COLS, PAGE, ROWS
from keyboard_font import FIRST, KEYS

PACK_SHA256 = "46fcc7eec1785131f395cfa0cfbbad925f9eab523a4a2b7cc5585efa97c6d875"
FONT = "tex1_512x1024_907769d8e6da34b4_0.png"
# Target IDs come from R8PE01 Rev 0's wicon.tpl and lyt/title.bin.us.
US = {
    "216x56_0c757eca1097f76f_5": "216x56_ba664351672660cb_5",  # score
    "160x56_1cf0f4f651bc15be_5": "160x56_d999449f4e1f8a4b_5",  # coins
    "360x184_a3923341d8a5f4d3_5": "360x184_a12eec40894a28da_5",  # logo
    "355x180_13580071a9cb9fbe_5": "360x184_f5456a0c358cb1bc_2",  # shadow
    "237x30_7c8076f608498a36_5": "144x48_5c874deba225828e_2",  # start prompt
}


def target_name(name):
    match = re.fullmatch(r"tex1_(\d+x\d+_[0-9a-f]{16}_\d+)\.png", name)
    if not match:
        raise ValueError("Unexpected HD pack entry")
    return f"tex1_{US.get(match[1], match[1])}.png"


def read_pack(path):
    # Check the exact original archive before opening or decoding any entry.
    if path.stat().st_size != 3198363:
        raise ValueError("Expected the original HD pack (Wii.zip), without repacking")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PACK_SHA256:
        raise ValueError("Unrecognized HD pack: verify the SHA-256 of Wii.zip")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        return {target_name(name): archive.read(name) for name in archive.namelist()}


def start_prompt(mask):
    """US draws the ② icon separately. Fit only 请按下 in its 144:48 slot."""
    from PIL import Image, ImageChops, ImageFilter
    words = mask.crop((0, 0, 289, 120))
    alpha = words.getchannel("A")
    ink = ImageChops.multiply(words.getchannel("G"), alpha)
    # Remove the adjacent glyph's shadow while preserving the black outline.
    words.putalpha(ImageChops.darker(alpha, ink.filter(ImageFilter.MaxFilter(17))))
    result = Image.new("RGBA", (360, 120))
    result.paste(words, (52, 0))
    return result


def cell_mask(page, col, row):
    """Read one 24px GX I4 tile as ink levels, including side bearings."""
    from PIL import Image
    base = row * 6144 + col * 96
    pixels = bytearray()
    for y in range(24):
        pos = base + (y // 8) * 2048 + (y % 8) * 4
        for block in (pos, pos + 32, pos + 64):
            for v in page[block:block+4]:
                pixels.extend(((v >> 4) * 17, (v & 15) * 17))
    return Image.frombytes("L", (24, 24), bytes(pixels))


def page_masks(font, source, render=None):
    """Bind high resolution ink to the exact 24px pages used by the plugin."""
    from PIL import Image
    try:
        from xxhash import xxh64_hexdigest
    except ImportError as exc:
        raise ValueError("For --hd-pack at 24px install xxhash: python -m pip install xxhash") from exc
    atlas = memoryview(font)[-3 * PAGE:]
    for number in range(3):
        page = atlas[number * PAGE:(number + 1) * PAGE]
        high = Image.new("L", (2048, 4096))
        for local in range(COLS * ROWS):
            index = number * COLS * ROWS + local
            if index >= FIRST + len(KEYS):
                break
            row, col = divmod(local, COLS)
            cell = cell_mask(page, col, row)
            bounds = cell.getbbox()
            if not bounds:
                continue  # includes the zero-width control cells
            # Follow the final BFN's geometry, including punctuation, the
            # two-row top inset and the keyboard additions on the last page.
            if index >= FIRST:
                ink = cell
            else:
                ink = render(index) if render else None
                if ink is None:
                    y, x = divmod(index, 32)
                    ink = source.crop((x*64, y*64, x*64+64, y*64+64))
            left, top, right, bottom = bounds
            ink = ink.crop(ink.getbbox() or (0, 0, ink.width, ink.height))
            ink = ink.resize(((right-left)*4, (bottom-top)*4), Image.Resampling.LANCZOS)
            high.paste(ink, (col*96 + left*4, row*96 + top*4))
        yield f"tex1_512x1024_{xxh64_hexdigest(page)}_0.png", high


def png_bytes(image):
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def prepare(textures, font, size, ttf, charset):
    try:
        from PIL import Image
    except ImportError as exc:
        raise ValueError("For --hd-pack install Pillow: python -m pip install Pillow") from exc
    prompt = target_name("tex1_237x30_7c8076f608498a36_5.png")
    with Image.open(io.BytesIO(textures[prompt])) as image:
        textures[prompt] = png_bytes(start_prompt(image))
    if size == 24:
        from font24 import mask_renderer
        render = mask_renderer(ttf, charset, hd=True) if ttf else None
        with Image.open(io.BytesIO(textures.pop(FONT))) as original:
            for name, mask in page_masks(font, original.getchannel("A"), render):
                image = Image.new("RGBA", mask.size, "white")
                image.putalpha(mask)
                textures[name] = png_bytes(image)
    return {"textures/" + name: data for name, data in textures.items()}
