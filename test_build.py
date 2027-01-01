# SPDX-License-Identifier: MIT
"""Synthetic fixtures only. Run python -m unittest -v."""
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import build


def synthetic_font():
    data = bytearray(274528)
    struct.pack_into(">8sII", data, 0, b"FONTbfn1", len(data), 11)
    struct.pack_into(">4sI", data, 32, b"INF1", 32)
    struct.pack_into(">4sIHH", data, 64, b"WID1", 4096, 0, 2038)
    struct.pack_into(">4sI4H", data, 4160, b"MAP1", 8192, 3, 0x8000, 0x87f6, 2039)
    struct.pack_into(">4sI4HI5H", data, 12352, b"GLY1", 262176,
                     0, 2038, 16, 16, 262144, 0, 32, 64, 512, 1024)
    for i in range(2039):
        struct.pack_into(">HH", data, 4176 + 4 * i, 0x8000 + i, i)
        data[77 + 2 * i] = 16
    # Distinct solid I4 tiles immediately before and after both page breaks.
    for i, value in ((0, 1), (881, 2), (882, 3), (1763, 4), (1764, 5), (2038, 6)):
        row, col = divmod(i, 32)
        for y in range(2):
            offset = 12384 + (row * 2 + y) * 2048 + col * 64
            data[offset:offset + 64] = bytes([value * 17]) * 64
    return bytes(data)


class FontTests(unittest.TestCase):
    def test_fullwidth_tilde_is_a_centered_wave(self):
        import hashlib
        import font24
        try:
            face = build.rounded_font()
        except ValueError:
            self.skipTest("Requires Windows YouYuan")
        with tempfile.TemporaryDirectory() as tmp:
            charset = Path(tmp) / "chars.txt"
            charset.write_text("～", encoding="utf8")
            with patch.object(font24, "CHARSET", hashlib.sha256("～".encode()).hexdigest()):
                for hd in (False, True):
                    image = font24.mask_renderer(face, charset, hd)(0)
                    size = image.width
                    left, top, right, bottom = image.point(lambda v: 255 if v > 100 else 0).getbbox()
                    self.assertGreater(top, size // 4)
                    self.assertLess(bottom, size * 3 // 4)
                    def peak(x):
                        return max(range(size), key=lambda y: image.getpixel((x, y)))
                    self.assertGreater(abs(peak(size // 4) - peak(3 * size // 4)), size // 16)

    def test_requires_youyuan(self):
        with tempfile.TemporaryDirectory() as tmp:
            font = Path(tmp) / "Fonts/SIMYOU.TTF"
            with patch.dict("os.environ", {"WINDIR": tmp}):
                with self.assertRaisesRegex(ValueError, "SIMYOU"):
                    build.rounded_font()
                font.parent.mkdir()
                font.touch()
                self.assertEqual(build.rounded_font(), font)

    def test_required_resources_never_downgrade(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(build, "HERE", root), patch.object(build, "rounded_font"):
                for name in ("char_list.txt", "Wii.zip"):
                    with self.assertRaisesRegex(ValueError, name):
                        build.build(root, root, root)
                    self.assertFalse((root / "SPM-ZH").exists())
                    (root / name).touch()

    def test_cli_only_offers_hd(self):
        import contextlib
        import io
        for option in ("--font-size", "--ttf", "--rounded"):
            with patch("sys.argv", ["build.py", "--game", ".", "--zh", ".", option, "16"]), \
                 contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                build.main()
            self.assertEqual(error.exception.code, 2)

    def render_fixture(self, source):
        # Simulate missing glyphs so synthetic BFN strokes can be measured.
        with patch("font24.rasterizer", return_value=lambda index: None):
            return build.font_data(source, Path("SIMYOU.TTF"), Path("char_list.txt"))

    def test_keyboard_ligatures_cannot_start_a_chinese_pair(self):
        for slot, first in ((12 * 64, 0xf7), (28 * 64, 0xf8)):
            self.assertEqual(build.encode(b"\x81\x40", {0x8140: slot}), bytes((first, 0xa0)))

    def test_all_printable_us_keys_use_the_same_font(self):
        # Include the two US custom symbols stored in the Ð and Þ positions.
        extra = "&Œœ¡¿ÀÁÄÇÈÉÌÍÐÑÒÓÖÙÚÜÞßàáâäçèéêëìíîïñòóôöùúûü".encode("cp1252")
        layout = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-/.!,?"
        keys = bytes(sorted(layout + extra))
        self.assertEqual(len(keys), 113)  # 114 cells including the space
        # A small, synthetic BFN with a direct array and sparse MAP1.
        us = bytearray(1024 + 65536)
        struct.pack_into(">4sI4H", us, 416, b"MAP1", 32, 2, 33, 33, 1)
        struct.pack_into(">4sI4H", us, 448, b"MAP1", 544, 3, 38, 252, len(keys)-1)
        struct.pack_into(">4sI4HI5H", us, 992, b"GLY1", 65568,
                         0, 161, 24, 24, 65536, 0, 21, 8, 512, 256)
        for i, code in enumerate(keys):
            if i:
                struct.pack_into(">HH", us, 464 + (i - 1) * 4, code, i)
            us[76 + 2*i:78 + 2*i] = bytes((4, 16))
            # An 8x8 mark in the middle of every key, across several rows.
            y, x = divmod(i, 21)
            pos = 1024 + (3*y + 1)*2048 + (3*x + 1)*32
            us[pos:pos+32] = b"\xff" * 32
        from keyboard_font import KEYS, extend
        size = 24
        base, _, _ = self.render_fixture(synthetic_font())
        font = extend(base.copy(), us)
        self.assertEqual(KEYS, keys)
        self.assertEqual(struct.unpack_from(">I", font, 8)[0], len(font))
        self.assertEqual(struct.unpack_from(">H", font, 74)[0], 2160)
        start = font.index(b"GLY1") + 32
        self.assertEqual(font[start:start+262144], base[12384:12384+262144])
        for key in range(2048, 2161):
            self.assertGreater(font[77 + key*2], 0)
            cols, rows = 512 // size, 1024 // size
            page, cell = divmod(key, cols * rows)
            y, x = divmod(cell, cols)
            offset = start + page * 262144 + (y*size//8)*2048 + (x*size//8)*32
            ink = [j for j in range(size) if any(
                font[offset + (j//8)*2048 + (j%8)*4 + k*32 + b]
                for k in range(size//8) for b in range(4))]
            self.assertTrue(ink, key)
            self.assertGreaterEqual(min(ink), 2)
            self.assertLess(max(ink), size - 1)

    def test_large_font_keeps_mapping_and_all_three_pages(self):
        font, table, encoding = self.render_fixture(synthetic_font())
        glyphs = struct.unpack("<2039H", table)
        for i in range(2039):
            self.assertEqual(glyphs[encoding[0x8000 + i]], i)
        self.assertEqual(struct.unpack_from(">II", font, 8), (798816, 4))
        self.assertEqual(len(font), 798816)
        self.assertEqual(struct.unpack_from(">I4HI5H", font, 12356),
                         (786464, 0, 2040, 24, 24, 262144, 0, 21, 42, 512, 1024))
        self.assertEqual(font[4154:4158], bytes(4))
        for i, value in ((0, 1), (881, 2), (882, 3), (1763, 4), (1764, 5),
                         (2038, 6), (2039, 0), (2040, 0)):
            page, cell = divmod(i, 882)
            y, x = divmod(cell, 21)
            start = 12384 + page * 262144 + y * 6144 + x * 96
            for row in range(24):
                offset = start + (row // 8) * 2048 + (row % 8) * 4
                line = b"".join(font[offset + j:offset + j + 4] for j in (0, 32, 64))
                ink = value if 3 <= row <= 22 else 0
                self.assertEqual(line, bytes([ink * 17]) * 9 + bytes([ink * 16, 0, 0]), (i, row))
            self.assertEqual(font[77 + 2 * i], 19 if i < 2039 else 0)

    def test_top_and_bottom_strokes_survive_draw_inset(self):
        source = bytearray(synthetic_font())
        # Two isolated horizontal strokes on opposite edges of the first cell.
        for y in range(16):
            pos = 12384 + (y // 8) * 2048 + (y % 8) * 4
            for block in (pos, pos + 32):
                source[block:block + 4] = bytes([255 if y in (0, 15) else 0]) * 4
        font, _, _ = self.render_fixture(source)
        rows = [font[12384 + y // 8 * 2048 + y % 8 * 4] for y in range(24)]
        self.assertEqual(rows[:3], [0, 0, 0])
        self.assertEqual(rows[23], 0)
        self.assertGreaterEqual(rows[3] >> 4, 12)
        self.assertGreaterEqual(rows[22] >> 4, 12)
        self.assertEqual(rows[10], 0)

    def test_long_dialogue_fits_without_changing_page_controls(self):
        font, _, _ = self.render_fixture(synthetic_font())
        advances = font[77:4154:2]
        # Nineteen cells including a comma. 24px advances overflow the town
        # speech bubble. Repeated punctuation must also fit the same measure.
        self.assertLessEqual(18 * advances[200] + advances[73], 380)
        self.assertLessEqual(51 * advances[75], 380)
        self.assertLessEqual(35 * advances[78], 380)
        self.assertLessEqual(20 * advances[200], 380)
        self.assertLessEqual(17 * advances[200] + 3 * advances[96] + advances[73], 380)
        self.assertLessEqual(26 * advances[71] + 6 * advances[75] + 6 * advances[200], 380)
        self.assertLessEqual(14 * advances[200] + 3 * (advances[84] + advances[85])
                             + 6 * advances[75] + advances[73], 380)
        self.assertGreater(advances[200], 16)

    def test_large_font_rejects_mismatched_character_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            charset = Path(tmp) / "wrong.txt"
            charset.write_text("X" * 2039, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "char_list"):
                build.font_data(synthetic_font(), Path("SIMYOU.TTF"), charset)


class TextureTests(unittest.TestCase):
    def test_prompt_fits_us_layout_and_excludes_the_duplicate_button(self):
        from PIL import Image
        from hd_pack import start_prompt
        mask = Image.new("RGBA", (948, 120))
        mask.paste("white", (12, 20, 275, 100))
        mask.paste("red", (300, 20, 946, 100))
        result = start_prompt(mask)
        self.assertEqual(result.width, result.height * 3)
        self.assertEqual(result.getchannel("A").getbbox()[2] - result.getchannel("A").getbbox()[0], 263)
        self.assertNotIn((255, 0, 0, 255), [pixel for _, pixel in result.getcolors()])

    def test_hd_pages_preserve_both_blank_cells_and_third_page_keys(self):
        from PIL import Image
        import xxhash
        from hd_pack import page_masks
        from font24 import PAGE, write_tile
        # Three different I4 pages, with a keyboard key outside ACG's range.
        buf = bytearray(3 * PAGE)
        for index in (1, 882, 1764, 2048):
            write_tile(buf, index, bytes(72) + bytes([15]) * 480 + bytes(24), start=0)
        source = Image.new("L", (2048, 4096), 255)
        pages = page_masks(buf, source, lambda index: None)
        for number, (name, mask) in enumerate(pages):
            expected = xxhash.xxh64_hexdigest(buf[number*PAGE:(number+1)*PAGE])
            self.assertEqual(name, f"tex1_512x1024_{expected}_0.png")
            self.assertEqual(mask.size, (2048, 4096))
            self.assertEqual(mask.getpixel((96 if number == 0 else 0, 48)), 255)
            self.assertIsNone(mask.crop((0, 0, 2048, 12)).getbbox())
            if number == 2:
                for index in (2039, 2040, 2048):
                    row, col = divmod(index - 1764, 21)
                    self.assertEqual(mask.getpixel((col*96+48, row*96+48)), 255 if index == 2048 else 0)
        self.assertEqual(number, 2)

    def test_unrecognized_hd_pack_is_rejected_before_writing(self):
        from hd_pack import read_pack
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pack = root / "Wii.zip"
            pack.write_bytes(b"unrelated archive")
            with self.assertRaisesRegex(ValueError, "HD pack"):
                read_pack(pack)
            self.assertEqual(list(root.iterdir()), [pack])

    def test_texture_targets_match_the_us_hud_and_title(self):
        from hd_pack import target_name
        self.assertEqual(target_name("tex1_216x56_0c757eca1097f76f_5.png"),
                         "tex1_216x56_ba664351672660cb_5.png")
        self.assertEqual(target_name("tex1_160x56_1cf0f4f651bc15be_5.png"),
                         "tex1_160x56_d999449f4e1f8a4b_5.png")
        self.assertEqual(target_name("tex1_360x184_a3923341d8a5f4d3_5.png"),
                         "tex1_360x184_a12eec40894a28da_5.png")
        menu = "tex1_128x32_48d95a810de7d0bb_14.png"
        self.assertEqual(target_name(menu), menu)
        for bad in ("../" + menu, "a/" + menu, "foo.dll"):
            with self.assertRaises(ValueError):
                target_name(bad)


class ConversionTests(unittest.TestCase):
    def test_crag_password_and_all_hints_match_the_us_keyboard(self):
        # ACG's five-character answer cannot be entered on the US keyboard.
        phrase = bytes.fromhex("895c 8d90 8949 89e4 834f")
        self.assertEqual(build.adapt(b"stg5_1_092_01", phrase, b"please"), b"please")
        prompt = build.adapt(b"nameent_04", b"old", b'Say "please"!')
        self.assertIn(b"please", prompt)
        self.assertIn(bytes.fromhex("8fac 8eca"), prompt)  # 小写
        for key in (b"stg5_1_092", b"stg5_1_093", b"stg5_1_094", b"stg5_1_096"):
            hint = b"<p>\n" + phrase + b"\n<wait 250>\n<k>"
            self.assertEqual(build.adapt(key, hint, b"US"), hint.replace(phrase, b"please"))
        self.assertEqual(build.adapt(b"other", phrase, b"US"), phrase)
        self.assertEqual(build.adapt(b"nameent_05", b"other", b"US"), b"other")

    def test_crag_three_submissions_are_an_instruction(self):
        # 说三遍『请告诉我吧』？ → 每次都输入『please』！
        hint = bytes.fromhex("8959 8e4f 95d5 8177 895c 8d90 8949 89e4 834f 8178 8148")
        expected = bytes.fromhex("848f 8e9f 9373 89ad 93fc 8177") + b"please" + bytes.fromhex("8178 8149")
        self.assertEqual(build.adapt(b"stg5_1_094", hint, b"US"), expected)

    def test_crag_reward_corrects_typos_without_changing_the_block_sequence(self):
        # 会回告 → 会告, 请以以下 → 请按以下
        self.assertEqual(build.adapt(b"stg5_1_095", bytes.fromhex("89ef 89f1 8d90"), b"US"),
                         bytes.fromhex("89ef 8d90"))
        steps = b"\n<k>\n<p>\nA<wait 250>B<wait 250>C\n<k>"
        self.assertEqual(build.adapt(b"stg5_1_095_02", bytes.fromhex("895c 88c8 88c8 89ba") + steps, b"US"),
                         bytes.fromhex("895c 88c2 88c8 89ba") + steps)

    def test_wire_bijection_and_legacy_pairs(self):
        codes = {0x81A0: 1, 0x81A1: 2}
        codes.update({0x9000 + i: g for i, g in enumerate([0] + list(range(3, 66)))})
        table, encoding = build.wire_table(codes)
        self.assertEqual(build.encode(b"\x81\xa0", encoding), b"\x81\xa0")
        for code, glyph in codes.items():
            a, b = build.encode(code.to_bytes(2, "big"), encoding)
            self.assertIn(a, range(128, 160))
            self.assertIn(b, range(160, 224))
            self.assertEqual(table[(a - 128) * 64 + b - 160], glyph)

    def test_duplicate_keys_follow_us_order(self):
        us = b"a\0one\0b\0two\0a\0three\0\0"
        zh = b"b\0B\0a\0A\0a\0C\0\0"
        self.assertEqual(build.convert(us, zh, {}), (b"a\0A\0b\0B\0a\0C\0\0", 3))

    def test_token_kinds(self):
        self.assertEqual(build.adapt(b"k", b"%s %d", b"<NUM><S> <AN_ITEM>"),
                         b"<AN_ITEM> <NUM>")
        for text in (b"%s", b"%s %d %s", b"%d %s"):
            with self.assertRaises(ValueError):
                build.adapt(b"k", text, b"%s %d")

    def test_reject_missing_extra_and_oversized(self):
        for source in (b"", b"a\0x\0b\0y\0", b"a\0too long\0"):
            with self.assertRaises(ValueError):
                build.convert(b"a\0x\0\0", source, {})

    def test_encoding_rejects_corrupt_input(self):
        self.assertEqual(build.encode(b"", {}), b" ")
        for bad in (b"\x81", b"\x81\xa0"):
            with self.assertRaises(ValueError):
                build.encode(bad, {})

    def test_manifest_is_enforced(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test"
            path.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Version mismatch"):
                build.checked(path, "0" * 64)

    def test_never_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "SPM-ZH").mkdir()
            with self.assertRaisesRegex(ValueError, "overwrite"):
                build.build(root, root, root)

    def test_missing_plugin_leaves_no_partial_mod(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "char_list.txt").touch()
            (root / "Wii.zip").touch()
            with patch.object(build, "rounded_font"), patch("hd_pack.read_pack"), \
                 patch("hd_pack.prepare", return_value={str(i): b"" for i in range(24)}), \
                 patch.object(build, "load_inputs", return_value=({}, {})), \
                 patch.object(build, "generate", return_value={"files/font/papermarioset_US.bfn": b""}), \
                 patch.object(build, "HERE", root), \
                 self.assertRaisesRegex(ValueError, "Missing zh.dll"):
                build.build(root, root, root)
            self.assertEqual(sorted(f.name for f in root.iterdir()), ["Wii.zip", "char_list.txt"])


if __name__ == "__main__":
    unittest.main()
