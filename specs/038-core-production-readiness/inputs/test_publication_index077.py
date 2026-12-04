"""Exercise actual exact-index installation using isolated synthetic indexes."""
import hashlib,json,os,stat,sys,tempfile,textwrap,types,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from retention_io068 import sync_retained
import publication077 as pub
class IndexTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix='publication077-index-test-',dir=guarded(P/'tmp'));self.root=Path(self.tmp.name)
  (self.root/'tmp').mkdir();reserve=self.root/'diagnosis-index-reserve077test';reserve.mkdir();(reserve/'plan.json').write_text('{"rows":[]}')
  self.original=self.root/'index';pub.git(['read-tree','--empty'],index_path=self.original)
  self.owned=pub.PREFIX+'/synthetic-owned-fixture';self.unrelated='synthetic-unrelated-staging-fixture'
  def entry(name,oid):return ('100644 '+oid+'\t'+name).encode()+b'\0'
  pub.git(['update-index','--index-version=4','-z','--index-info'],entry(self.owned,'1'*40)+entry(self.unrelated,'2'*40),index_path=self.original)
  self.ready=self.root/'ready';self.ready.write_bytes(read(self.original))
  self.payload=entry(self.owned,'3'*40);self.before=pub.index_digest(self.original);self.fingerprint=pub.nonowned(index_path=self.original)
  source=read(F/'inputs/publication077.py').decode();start=source.index('        # Derive the exact next real index privately;');end=source.index("        guarded(work / 'staged.json')",start)
  self.code=compile(textwrap.dedent(source[start:end]),'actual-exact-index-block','exec')
  self.ns=dict(Path=Path,P=self.root,name='test',original=self.original,INDEX_LIMIT=pub.INDEX_LIMIT,os=os,stat=stat,read=read,guarded=guarded,index_digest=pub.index_digest,git=pub.git,sync_retained=sync_retained,json=json,FLOOR=pub.FLOOR,payload=self.payload,nonowned=lambda index_path=None:pub.nonowned(index_path=self.original if index_path is None else index_path),plan={'original_index_sha256':self.before,'prepared_index':str(self.ready),'nonowned_staging':self.fingerprint,'tree_budget':{'filesystem_rounded_bytes':0,'additional_commit_ref_allowance_bytes':131072}})
 def tearDown(self):self.tmp.cleanup()
 def run_block(self):exec(self.code,self.ns)
 def test_exact_owned_update_preserves_unrelated_staging(self):
  self.run_block();self.assertEqual(pub.nonowned(index_path=self.original),self.fingerprint)
  entries=pub.git(['ls-files','--stage','-z'],index_path=self.original)
  self.assertIn(('100644 '+'3'*40+' 0\t'+self.owned).encode(),entries);self.assertFalse(self.original.with_name('index.lock').exists())
 def test_insufficient_space_refuses_before_real_index_mutation(self):
  with patch.object(os,'statvfs',return_value=types.SimpleNamespace(f_bavail=0,f_frsize=4096)):
   with self.assertRaises(AssertionError):self.run_block()
  self.assertEqual(pub.index_digest(self.original),self.before)
 def test_restored_reserve_floor_refuses_before_mutation(self):
  (self.root/'diagnosis-index-reserve077test/plan.json').write_text(json.dumps({'rows':[{'bytes':2*1024**2}]}))
  free=pub.FLOOR+1024**2
  with patch.object(os,'statvfs',return_value=types.SimpleNamespace(f_bavail=free//4096,f_frsize=4096)):
   with self.assertRaises(AssertionError):self.run_block()
  self.assertEqual(pub.index_digest(self.original),self.before)
 def test_concurrent_index_change_is_preserved(self):
  def injected(args,data=None,alternate=False,index_path=None):
   value=pub.git(args,data,alternate,index_path)
   if args[0]=='update-index' and index_path is not None:self.original.write_bytes(b'concurrent synthetic writer')
   return value
  self.ns['git']=injected
  with self.assertRaises(AssertionError):self.run_block()
  self.assertEqual(read(self.original),b'concurrent synthetic writer')
if __name__=='__main__':unittest.main()
