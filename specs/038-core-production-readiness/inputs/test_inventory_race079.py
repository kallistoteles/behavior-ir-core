"""Deterministic removal after directory classification; no protected paths touched."""
import os,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import guarded
candidate='--candidate' in sys.argv
if candidate:sys.argv.remove('--candidate');from guarded_storage079 import footprints
else:from guarded_storage078 import footprints
class Entries:
    def __init__(self,rows):self.rows=rows
    def __enter__(self):return iter(self.rows)
    def __exit__(self,*args):pass
class InventoryRace(unittest.TestCase):
    def test_removed_classified_child_does_not_abort_inventory(self):
        with tempfile.TemporaryDirectory(dir=guarded(P/'tmp')) as name:
            root=Path(name);child=guarded(root/'gone');child.mkdir();(root/'kept').write_bytes(b'payload')
            entries=[]
            for entry in os.scandir(root):
                if entry.name!='gone':entries.append(entry);continue
                info=entry.stat(follow_symlinks=False)
                def inspect(**kwargs):child.rmdir();return info
                entries.append(SimpleNamespace(name=entry.name,path=entry.path,stat=inspect))
            scan=lambda path:Entries(entries) if Path(path)==root else os.scandir(path)
            self.assertEqual(footprints({'cache':root},scan=scan),{'cache':7})
    def test_missing_registered_root_still_refuses(self):
        with tempfile.TemporaryDirectory(dir=guarded(P/'tmp')) as name:
            with self.assertRaises(FileNotFoundError):footprints({'cache':Path(name)/'absent'})
    def test_unreadable_directory_is_not_treated_as_missing(self):
        with tempfile.TemporaryDirectory(dir=guarded(P/'tmp')) as name:
            def scan(path):raise PermissionError('unreadable')
            with self.assertRaises(PermissionError):footprints({'cache':Path(name)},scan=scan)
if __name__=='__main__':unittest.main()
