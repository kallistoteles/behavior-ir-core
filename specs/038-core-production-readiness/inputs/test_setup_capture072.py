"""Performed setup failures must retain the exact primary analysis controller."""
import hashlib,json,os,subprocess,sys,unittest
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
CONTROLLER=guarded(Path(sys.argv[1]));LABEL=sys.argv[2];sys.argv=sys.argv[:1]
assert LABEL.isalnum() and CONTROLLER.parent==F/'inputs'
capture=guarded(P/'setup-capture072'/LABEL);capture.mkdir(parents=True,mode=0o700,exist_ok=False)
with guarded(capture/'controller.py').open('xb') as output:
 output.write(read(Path(__file__)));output.flush();os.fsync(output.fileno())
class Capture(unittest.TestCase):
 def invoke(self,suffix,plan):
  name=LABEL+suffix;work=guarded(P/'typing-extractions'/name)
  argv=[sys.executable,'-B',str(CONTROLLER),name,'--production-plan',str(plan)]
  child=subprocess.run(argv,cwd=R,capture_output=True,timeout=30)
  out=guarded(P/'setup-capture072'/LABEL);out.mkdir(parents=True,exist_ok=True)
  for channel,raw in [('stdout',child.stdout),('stderr',child.stderr)]:guarded(out/(suffix+'.'+channel+'.txt')).write_bytes(raw)
  guarded(out/(suffix+'.command.json')).write_text(json.dumps(dict(argv=argv,exit_code=child.returncode))+'\n')
  self.assertEqual(child.returncode,1,child.stderr.decode())
  return work,child.stderr
 def captured(self,work):
  path=guarded(work/'controller.py')
  self.assertTrue(path.exists(),'Primary controller absent after setup failure')
  self.assertEqual(read(path),read(CONTROLLER))
  self.assertTrue((path.stat().st_mode&0o077)==0,'Capture must be private')
 def test_controller_is_captured_before_cases(self):
  path=guarded(P/'setup-capture072'/LABEL/'controller.py')
  self.assertTrue(path.exists(),'Test controller must also be captured before failure-prone setup')
  self.assertEqual(read(path),read(Path(__file__)))
 def test_missing_plan(self):
  work,error=self.invoke('missing',F/'inputs/intentionally-absent-capture072.json')
  self.assertIn(b'FileNotFoundError',error);self.captured(work)
 def test_wrong_owner(self):
  work,error=self.invoke('owner',F/'inputs/setup-capture-wrong-owner072.json')
  self.assertIn(b'TypingOwnerSourceIdentity',error);self.captured(work)
 def test_existing_capture_is_not_overwritten(self):
  work=guarded(P/'typing-extractions'/(LABEL+'existing'));work.mkdir(parents=True,mode=0o700,exist_ok=False)
  guarded(work/'controller.py').write_bytes(b'existing exact controller\n')
  _,error=self.invoke('existing',F/'inputs/intentionally-absent-capture072.json')
  self.assertIn(b'FileExistsError',error)
  self.assertEqual(read(work/'controller.py'),b'existing exact controller\n')
 def test_child_core_limit_is_zero_before_setup(self):
  name=LABEL+'corelimit';missing=F/'inputs/intentionally-absent-capture072.json'
  probe="import runpy,sys,resource,json\nsys.argv="+repr([str(CONTROLLER),name,'--production-plan',str(missing)])+"\ntry: runpy.run_path("+repr(str(CONTROLLER))+",run_name='__main__')\nexcept FileNotFoundError: print(json.dumps(list(resource.getrlimit(resource.RLIMIT_CORE))))\n"
  child=subprocess.run([sys.executable,'-B','-c',probe],cwd=R,capture_output=True,timeout=30)
  self.assertEqual(child.returncode,0,child.stderr.decode())
  self.assertEqual(json.loads(child.stdout),[0,0],'Child must inherit the prospectively lowered core-byte limit')
 def test_invalid_name_fails_before_capture(self):
  child=subprocess.run([sys.executable,'-B',str(CONTROLLER),'../invalid','--production-plan',str(F/'inputs/intentionally-absent-capture072.json')],cwd=R,capture_output=True,timeout=30)
  self.assertEqual(child.returncode,1);self.assertIn(b'TypingExtractionName',child.stderr)
if __name__=='__main__':unittest.main()
