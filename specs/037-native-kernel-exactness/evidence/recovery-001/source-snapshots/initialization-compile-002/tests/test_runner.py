import copy
import json
import sys
import unittest
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
from runner import validate_profile, allocation_check
P = Path(__file__).parents[3] / "specs/037-native-kernel-exactness/inputs/profile.json"
class Admission(unittest.TestCase):
    def setUp(self): self.p = json.loads(P.read_text())
    def test_clock_rollback_cannot_reset_allocation(self):
        a = json.loads((P.parent / "allocation.json").read_text())
        with patch("runner.time.time", return_value=a["goal_created_utc_seconds"]+10), patch("runner.time.monotonic_ns", return_value=a["clock_sample_monotonic_ns"]+a["tooling_cap_seconds"]*10**9):
            with self.assertRaises(ValueError): allocation_check()
    def test_actual(self): self.assertEqual(validate_profile(self.p), self.p)
    def test_identity(self):
        self.p["work_id"] = "w001"
        with self.assertRaises(ValueError): validate_profile(self.p)
    def test_root(self):
        self.p["roots"]["cache"] = "/tmp/unowned"
        with self.assertRaises(ValueError): validate_profile(self.p)
    def test_cap(self):
        self.p["limits"]["address_space_bytes"] *= 2
        with self.assertRaises(ValueError): validate_profile(self.p)
    def test_spec(self):
        self.p["specification_ref"]["sha256"] = "0"*64
        with self.assertRaises(ValueError): validate_profile(self.p)
    def test_unknown(self):
        self.p["surprise"] = True
        with self.assertRaises(ValueError): validate_profile(self.p)
if __name__ == "__main__": unittest.main()
