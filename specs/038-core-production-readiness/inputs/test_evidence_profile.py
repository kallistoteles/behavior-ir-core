"""Actual-file controls for the prospective evidence-only resource amendment."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

R = Path(__file__).absolute().parents[3]
sys.path.insert(0,str(R / "experiments/kernel037"))
from runner import guarded, read
sys.path.insert(0,str(Path(__file__).parent))
from run import select_profile
F = R / "specs/038-core-production-readiness"
P = Path("/var/tmp/behavior-ir-core036-v2/w039")

class EvidenceProfile(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="evidence-profile-",dir=guarded(P/"tmp"))
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        guarded(self.root/"inputs").mkdir()
        for name in ["profile-qa-opt1.json","profile-evidence64.json","resource-amendment-001.json","allocation-phase4.json"]:
            guarded(self.root/"inputs"/name).write_bytes(read(F/"inputs"/name))

    def test_current_declaration_changes_only_evidence_and_descriptive_fields(self):
        path, digest = select_profile(self.root,"evidence64")
        self.assertEqual(hashlib.sha256(read(path)).hexdigest(),digest)
        old = json.loads(read(self.root/"inputs/profile-qa-opt1.json"))
        new = json.loads(read(path))
        self.assertEqual(new["limits"]["evidence_bytes"],67108864)
        new["limits"]["evidence_bytes"] = old["limits"]["evidence_bytes"]
        for key in ["record_id","reason"]:new[key] = old[key]
        self.assertEqual(old,new)

    def test_default_preserves_original_exact_profile(self):
        before = read(self.root/"inputs/profile-qa-opt1.json")
        path,digest = select_profile(self.root,"standard")
        self.assertEqual(read(path),before)
        self.assertEqual(digest,hashlib.sha256(before).hexdigest())

    def test_changed_compute_memory_and_evidence_caps_are_rejected(self):
        original = read(self.root/"inputs/profile-evidence64.json")
        for field in ["cpu_workers","address_space_bytes","cache_bytes","extended_child_seconds","evidence_bytes"]:
            changed = json.loads(original);changed["limits"][field] += 1
            guarded(self.root/"inputs/profile-evidence64.json").write_text(json.dumps(changed))
            with self.assertRaisesRegex(ValueError,"EvidenceProfileIdentity"):
                select_profile(self.root,"evidence64")

    def test_forged_amendment_cannot_rebind_parent_profile_or_clock(self):
        original = json.loads(read(self.root/"inputs/resource-amendment-001.json"))
        for field in ["base_profile","next_profile","allocation"]:
            changed = copy.deepcopy(original);changed[field]["sha256"] = "0"*64
            guarded(self.root/"inputs/resource-amendment-001.json").write_text(json.dumps(changed))
            with self.assertRaisesRegex(ValueError,"EvidenceAmendmentIdentity"):
                select_profile(self.root,"evidence64")

    def test_rehashed_forged_profile_still_cannot_raise_a_limit(self):
        path = guarded(self.root/"inputs/profile-evidence64.json")
        changed = json.loads(read(path));changed["limits"]["evidence_bytes"] += 1
        path.write_text(json.dumps(changed))
        amendment = guarded(self.root/"inputs/resource-amendment-001.json")
        value = json.loads(read(amendment))
        value["next_profile"]["sha256"] = hashlib.sha256(read(path)).hexdigest()
        amendment.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError,"EvidenceProfileIdentity"):
            select_profile(self.root,"evidence64")

    def test_unknown_profile_is_not_an_implicit_upgrade(self):
        with self.assertRaisesRegex(ValueError,"UnknownEvidenceProfile"):
            select_profile(self.root,"unbounded")

if __name__ == "__main__": unittest.main()
