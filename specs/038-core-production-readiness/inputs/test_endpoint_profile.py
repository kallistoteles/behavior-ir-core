"""Prospective endpoint release profile: exact changes, no clock or other resource reset."""
import copy,hashlib,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).absolute().parents[3]
sys.path.insert(0,str(R/"experiments/kernel037"))
from runner import guarded,read
sys.path.insert(0,str(Path(__file__).parent))
import run
F=R/"specs/038-core-production-readiness";P=Path("/var/tmp/behavior-ir-core036-v2/w039")
class EndpointProfile(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(prefix="endpoint-profile-",dir=guarded(P/"tmp"));self.addCleanup(self.temp.cleanup)
  self.root=Path(self.temp.name);guarded(self.root/"inputs").mkdir()
  self.names=["profile-qa-opt1.json","profile-evidence64.json","resource-amendment-001.json","profile-endpoint-release.json","resource-amendment-002.json","allocation.json"]+["allocation-phase"+str(i)+".json" for i in range(2,7)]
  self.originals={name:read(guarded(F/"inputs"/name)) for name in self.names}
  for name,data in self.originals.items():guarded(self.root/"inputs"/name).write_bytes(data)
 def load(self,name):return json.loads(read(guarded(self.root/"inputs"/name)))
 def write(self,name,data):guarded(self.root/"inputs"/name).write_text(json.dumps(data,sort_keys=True)+"\n")
 def rehash(self):
  digest=hashlib.sha256(read(guarded(self.root/"inputs/profile-endpoint-release.json"))).hexdigest()
  amend=self.load("resource-amendment-002.json");amend["next_profile"]["sha256"]=digest;self.write("resource-amendment-002.json",amend)
  return patch.object(run,"ENDPOINT_RELEASE_SHA",digest)
 def test_exact_profile_and_defaults(self):
  path,digest=run.select_profile(self.root,"endpoint-release")
  self.assertEqual(hashlib.sha256(read(path)).hexdigest(),digest)
  selected=json.loads(read(path));base=self.load("profile-evidence64.json")
  self.assertEqual(selected["limits"]["data_stop_bytes"],4026531840)
  self.assertEqual(selected["native_profile"]["release"]["optimization"],3)
  self.assertFalse(selected["native_profile"]["release"]["debug_assertions"])
  self.assertTrue(selected["native_profile"]["release"]["overflow_checks"])
  self.assertEqual(selected["limits"]["cache_bytes"],base["limits"]["cache_bytes"])
  self.assertEqual(run.select_profile(self.root,"standard")[0],self.root/"inputs/profile-qa-opt1.json")
  self.assertEqual(run.select_profile(self.root,"evidence64")[0],self.root/"inputs/profile-evidence64.json")
 def test_other_limit_change_rejected_even_if_rehashed(self):
  selected=self.load("profile-endpoint-release.json");selected["limits"]["address_space_bytes"]+=1;self.write("profile-endpoint-release.json",selected)
  with self.rehash(),self.assertRaisesRegex(ValueError,"EndpointProfileIdentity"):run.select_profile(self.root,"endpoint-release")
 def test_different_floor_rejected_even_if_rehashed(self):
  selected=self.load("profile-endpoint-release.json");selected["limits"]["data_stop_bytes"]-=1;self.write("profile-endpoint-release.json",selected)
  with self.rehash(),self.assertRaisesRegex(ValueError,"EndpointProfileIdentity"):run.select_profile(self.root,"endpoint-release")
 def test_release_configuration_change_rejected_even_if_rehashed(self):
  selected=self.load("profile-endpoint-release.json");selected["native_profile"]["release"]["overflow_checks"]=False;self.write("profile-endpoint-release.json",selected)
  with self.rehash(),self.assertRaisesRegex(ValueError,"EndpointProfileIdentity"):run.select_profile(self.root,"endpoint-release")
 def test_amendment_extra_field_and_forged_parent_rejected(self):
  for change in [{"hidden_budget":1},{"base_profile":{"path":"inputs/profile.json","sha256":"0"*64}}]:
   amend=json.loads(self.originals["resource-amendment-002.json"]);amend.update(change);self.write("resource-amendment-002.json",amend)
   with self.assertRaisesRegex(ValueError,"EndpointAmendmentIdentity"):run.select_profile(self.root,"endpoint-release")
 def test_rehashed_allocation_clock_reset_rejected(self):
  allocation=self.load("allocation-phase6.json");allocation["goal_created_utc_seconds"]+=1;self.write("allocation-phase6.json",allocation)
  amend=self.load("resource-amendment-002.json");amend["allocation"]["sha256"]=hashlib.sha256(read(guarded(self.root/"inputs/allocation-phase6.json"))).hexdigest();self.write("resource-amendment-002.json",amend)
  with self.assertRaisesRegex(ValueError,"PhaseAllocationIdentity"):run.select_profile(self.root,"endpoint-release")
 def test_original_bytes_untouched_and_unknown_mode_rejected(self):
  run.select_profile(self.root,"endpoint-release")
  self.assertEqual(self.originals,{name:read(guarded(F/"inputs"/name)) for name in self.names})
  with self.assertRaisesRegex(ValueError,"UnknownEvidenceProfile"):run.select_profile(self.root,"endpoint-other")
if __name__=="__main__":unittest.main()
