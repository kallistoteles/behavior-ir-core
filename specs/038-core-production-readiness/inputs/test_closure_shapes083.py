"""Exact source framing before privately reshaping recursive closure interfaces."""
import copy
from pathlib import Path
import sys
import unittest

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read
from closure_shapes083 import reshape

ROOT = P / 'source-candidates/admission080combined001'
PATHS = ['crates/behavior-core/src/admit/graph.rs', 'crates/behavior-core/src/pretty.rs',
         'crates/behavior-core/src/admit/typecheck.rs']


class ClosureShapes(unittest.TestCase):
    def files(self):
        return {name: read(ROOT / name).decode() for name in PATHS}

    def test_exact_inverse_and_all_five_observed_closure_sites(self):
        original = self.files()
        changed, patches = reshape(original)
        self.assertEqual(len(patches), 5)
        recovered = dict(changed)
        for patch in reversed(patches):
            self.assertEqual(recovered[patch['path']].count(patch['after']), 1)
            recovered[patch['path']] = recovered[patch['path']].replace(patch['after'], patch['before'], 1)
        self.assertEqual(recovered, original)
        for path in PATHS:
            self.assertNotEqual(changed[path], original[path])
        self.assertNotIn('.for_each(|a| references(a, out))', changed[PATHS[0]])
        self.assertNotIn('.for_each(|a| walk(a, from))', changed[PATHS[2]])
        self.assertNotIn('.map(|d| signature_inner(d.body(), derived, cache, visiting))', changed[PATHS[2]])

    def test_unrelated_bytes_and_caller_inputs_are_preserved(self):
        original = self.files()
        before = copy.deepcopy(original)
        changed, patches = reshape(original)
        self.assertEqual(original, before)
        self.assertTrue(all('for ' in patch['after'] or 'match derived.get(name)' in patch['after'] for patch in patches))
        for tag in ['and', 'or']:
            self.assertIn('values.join(" ' + tag + ' ")', changed[PATHS[1]])

    def test_missing_or_duplicated_original_frames_refuse(self):
        original = self.files()
        for path in PATHS:
            damaged = dict(original)
            damaged[path] = ''
            with self.assertRaises(ValueError):
                reshape(damaged)
        duplicated = dict(original)
        duplicated[PATHS[0]] += '\n' + original[PATHS[0]]
        with self.assertRaises(ValueError):
            reshape(duplicated)


if __name__ == '__main__':
    unittest.main()
