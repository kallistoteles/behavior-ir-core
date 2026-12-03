"""Independent acceptance checks for all original products, using retained full bytes."""
import gzip
import io
import json
import math
from pathlib import Path
import sys
import unittest

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded

KEYS = {'invocation', 'bundle', 'commit_arguments', 'transition_record',
        'before_history', 'after_history', 'post_state', 'original_property_outcomes'}
mode = sys.argv.pop(1)
root = guarded(Path(sys.argv.pop(1))) if mode == 'result' else None


def decoded(path):
    with gzip.GzipFile(fileobj=io.BytesIO(read(path))) as stream:
        raw = stream.read(32 * 1024**2 + 1)
    if len(raw) > 32 * 1024**2:
        raise ValueError('CompleteObservationBound')
    return raw


class CompleteEndpoint(unittest.TestCase):
    def test_complete_native_products(self):
        if mode == 'legacy-red':
            value = json.loads(read(F / 'evidence/prepared-replay-endpoint-cost-067.json'))
            self.assertTrue(value['cohorts']['candidate']['native_result']['full_original_eight_observations'],
                            'Legacy endpoint omits required complete original observations')
            return
        self.assertEqual(mode, 'result')
        result = json.loads(read(root / 'result.json'))
        self.assertEqual(result['format'], 'core038.complete-endpoint.v1')
        self.assertTrue(result['full_original_eight_observations'])
        self.assertFalse(result['whole_product_complete'])
        self.assertFalse(result['debug_assertions'])
        rows = result['all_samples']
        self.assertEqual(len(rows), result['warmup'] + result['sample_count'])
        measured = []
        for i, row in enumerate(rows):
            self.assertEqual(row['index'], i)
            self.assertEqual(row['position'], result['initial_history'] + i + 1)
            self.assertEqual(row['product_plus_audit_ns'], row['complete_ns'] + row['audit_ns'])
            self.assertGreater(row['audit_ns'], 0)
            self.assertGreater(row['reference_ns'], 0)
            expected_raw = decoded(root / 'observations' / f'reference-{i:04}.json.gz')
            actual_raw = decoded(root / 'observations' / f'actual-{i:04}.json.gz')
            self.assertLessEqual(len(expected_raw), 32 * 1024**2)
            self.assertLessEqual(len(actual_raw), 32 * 1024**2)
            self.assertEqual(actual_raw, expected_raw)
            actual = json.loads(actual_raw)
            self.assertEqual(set(actual), KEYS)
            self.assertEqual(actual['transition_record'], actual['commit_arguments']['record'])
            self.assertEqual(actual['after_history']['position'], row['position'])
            self.assertEqual(actual['before_history']['position'] + 1, row['position'])
            self.assertEqual(actual['original_property_outcomes'], {'status': 'Valid'})
            self.assertEqual(actual['post_state']['children']['c0000']['phase'],
                             'Terminal' if i % 2 == 0 else 'Active')
            response = read(root / 'responses' / f'response-{i:04}.json')
            self.assertEqual(json.loads(response), actual['invocation'])
            if i >= result['warmup']:
                measured.append(row['complete_ns'])
        measured.sort()
        for quantile in [50, 95]:
            self.assertEqual(result[f'p{quantile}_ns'],
                             measured[math.ceil(len(measured) * quantile / 100) - 1])
        for row in result['amortization']:
            count = row['operations']
            self.assertEqual(row['establishment_plus_native_operations_ns'],
                             result['establishment_ns'] + sum(r['complete_ns'] for r in rows[:count]))
            self.assertEqual(row['including_audits_ns'], result['establishment_ns'] +
                             sum(r['product_plus_audit_ns'] for r in rows[:count]))


if __name__ == '__main__':
    unittest.main()
