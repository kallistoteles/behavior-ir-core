"""Prospective96MiB evidence-only amendment controls; no product acceptance."""
import hashlib,json,sys,tempfile,unittest,copy
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).absolute().parents[3];F=R/"specs/038-core-production-readiness";P=Path("/var/tmp/behavior-ir-core036-v2/w039")
sys.path[:0]=[str(R/"experiments/kernel037"),str(F/"inputs")]
from runner import read,guarded
import run
class Amendment(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(dir=guarded(P/"tmp"),prefix="evidence96-");self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);guarded(self.root/"inputs").mkdir()
  names=["allocation.json"]+["allocation-phase"+str(i)+".json" for i in range(2,11)]+["profile-qa-opt1.json","profile-evidence64.json","profile-endpoint-release.json","profile-production-evidence96.json"]+["resource-amendment-00"+str(i)+".json" for i in range(1,4)]
  for name in names:guarded(self.root/"inputs"/name).write_bytes(read(guarded(F/"inputs"/name)))
 def test_valid_only_evidence_change(self):
  old=run.select_profile(self.root,"endpoint-release");new=run.select_profile(self.root,"production-evidence96")
  a=json.loads(read(old[0]));b=json.loads(read(new[0]));self.assertEqual(b["limits"]["evidence_bytes"],100663296);b["limits"]["evidence_bytes"]=a["limits"]["evidence_bytes"]
  for key in ["reason","record_id"]:b[key]=a[key]
  self.assertEqual(a,b);self.assertEqual(old[1],"875887d9d6a5e37a17840581e216afc94403c01e36888b5c86d6b865a6443fbd")
 def test_changed_profile_rejected_even_with_rebound_pin(self):
  p=guarded(self.root/"inputs/profile-production-evidence96.json");original=json.loads(read(p))
  for field in ["cache_bytes","cpu_workers","temporary_bytes","data_stop_bytes","observed_rss_stop_bytes"]:
   v=copy.deepcopy(original);v["limits"][field]+=1;raw=json.dumps(v).encode();p.write_bytes(raw)
   with patch.object(run,"PRODUCTION_EVIDENCE_SHA",hashlib.sha256(raw).hexdigest()):
    with self.assertRaisesRegex(ValueError,"ProductionEvidenceProfileIdentity"):run.select_profile(self.root,"production-evidence96")
 def test_forged_amendment_refused(self):
  p=guarded(self.root/"inputs/resource-amendment-003.json");original=json.loads(read(p))
  for change in [{"only_resource_change":{"field":"limits.evidence_bytes","before":67108864,"after":100663297}},{"allocation":{"path":"inputs/allocation.json","sha256":"0"*64}},{"hidden_budget":1}]:
   v=copy.deepcopy(original);v.update(change);p.write_text(json.dumps(v))
   with self.assertRaisesRegex(ValueError,"ProductionEvidenceAmendmentIdentity"):run.select_profile(self.root,"production-evidence96")
 def test_prior_profiles_unchanged_and_unknown_mode_refused(self):
  names=["profile-qa-opt1.json","profile-evidence64.json","profile-endpoint-release.json"];before=[read(self.root/"inputs"/name)for name in names];run.select_profile(self.root,"production-evidence96");self.assertEqual(before,[read(self.root/"inputs"/name)for name in names])
  with self.assertRaisesRegex(ValueError,"UnknownEvidenceProfile"):run.select_profile(self.root,"evidence-unbounded")
if __name__=="__main__":unittest.main()
