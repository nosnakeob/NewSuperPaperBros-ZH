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
    def test_legacy_font_stays_byte_compatible(self):
        source = synthetic_font()
        font, table, _ = build.font_data(source)
        expected = bytearray(source)
        expected[74:76] = expected[12362:12364] = b"\x07\xf8"
        self.assertEqual(font, expected)
        self.assertEqual(len(table), 4078)

    def test_large_font_keeps_mapping_and_all_three_pages(self):
        source = synthetic_font()
        _, old_table, old_encoding = build.font_data(source)
        font, table, encoding = build.font_data(source, 24)
        self.assertEqual(encoding, old_encoding)
        self.assertEqual(table, b"ZH24" + old_table)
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
        font, _, _ = build.font_data(source, 24)
        rows = [font[12384 + y // 8 * 2048 + y % 8 * 4] for y in range(24)]
        self.assertEqual(rows[:3], [0, 0, 0])
        self.assertEqual(rows[23], 0)
        self.assertGreaterEqual(rows[3] >> 4, 12)
        self.assertGreaterEqual(rows[22] >> 4, 12)
        self.assertEqual(rows[10], 0)

    def test_long_dialogue_fits_without_changing_page_controls(self):
        font, _, _ = build.font_data(synthetic_font(), 24)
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

    def test_partial_custom_font_arguments_fail_before_conversion(self):
        for ttf, charset in ((Path("test.ttf"), None), (None, Path("chars.txt"))):
            with self.assertRaisesRegex(ValueError, "--charset"):
                build.font_data(synthetic_font(), 24, ttf, charset)

    def test_large_font_rejects_mismatched_character_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            charset = Path(tmp) / "wrong.txt"
            charset.write_text("X" * 2039, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "char_list"):
                build.font_data(synthetic_font(), 24, Path("test.ttf"), charset)


class ConversionTests(unittest.TestCase):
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
            with patch.object(build, "load_inputs", return_value=({}, {})), \
                 patch.object(build, "generate", return_value={}), \
                 patch.object(build, "HERE", root), \
                 self.assertRaisesRegex(ValueError, "Missing zh.dll"):
                build.build(root, root, root)
            self.assertEqual(list(root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
