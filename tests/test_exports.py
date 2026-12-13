from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from examples.make_demo import generate
from pvmanager_mcp.exports import compare, inspect_export, inventory, load_exports


class ExportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "demo"
        generate(self.root)
        self.base = self.root / "base.sav"
        self.data = load_exports([f"{x}={self.root / (x + '.sav')}" for x in ("base", "copy", "change")])

    def test_digest(self):
        before = self.base.read_bytes()
        result = inspect_export(self.base)
        self.assertEqual(result.sha256, sha256(before).hexdigest())
        self.assertTrue(result.exch_marker)
        self.assertEqual(self.base.read_bytes(), before)

    def test_same_size_revision(self):
        diff = compare(self.data["base"], self.data["change"])
        self.assertFalse(diff["same_sha256"])
        self.assertEqual(diff["size_delta_bytes"], 0)

    def test_duplicate_group(self):
        self.assertEqual(inventory(self.data)["duplicate_groups"], [["base", "copy"]])

    def test_changed_marker(self):
        self.base.write_bytes(b"a" * 36)
        self.assertEqual(inventory({"x": inspect_export(self.base)})["without_exch_marker"], ["x"])

    def test_negative_size_delta(self):
        self.base.write_bytes(b"X" * 36)
        self.assertEqual(compare(self.data["copy"], inspect_export(self.base))["size_delta_bytes"], -2)

    def test_no_overwrites(self):
        with self.assertRaises(FileExistsError):
            generate(self.root)

    def test_small(self):
        self.base.write_bytes(b"X" * 35)
        with self.assertRaises(ValueError):
            inspect_export(self.base)

    def test_too_large(self):
        with patch("pvmanager_mcp.exports.MAX_BYTES", 37), self.assertRaises(ValueError):
            inspect_export(self.base)

    def test_multichunk(self):
        self.base.write_bytes(bytes(1024 * 1024 + 66))
        self.assertEqual(inspect_export(self.base).sha256, sha256(self.base.read_bytes()).hexdigest())

    def test_suffix(self):
        with self.assertRaises(ValueError):
            inspect_export(self.base.with_suffix(".xml"))

    def test_alias(self):
        for key in ["Bad", "", "../dir", "x" * 33, "a b"]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                load_exports([f"{key}={self.base}"])

    def test_repeated_alias(self):
        with self.assertRaises(ValueError):
            load_exports([f"x={self.base}"] * 2)

    def test_limit(self):
        with self.assertRaises(ValueError):
            load_exports([f"x{n}={self.base}" for n in range(33)])

    def test_unc(self):
        with self.assertRaises(ValueError):
            inspect_export(Path("//host/share/data.sav"))

    def test_link(self):
        alias = self.root / "alias.sav"
        try:
            alias.symlink_to(self.base)
        except OSError:
            self.skipTest("Symlink creation unavailable")
        with self.assertRaises(ValueError):
            inspect_export(alias)

    def test_directory(self):
        path = self.root / "dir.sav"
        path.mkdir()
        with self.assertRaises(ValueError):
            inspect_export(path)
