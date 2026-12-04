"""Exercise the actual Python tar/xz writer before partial artifacts are retired."""
import hashlib
import os
from pathlib import Path
import tempfile
import unittest

import preserve_failed_core083 as archive


class TransportTests(unittest.TestCase):
    def test_complete_real_xz_roundtrip_and_changed_identity_refusal(self):
        with tempfile.TemporaryDirectory(dir=archive.P / 'tmp', prefix='failed-core083-control-') as name:
            root = Path(name)
            source = root / 'sample.o'
            raw = b'\x7fELF' + bytes(range(256)) * 4
            source.write_bytes(raw)
            row = dict(path=str(source), relative='sample.o', bytes=len(raw),
                       sha256=hashlib.sha256(raw).hexdigest(), mode=0o600,
                       uid=os.getuid(), gid=os.getgid(), mtime_ns=1)
            target = root / 'full.tar.xz'
            archive.write_transport(target, [row])
            archive.verify_transport(target, [row], compare_originals=True)
            archive.verify_transport(target, [row], compare_originals=False)
            with self.assertRaises(ValueError):
                archive.verify_transport(target, [{**row, 'sha256': '0' * 64}], compare_originals=True)
            self.assertEqual(source.read_bytes(), raw)


if __name__ == '__main__':
    unittest.main()
