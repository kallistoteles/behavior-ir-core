import hashlib,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]))
from runner import validate_profile
F=Path(__file__).parents[3]/"specs/037-native-kernel-exactness/inputs/recovery-001"
class RecoveryAdmission(unittest.TestCase):
 def setUp(self):
  self.raw=(F/"profile.json").read_bytes();self.p=json.loads(self.raw)
 def validate(self,p):return validate_profile(p,profile_path=F/"profile.json",expected_sha=hashlib.sha256(self.raw).hexdigest())
 def test_actual_new_roots(self):self.assertEqual(self.validate(self.p),self.p)
 def test_changed_limits_rejected(self):
  self.p["limits"]["address_space_bytes"]*=2
  with self.assertRaises(ValueError):self.validate(self.p)
 def test_old_work_cannot_replace_new(self):
  self.p["work_id"]="w037"
  with self.assertRaises(ValueError):self.validate(self.p)
if __name__=="__main__":unittest.main()
