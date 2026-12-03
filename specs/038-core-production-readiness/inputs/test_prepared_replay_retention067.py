"""Complete-container and omission controls for the scoped066/067 evidence package."""
import copy
import hashlib
import io
import tempfile
import tarfile
import unittest
from pathlib import Path
from unittest.mock import patch

from prepared_replay_retain067 import guarded, validate

P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sha = lambda raw: hashlib.sha256(raw).hexdigest()


class Retention(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='retention067-test-', dir=P / 'tmp')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.manifest = dict(entries=[], members=[])
        with tarfile.open(self.root / 'inputs.tar.xz', 'w:xz') as tar:
            for name, raw in [('a', b'alpha'), ('b', b'beta')]:
                member = 'blobs/' + sha(raw)
                info = tarfile.TarInfo(member)
                info.size = len(raw)
                tar.addfile(info, io.BytesIO(raw))
                self.manifest['members'].append(dict(name=member, bytes=len(raw), sha256=sha(raw)))
                self.manifest['entries'].append(dict(path=str(self.root / ('original-' + name)),
                    archive_member=member, bytes=len(raw), sha256=sha(raw), mode=0o600))
        raw = (self.root / 'inputs.tar.xz').read_bytes()
        self.manifest.update(archive_bytes=len(raw), archive_sha256=sha(raw))

    def test_complete_archive_is_historical_without_original_paths(self):
        validate(self.root, self.manifest)

    def test_omitted_entry_and_omitted_member_reject(self):
        for both in [False, True]:
            changed = copy.deepcopy(self.manifest)
            changed['entries'].pop()
            if both:
                changed['members'].pop()
            with self.assertRaises((AssertionError, ValueError)):
                validate(self.root, changed)

    def test_duplicate_restoration_path_rejects(self):
        changed = copy.deepcopy(self.manifest)
        changed['entries'][1]['path'] = changed['entries'][0]['path']
        with self.assertRaises((AssertionError, ValueError)):
            validate(self.root, changed)

    def test_corrupted_container_rejects(self):
        archive = self.root / 'inputs.tar.xz'
        raw = bytearray(archive.read_bytes())
        raw[len(raw) // 2] ^= 1
        archive.write_bytes(raw)
        with self.assertRaises((AssertionError, ValueError)):
            validate(self.root, self.manifest)

    def test_forged_payload_digest_rejects(self):
        changed = copy.deepcopy(self.manifest)
        changed['members'][0]['sha256'] = '0' * 64
        changed['entries'][0]['sha256'] = '0' * 64
        with self.assertRaises((AssertionError, ValueError)):
            validate(self.root, changed)

    def test_protected_component_refuses_before_metadata(self):
        for name in ['parameters.bin', 'compression_prover_key.bin', 'core.mir']:
            with patch.object(Path, 'lstat', side_effect=AssertionError('unexpected metadata')):
                with self.assertRaisesRegex(ValueError, 'ProtectedRetentionPath'):
                    guarded(self.root / name)


if __name__ == '__main__':
    unittest.main()
