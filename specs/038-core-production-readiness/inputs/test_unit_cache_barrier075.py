"""Exercise the actual preservation loop at the original-unlink boundary."""
import ast
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded, guard_owned_path
from retention_io068 import sync_retained


class UnitCacheBarrier(unittest.TestCase):
    def test_restoration_mapping_and_names_are_durable_before_original_unlink(self):
        for helper in ['cache_unit_executable_preserve075.py', 'cache_test_executable_preserve.py']:
            with self.subTest(helper=helper):
                self.check_actual_loop(helper)

    def check_actual_loop(self, helper):
        source = read(F / 'inputs' / helper)
        tree = ast.parse(source)
        loops = [node for node in tree.body if isinstance(node, ast.For)
                 and isinstance(node.target, ast.Name) and node.target.id == 'row'
                 and isinstance(node.iter, ast.Name) and node.iter.id == 'rows']
        self.assertEqual(len(loops), 1)
        # Execute the unchanged actual loop; inject only its already-qualified
        # input file and private stage. This never selects real cache files.
        loop = compile(ast.Module(body=loops, type_ignores=[]), str(F / 'inputs' / helper), 'exec')
        with tempfile.TemporaryDirectory(dir=guarded(P / 'tmp')) as directory:
            root = guarded(Path(directory))
            stage = guarded(root / 'retained')
            stage.mkdir()
            original = guarded(root / 'original')
            payload = b'complete executable fixture\x00' * 4096
            original.write_bytes(payload)
            st = original.lstat()
            target = guarded(stage / '0.gz')
            row = dict(path='original', bytes=len(payload), sha256=hashlib.sha256(payload).hexdigest(),
                       gzip_path=str(target), inode=st.st_ino, device=st.st_dev)
            plan_path = guarded(stage / 'plan.json')
            plan_path.write_text(json.dumps(dict(rows=[row])))
            events = []
            expected = {'gzip': target, 'plan': plan_path, 'stage': stage, 'parent': stage.parent}
            actual_fsync = os.fsync
            actual_unlink = Path.unlink

            def observed_sync(fd):
                info = os.fstat(fd)
                for label, path in expected.items():
                    if not path.exists():
                        continue
                    current = path.lstat()
                    if (info.st_dev, info.st_ino) == (current.st_dev, current.st_ino):
                        events.append(label)
                actual_fsync(fd)

            def checked_unlink(path, *args, **kwargs):
                if path == original:
                    self.assertTrue({'gzip', 'plan', 'stage', 'parent'} <= set(events),
                                    'full restoration plan and directory names must be synced before original unlink: ' + repr(events))
                    self.assertEqual(gzip.decompress(read(target)), payload)
                return actual_unlink(path, *args, **kwargs)

            namespace = dict(P=root, stage=stage, plan_path=plan_path, rows=[row], saved=[],
                             gzip=gzip, hashlib=hashlib, io=io, os=os, stat=stat, Path=Path,
                             read=read, guard_owned_path=guard_owned_path, sync_retained=sync_retained)
            with patch('os.fsync', side_effect=observed_sync), patch.object(Path, 'unlink', checked_unlink):
                exec(loop, namespace)
            self.assertFalse(original.exists())
            self.assertEqual(gzip.decompress(read(target)), payload)


if __name__ == '__main__':
    unittest.main()
