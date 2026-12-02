"""Thirtieth bounded continuation: preserved full chain, real current eligibility."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

R = Path(__file__).absolute().parents[3]
sys.path.insert(0, str(R / "experiments/kernel037"))
from runner import guarded, read, allocation_check
sys.path.insert(0, str(Path(__file__).parent))
from run import select_allocation
F = R / "specs/038-core-production-readiness"
P = Path("/var/tmp/behavior-ir-core036-v2/w039")

class ThirtiethAllocation(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="phase30-controls-", dir=guarded(P / "tmp"))
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        guarded(self.root / "inputs").mkdir()
        self.values = [json.loads(read(F / "inputs" / name)) for name in
            ["allocation.json","allocation-phase2.json","allocation-phase3.json","allocation-phase4.json","allocation-phase5.json","allocation-phase6.json","allocation-phase7.json","allocation-phase8.json","allocation-phase9.json","allocation-phase10.json","allocation-phase11.json","allocation-phase12.json","allocation-phase13.json","allocation-phase14.json","allocation-phase15.json","allocation-phase16.json","allocation-phase17.json","allocation-phase18.json","allocation-phase19.json","allocation-phase20.json","allocation-phase21.json","allocation-phase22.json","allocation-phase23.json","allocation-phase24.json","allocation-phase25.json","allocation-phase26.json","allocation-phase27.json","allocation-phase28.json","allocation-phase29.json","allocation-phase30.json"]]
        self.write(rehash=True)

    def write(self, rehash=False):
        for index, value in enumerate(self.values):
            name = "allocation.json" if index == 0 else "allocation-phase"+str(index+1)+".json"
            if rehash and index:
                parent = "allocation.json" if index == 1 else "allocation-phase"+str(index)+".json"
                value["predecessor"]["sha256"] = hashlib.sha256(read(self.root / "inputs" / parent)).hexdigest()
            guarded(self.root / "inputs" / name).write_text(json.dumps(value))

    def test_complete_chain_and_current_eligibility(self):
        selected = select_allocation(self.root,"phase30")
        allocation_check(selected)
        self.assertEqual(json.loads(read(selected))["engineering_cap_seconds"],237600)
        for key in ["goal_created_utc_seconds","clock_sample_monotonic_ns","clock_sample_utc_ns","boot_id","repair_cap_seconds"]:
            self.assertEqual(json.loads(read(selected))[key],self.values[0][key])

    def test_each_clock_boot_and_repair_reset_is_rejected(self):
        original = copy.deepcopy(self.values)
        for key in ["goal_created_utc_seconds","clock_sample_monotonic_ns","clock_sample_utc_ns","boot_id","repair_cap_seconds"]:
            self.values = copy.deepcopy(original)
            self.values[29][key] = "forged" if key == "boot_id" else self.values[29][key]+1
            self.write()
            with self.assertRaisesRegex(ValueError,"PhaseAllocationIdentity"):
                select_allocation(self.root,"phase30")

    def test_rehashed_forged_earlier_phases_are_rejected(self):
        original = copy.deepcopy(self.values)
        for index in [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28]:
            self.values = copy.deepcopy(original)
            self.values[index]["goal_created_utc_seconds"] += 1
            self.write(rehash=True)
            with self.assertRaisesRegex(ValueError,"PhaseAllocationIdentity"):
                select_allocation(self.root,"phase30")

    def test_extra_budget_wrong_parent_unknown_fields_are_rejected(self):
        original = copy.deepcopy(self.values)
        for change in [{"engineering_cap_seconds":237601},{"phase_extension_seconds":7201},
            {"predecessor":{"path":"inputs/allocation.json","sha256":"0"*64}},
            {"hidden_budget":1}]:
            self.values = copy.deepcopy(original)
            self.values[29].update(change)
            self.write()
            with self.assertRaisesRegex(ValueError,"PhaseAllocationIdentity"):
                select_allocation(self.root,"phase30")

    def test_prior_chain_bytes_default_and_unknown_phase(self):
        before = [read(self.root / "inputs" / name)for name in
            ["allocation.json","allocation-phase2.json","allocation-phase3.json"]]
        self.assertEqual(select_allocation(self.root,"phase1"),self.root/"inputs/allocation.json")
        select_allocation(self.root,"phase30")
        self.assertEqual(before,[read(self.root / "inputs" / name)for name in
            ["allocation.json","allocation-phase2.json","allocation-phase3.json"]])
        with self.assertRaisesRegex(ValueError,"UnknownAllocationPhase"):
            select_allocation(self.root,"phase999")

    def test_elapsed_allocation_remains_refused(self):
        expired = copy.deepcopy(self.values[29]);expired["engineering_cap_seconds"] = 1
        path = guarded(self.root/"expired.json");path.write_text(json.dumps(expired))
        with self.assertRaisesRegex(ValueError,"CumulativeGateAllocationExceeded"):
            allocation_check(path)

if __name__ == "__main__": unittest.main()
