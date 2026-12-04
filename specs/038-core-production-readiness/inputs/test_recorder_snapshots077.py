"""Exercise the exact pre-link identity and metadata guard with owned fixtures."""
import hashlib,os,stat,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import guarded
from recorder_snapshots077 import check_alias
class AliasChecks(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(prefix='recorder077-control-',dir=guarded(P/'tmp'));self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name);self.path=self.root/'snapshot.py';self.raw=b'complete source snapshot';self.path.write_bytes(self.raw);self.path.chmod(0o600);s=self.path.stat()
  self.row=dict(path=str(self.path),device=s.st_dev,inode=s.st_ino,mode=stat.S_IMODE(s.st_mode),uid=s.st_uid,gid=s.st_gid,mtime_ns=s.st_mtime_ns,bytes=len(self.raw),sha256=hashlib.sha256(self.raw).hexdigest())
 def test_exact_planned_alias_is_accepted(self):self.assertEqual(check_alias(self.row,1),self.path)
 def test_permission_change_is_refused(self):
  self.path.chmod(0o644)
  with self.assertRaises(AssertionError):check_alias(self.row,1)
 def test_equal_bytes_new_inode_is_refused(self):
  other=self.root/'replacement';other.write_bytes(self.raw);other.chmod(0o600);os.replace(other,self.path)
  with self.assertRaises(AssertionError):check_alias(self.row,1)
 def test_external_alias_is_refused(self):
  os.link(self.path,self.root/'extra-alias')
  with self.assertRaises(AssertionError):check_alias(self.row,1)
if __name__=='__main__':unittest.main()
