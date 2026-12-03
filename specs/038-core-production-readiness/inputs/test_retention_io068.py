import os
from pathlib import Path
import stat
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from retention_io068 import write_archive, sync_retained, checked
from runner import read

P = Path('/var/tmp/behavior-ir-core036-v2/w039/tmp')

class RetentionIO(unittest.TestCase):
    def test_identical_inputs_ignore_clock(self):
        with tempfile.TemporaryDirectory(dir=checked(P)) as directory:
            path = checked(Path(directory) / 'compiled.tar.gz')
            item = tarfile.TarInfo('Core038/Example.olean')
            item.size, item.mode, item.uid, item.gid, item.mtime = 3, 0o600, 1000, 100, 123
            with patch('gzip.time.time', return_value=100):
                write_archive(path, [(item, b'abc')])
            first = read(path)
            with patch('gzip.time.time', return_value=200):
                write_archive(path, [(item, b'abc')])
            self.assertEqual(first, read(path))

    def test_file_and_new_directory_names_sync_before_unlink(self):
        with tempfile.TemporaryDirectory(dir=checked(P)) as directory:
            stage = checked(Path(directory) / 'stage')
            stage.mkdir()
            retained = checked(stage / 'retained.gz')
            retained.write_bytes(b'complete')
            events = []
            def observed_sync(fd):
                events.append('directory' if stat.S_ISDIR(os.fstat(fd).st_mode) else 'file')
            with patch('retention_io068.os.fsync', side_effect=observed_sync):
                sync_retained([retained], [stage, stage.parent])
            self.assertEqual(events, ['file', 'directory', 'directory'])

if __name__ == '__main__':
    unittest.main()
