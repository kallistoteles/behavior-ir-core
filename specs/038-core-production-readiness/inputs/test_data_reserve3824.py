"""Prospective16MiB reserve amendment; every other resource bound stays fixed."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
import run


class Reserve(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=guarded(P / 'tmp'), prefix='reserve3824-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        guarded(self.root / 'inputs').mkdir()
        for path in (F / 'inputs').iterdir():
            if not (path.name.endswith('.json') and path.name.startswith(
                    ('profile-', 'allocation', 'resource-amendment-'))):
                continue
            guarded(self.root / 'inputs' / path.name).write_bytes(read(guarded(path)))

    def test_exact_reserve_change(self):
        base, _ = run.select_profile(self.root, 'production-evidence176')
        selected, _ = run.select_profile(self.root, 'data-reserve3824')
        old, new = json.loads(read(base)), json.loads(read(selected))
        for field in ['data_admission_bytes', 'data_stop_bytes']:
            self.assertEqual(new['limits'][field], 4009754624)
            self.assertEqual(old['limits'][field] - new['limits'][field], 16 * 1024**2)
            new['limits'][field] = old['limits'][field]
        for field in ['record_id', 'reason']:
            new[field] = old[field]
        self.assertEqual(new, old)

    def test_rebound_other_limits_rejected(self):
        path = self.root / 'inputs/profile-data-reserve3824.json'
        original = json.loads(read(path))
        for field in original['limits']:
            changed = copy.deepcopy(original)
            changed['limits'][field] += 1
            raw = json.dumps(changed).encode()
            path.write_bytes(raw)
            with patch.object(run, 'DATA_RESERVE3824_SHA', hashlib.sha256(raw).hexdigest(), create=True):
                with self.assertRaisesRegex(ValueError, 'DataReserveProfileIdentity'):
                    run.select_profile(self.root, 'data-reserve3824')

    def test_forged_amendment_rejected(self):
        path = self.root / 'inputs/resource-amendment-008.json'
        original = json.loads(read(path))
        for change in [{'hidden_budget': 1}, {'only_resource_changes': []},
                       {'allocation': {'path': 'inputs/allocation.json', 'sha256': '0' * 64}}]:
            changed = copy.deepcopy(original)
            changed.update(change)
            path.write_text(json.dumps(changed))
            with self.assertRaisesRegex(ValueError, 'DataReserveAmendmentIdentity'):
                run.select_profile(self.root, 'data-reserve3824')

    def test_prior_profiles_default_and_unknown_unchanged(self):
        names = ['profile-qa-opt1.json', 'profile-production-evidence160.json',
                 'profile-production-evidence176.json']
        before = [read(self.root / 'inputs' / name) for name in names]
        run.select_profile(self.root, 'data-reserve3824')
        self.assertEqual(before, [read(self.root / 'inputs' / name) for name in names])
        self.assertEqual(run.select_profile(self.root, 'standard')[0].name, 'profile-qa-opt1.json')
        with self.assertRaisesRegex(ValueError, 'UnknownEvidenceProfile'):
            run.select_profile(self.root, 'data-reserve-unbounded')


if __name__ == '__main__':
    unittest.main()
