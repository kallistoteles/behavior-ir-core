"""Actual file-binding controls for shared source manifests."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from source_manifest import collect, retain, verify

class SourceManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="source-manifest-", dir="/var/tmp/behavior-ir-core036-v2/w039/tmp")
        self.root = Path(self.temp.name)
        (self.root / "input.rs").write_text("pub fn value() -> u8 { 1 }\n")
        self.output = self.root / "evidence"
        self.output.mkdir()
    def tearDown(self):
        self.temp.cleanup()
    def test_equal_inputs_reuse_one_exact_manifest_and_changed_source_is_rejected(self):
        refs = collect(self.root, ["input.rs"])
        first = retain(self.output, refs)
        second = retain(self.output, refs)
        self.assertEqual(first, second)
        self.assertEqual(len(list(self.output.iterdir())), 1)
        self.assertEqual(json.loads((self.output / first["path"]).read_bytes()), refs)
        verify(self.root, self.output, first)
        (self.root / "input.rs").write_text("pub fn value() -> u8 { 2 }\n")
        with self.assertRaisesRegex(ValueError, "SourceInputChanged"):
            verify(self.root, self.output, first)
        replacement = retain(self.output, collect(self.root, ["input.rs"]))
        self.assertNotEqual(replacement["sha256"], first["sha256"])
    def test_mutated_shared_manifest_is_never_overwritten_or_accepted(self):
        refs = collect(self.root, ["input.rs"])
        bound = retain(self.output, refs)
        target = self.output / bound["path"]
        target.write_bytes(b"[]\n")
        with self.assertRaisesRegex(ValueError, "SourceManifestIdentity"):
            retain(self.output, refs)
        with self.assertRaisesRegex(ValueError, "SourceManifestIdentity"):
            verify(self.root, self.output, bound)
        self.assertEqual(target.read_bytes(), b"[]\n")
    def test_escape_missing_and_duplicate_inputs_fail(self):
        for invalid in ["../outside", "/outside", "parameters.bin"]:
            with self.assertRaises(ValueError):
                collect(self.root, [invalid])
        with self.assertRaises(FileNotFoundError):
            collect(self.root, ["missing.rs"])
        with self.assertRaisesRegex(ValueError, "DuplicateSourceInput"):
            collect(self.root, ["input.rs", "input.rs"])

if __name__ == "__main__":
    unittest.main()
