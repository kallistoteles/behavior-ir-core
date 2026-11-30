"""Actual-file controls for the prospectively declared continuation allocation."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

R = Path(__file__).absolute().parents[3]
sys.path.insert(0, str(R / "experiments/kernel037"))
from runner import read, guarded, allocation_check
sys.path.insert(0, str(Path(__file__).parent))
from run import select_allocation

F = R / "specs/038-core-production-readiness"
P = Path("/var/tmp/behavior-ir-core036-v2/w039")

class AllocationControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="phase-controls-", dir=guarded(P / "tmp"))
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        guarded(self.root / "inputs").mkdir()
        self.base = read(F / "inputs/allocation.json")
        self.next = json.loads(read(F / "inputs/allocation-phase2.json"))
        guarded(self.root / "inputs/allocation.json").write_bytes(self.base)
        self.write_next()

    def write_next(self):
        guarded(self.root / "inputs/allocation-phase2.json").write_text(json.dumps(self.next))

    def write_third(self, changed=None):
        third = json.loads(read(F / "inputs/allocation-phase3.json"))
        third["predecessor"]["sha256"] = hashlib.sha256(read(self.root / "inputs/allocation-phase2.json")).hexdigest()
        if changed: third.update(changed)
        path = guarded(self.root / "inputs/allocation-phase3.json")
        path.write_text(json.dumps(third))
        return path

    def test_third_phase_validates_the_complete_preserved_chain(self):
        self.write_third()
        selected = select_allocation(self.root, "phase3")
        allocation_check(selected)
        self.assertEqual(json.loads(read(selected))["engineering_cap_seconds"], 43200)
        self.assertEqual(json.loads(read(selected))["clock_sample_monotonic_ns"], json.loads(self.base)["clock_sample_monotonic_ns"])

    def test_third_phase_rejects_rebased_clock_extra_budget_and_wrong_parent(self):
        for changed in [{"clock_sample_monotonic_ns":self.next["clock_sample_monotonic_ns"]+1},
            {"engineering_cap_seconds":43201}, {"predecessor":{"path":"inputs/allocation.json","sha256":"0"*64}}]:
            self.write_third(changed)
            with self.assertRaisesRegex(ValueError, "PhaseAllocationIdentity"):
                select_allocation(self.root,"phase3")

    def test_third_phase_rejects_a_rehashed_forged_earlier_phase(self):
        self.next["goal_created_utc_seconds"] += 1
        self.write_next(); self.write_third()
        with self.assertRaisesRegex(ValueError, "PhaseAllocationIdentity"):
            select_allocation(self.root,"phase3")

    def test_declared_continuation_preserves_original_clock_and_accepts_real_check(self):
        selected = select_allocation(self.root, "phase2")
        allocation_check(selected)
        self.assertEqual(read(self.root / "inputs/allocation.json"), self.base)
        self.assertEqual(json.loads(read(selected))["engineering_cap_seconds"], 36000)

    def test_clock_boot_and_repair_reset_are_rejected(self):
        original = copy.deepcopy(self.next)
        for key in ["goal_created_utc_seconds", "clock_sample_monotonic_ns", "clock_sample_utc_ns", "boot_id", "repair_cap_seconds"]:
            with self.subTest(key=key):
                self.next = copy.deepcopy(original)
                self.next[key] = "forged" if key == "boot_id" else self.next[key] + 1
                self.write_next()
                with self.assertRaisesRegex(ValueError, "PhaseAllocationIdentity"):
                    select_allocation(self.root, "phase2")

    def test_unannounced_budget_and_wrong_predecessor_are_rejected(self):
        original = copy.deepcopy(self.next)
        for key in ["engineering_cap_seconds", "phase_extension_seconds", "predecessor"]:
            with self.subTest(key=key):
                self.next = copy.deepcopy(original)
                if key == "predecessor": self.next[key]["sha256"] = "0" * 64
                else: self.next[key] += 1
                self.write_next()
                with self.assertRaisesRegex(ValueError, "PhaseAllocationIdentity"):
                    select_allocation(self.root, "phase2")

    def test_unknown_phase_rejected_and_initial_remains_default(self):
        self.assertEqual(select_allocation(self.root, "phase1"), self.root / "inputs/allocation.json")
        with self.assertRaisesRegex(ValueError, "UnknownAllocationPhase"):
            select_allocation(self.root, "phase99")

    def test_elapsed_allocation_still_rejects_start(self):
        expired = json.loads(self.base)
        expired["engineering_cap_seconds"] = 1
        path = guarded(self.root / "expired.json")
        path.write_text(json.dumps(expired))
        with self.assertRaisesRegex(ValueError, "CumulativeGateAllocationExceeded"):
            allocation_check(path)

if __name__ == "__main__": unittest.main()
