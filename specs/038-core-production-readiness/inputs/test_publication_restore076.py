"""Exercise the actual publication finally block against recoverable owned fixtures."""
import ast,hashlib,json,os,stat,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from retention_io068 import sync_retained
SOURCE=Path(sys.argv.pop(1)) if len(sys.argv)>1 else F/'inputs/publish_record076.py'
class RestoreTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix='publication076-restore-',dir=guarded(P/'tmp'));self.root=Path(self.tmp.name)
  self.rows=[]
  for i in range(3):
   path=self.root/('original-'+str(i));copy=self.root/('copy-'+str(i));raw=('complete original '+str(i)).encode();copy.write_bytes(raw)
   self.rows.append(dict(path=str(path),copy=str(copy),restore_stage=str(path.with_name(path.name+'.publication076-restore')),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),mode=0o600,uid=os.getuid(),gid=os.getgid(),mtime_ns=1700000000000000000+i,atime_ns=1700000000000000000+i))
  self.ns=dict(removed=self.rows,rows=self.rows,stage=self.root,guarded=guarded,read=read,sha=lambda b:hashlib.sha256(b).hexdigest(),os=os,stat=stat,Path=Path,json=json,sync_retained=sync_retained,pub=types.SimpleNamespace(nonowned=lambda:{}),plan={'nonowned_staging':{}})
  try:
   from publication_restore076 import restore_reserve
   self.ns['restore_reserve']=restore_reserve
  except ModuleNotFoundError:pass
  source=read(SOURCE).decode();tree=ast.parse(source)
  block=[n for n in tree.body if isinstance(n,ast.Try) and n.finalbody][-1]
  self.code=compile(ast.fix_missing_locations(ast.Module(body=block.finalbody,type_ignores=[])),'actual-publication-finally','exec')
 def tearDown(self):self.tmp.cleanup()
 def run_finally(self):exec(self.code,self.ns)
 def assert_complete(self):
  for row in self.rows:
   path=Path(row['path']);self.assertEqual(read(path),read(Path(row['copy'])));info=path.stat()
   self.assertEqual((stat.S_IMODE(info.st_mode),info.st_uid,info.st_gid,info.st_mtime_ns),(row['mode'],row['uid'],row['gid'],row['mtime_ns']))
 def test_all_originals_restored(self):self.run_finally();self.assert_complete()
 def test_one_restore_failure_does_not_skip_other_originals(self):
  original=os.chmod
  def injected(path,mode,*args,**kwargs):
   if str(path)==self.rows[0]['path']:raise OSError('injected first-file metadata failure')
   return original(path,mode,*args,**kwargs)
  with patch.object(os,'chmod',injected):
   with self.assertRaises(Exception):self.run_finally()
  for row in self.rows[1:]:self.assertTrue(Path(row['path']).exists(),'later original must still be restored')
 def test_partial_restore_temporary_is_recovered(self):
  path=Path(self.rows[0]['restore_stage']);descriptor=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
  with os.fdopen(descriptor,'wb') as stream:stream.write(b'partial')
  self.run_finally();self.assert_complete();self.assertFalse(path.exists())
 def test_recovery_is_idempotent(self):
  self.run_finally();self.run_finally();self.assert_complete()
if __name__=='__main__':unittest.main()
