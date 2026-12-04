"""Discriminate malformed but parseable diagnosis metadata from the genuine package."""
import json,sys,unittest
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from check_feedback077 import load_package,validate
class PublicChecks(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.files,_=load_package(F/'evidence/commit-diagnosis-077')
 def test_genuine_complete_package(self):self.assertEqual(validate(self.files)['complete_original_pairs'],6)
 def test_changed_derived_barrier_cost_is_refused(self):
  files=dict(self.files);name='work/corrected-result.json';value=json.loads(files[name]);value['measured_sums']['support_and_transition_sync_ns']+=1;files[name]=json.dumps(value).encode()
  with self.assertRaises(AssertionError):validate(files)
 def test_boolean_exit_status_is_not_a_failed_process(self):
  files=dict(self.files);name='runs/latency077-trace001/receipt.json';value=json.loads(files[name]);value['exit_code']=True;files[name]=json.dumps(value).encode()
  with self.assertRaises(AssertionError):validate(files)
 def test_boolean_warmup_is_not_an_integer_recording(self):
  files=dict(self.files);name='roots/trace256/result.json';value=json.loads(files[name]);value['warmup']=False;files[name]=json.dumps(value).encode()
  with self.assertRaises(AssertionError):validate(files)
if __name__=='__main__':unittest.main()
