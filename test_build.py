# SPDX-License-Identifier: MIT
"""Synthetic fixtures only. Run python -m unittest -v."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import build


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
