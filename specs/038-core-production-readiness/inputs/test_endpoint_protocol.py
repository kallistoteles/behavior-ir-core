"""Diagnostic-record protocol controls; synthetic records confer no native acceptance."""
import copy,hashlib,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from endpoint_baseline import validate_result
class EndpointProtocol(unittest.TestCase):
 def setUp(self):
  self.cell={"population":2,"history":8,"warmup":8,"samples":128}
  self.value={"format":"core038.native-endpoint-baseline.v1","population":2,"initial_history":8,"warmup":8,"sample_count":128,"debug_assertions":False,"full_original_eight_observations":False,"whole_product_complete":False}
  self.value["samples"]=[{"index":8+i,"position":17+i,"action":"finish" if i%2==0 else "activate","complete_ns":100+i,"decode_ns":1,"prepare_ns":20,"commit_with_recovery_ns":50,"delivery_ns":10,"reference_ns":1,"audit_ns":1,"response_bytes":100,"response_sha256":hashlib.sha256(str(i).encode()).hexdigest(),"history":{"position":17+i,"state":str(i%2),"record":str(i)},"exact_reply_history_record_support":True,"affected_entities":1,"file_syncs":1,"directory_syncs":1}for i in range(128)]
  self.value.update(p50_ns=163,p95_ns=221,final_history=self.value["samples"][-1]["history"])
 def test_complete_record(self):validate_result(self.value,self.cell)
 def bad(self,change):
  value=copy.deepcopy(self.value);change(value)
  with self.assertRaisesRegex(ValueError,"EndpointProtocol"):validate_result(value,self.cell)
 def test_short_series_and_mislabeled_population(self):
  self.bad(lambda v:v["samples"].pop());self.bad(lambda v:v.update(population=256))
 def test_skipped_position(self):self.bad(lambda v:v["samples"][17].update(position=999))
 def test_missing_actual_sync(self):self.bad(lambda v:v["samples"][0].update(directory_syncs=0))
 def test_overlapping_phases(self):self.bad(lambda v:v["samples"][0].update(complete_ns=1))
 def test_false_complete_scope(self):self.bad(lambda v:v.update(full_original_eight_observations=True))
 def test_wrong_quantile(self):self.bad(lambda v:v.update(p95_ns=220))
 def test_unchanged_content_or_wrong_action(self):
  self.bad(lambda v:v["samples"][1]["history"].update(state=v["samples"][0]["history"]["state"]))
  self.bad(lambda v:v["samples"][0].update(action="finish-again"))
if __name__=="__main__":unittest.main()
