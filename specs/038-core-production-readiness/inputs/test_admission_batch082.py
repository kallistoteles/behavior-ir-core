"""Complete output, coverage, mutation and source-guard orchestration controls."""
import copy
import json
import unittest

import admission_batch082 as batch
from admission_batch082 import run_cases


def observation(path, body='full typed module', ok=True):
    result = dict(report=json.dumps(dict(ok=ok)), module_debug=body if ok else None)
    return dict(path=path, text_admission=result, wire_admission=copy.deepcopy(result))


def process(rows, code=0, stderr=b''):
    return code, b''.join(json.dumps(row).encode() + b'\n' for row in rows), stderr


def outcomes():
    original = [observation('a'), observation('b', ok=False)]
    mutant = copy.deepcopy(original)
    mutant[1]['text_admission']['report'] = json.dumps(dict(ok=False, errors=['changed']))
    mutant[1]['wire_admission'] = copy.deepcopy(mutant[1]['text_admission'])
    return dict(baseline=process(original), candidate=process(original), mutant=process(mutant))


class BatchTests(unittest.TestCase):
    def run_batch(self, values):
        return run_cases(lambda label: values[label], lambda: None, ['a', 'b'], 'b')

    def test_complete_ordered_results_and_expected_real_mutant(self):
        result = self.run_batch(outcomes())
        self.assertEqual(result, dict(cases=2, admitted=1, rejected=1, changed_mutant_paths=['b']))

    def test_safe_but_wrong_typed_body_and_noisy_or_failed_child_reject(self):
        for change in ['body', 'stderr', 'exit']:
            values = outcomes()
            if change == 'body':
                values['candidate'] = process([observation('a', 'different typed body'), observation('b', ok=False)])
            elif change == 'stderr':
                values['candidate'] = (0, values['candidate'][1], b'warning')
            else:
                values['candidate'] = (1, values['candidate'][1], b'')
            with self.assertRaises(ValueError):
                self.run_batch(values)

    def test_omitted_duplicate_reordered_and_wrong_typed_rows_reject(self):
        for rows in [[observation('a')], [observation('a'), observation('a')],
                     [observation('b'), observation('a')],
                     [observation('a'), dict(path='b', text_admission={}, wire_admission={})]]:
            values = outcomes()
            values['baseline'] = values['candidate'] = process(rows)
            with self.assertRaises(ValueError):
                self.run_batch(values)

    def test_unchanged_or_wrong_fixture_mutant_never_qualifies(self):
        for change in ['unchanged', 'other-path']:
            values = outcomes()
            values['mutant'] = (values['baseline'] if change == 'unchanged'
                else process([observation('a', 'changed'), observation('b', ok=False)]))
            with self.assertRaises(ValueError):
                self.run_batch(values)

    def test_source_checks_surround_the_real_execution_and_run_after_failure(self):
        for fail in [False, True]:
            events = []
            def execute(label):
                events.append(label)
                if fail and label == 'candidate':
                    raise RuntimeError('injected child failure')
                return outcomes()[label]
            def check():
                events.append('source')
            if fail:
                with self.assertRaises(RuntimeError):
                    run_cases(execute, check, ['a', 'b'], 'b')
                self.assertEqual(events, ['source', 'baseline', 'candidate', 'source'])
            else:
                run_cases(execute, check, ['a', 'b'], 'b')
                self.assertEqual(events, ['source', 'baseline', 'candidate', 'mutant', 'source'])

    def test_changed_source_after_successful_children_prevents_acceptance(self):
        calls = []
        def check():
            calls.append(None)
            if len(calls) == 2:
                raise ValueError('source changed')
        with self.assertRaises(ValueError):
            run_cases(lambda label: outcomes()[label], check, ['a', 'b'], 'b')

    def test_outer_source_guard_covers_early_compilation_and_control_failures(self):
        for fail in [False, True]:
            events = []
            def action():
                events.append('early-child')
                if fail:
                    raise RuntimeError('early compiler/control failed')
                return 'complete'
            def check():
                events.append('source')
            if fail:
                with self.assertRaises(RuntimeError):
                    batch.run_guarded(check, action)
            else:
                self.assertEqual(batch.run_guarded(check, action), 'complete')
            self.assertEqual(events, ['source', 'early-child', 'source'])


if __name__ == '__main__':
    unittest.main()
