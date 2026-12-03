"""A rehashed container cannot conceal changed payload bytes."""
import io
import tarfile
import unittest

from prepared_replay_retain067 import sha, validate
from test_prepared_replay_retention067 import Retention


class RehashedPayload(unittest.TestCase):
    def test_changed_payload_with_valid_new_container_hash_rejects(self):
        fixture = Retention()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        archive = fixture.root / 'inputs.tar.xz'
        with tarfile.open(archive, 'w:xz') as tar:
            for index, row in enumerate(fixture.manifest['members']):
                raw = b'ALPHA' if index == 0 else b'beta'
                info = tarfile.TarInfo(row['name'])
                info.size = len(raw)
                tar.addfile(info, io.BytesIO(raw))
        raw = archive.read_bytes()
        fixture.manifest.update(archive_bytes=len(raw), archive_sha256=sha(raw))
        # Transport identity is internally consistent, but the original
        # payload/entry identities must still reject the changed member.
        with self.assertRaises((AssertionError, ValueError)):
            validate(fixture.root, fixture.manifest)


if __name__ == '__main__':
    unittest.main()
