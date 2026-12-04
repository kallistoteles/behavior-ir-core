"""Discriminating checks for whole native admission comparison and artifact intake."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import admission_native081 as native
from admission_native081 import compare, dependency_artifacts


class AdmissionNativeTests(unittest.TestCase):
    def test_complete_output_and_process_contract(self):
        original = (0, b'{"report":"same","module":"full body"}\n', b'')
        compare(original, original)
        for changed in [(1, original[1], b''), (0, original[1], b'warning'),
                        (0, b'{"report":"same","module":"different body"}\n', b''),
                        (0, original[1].rstrip(), b'')]:
            with self.assertRaises(ValueError):
                compare(original, changed)

    def test_failed_or_noisy_reference_is_not_a_valid_oracle(self):
        for row in [(1, b'partial', b''), (0, b'{}', b'panic'), (True, b'{}', b'')]:
            with self.assertRaises(ValueError):
                compare(row, row)

    def test_exact_cargo_artifact_selection(self):
        rows = [dict(reason='compiler-artifact', target=dict(name='serde', kind=['lib']),
                     filenames=['/owned/libserde-123.rmeta', '/owned/libserde-123.rlib']),
                dict(reason='compiler-artifact', target=dict(name='serde_derive', kind=['proc-macro']),
                     filenames=['/owned/libserde_derive-456.so'])]
        self.assertEqual(dependency_artifacts(rows, {'serde', 'serde_derive'}),
                         {'serde': '/owned/libserde-123.rlib',
                          'serde_derive': '/owned/libserde_derive-456.so'})
        for changed in [rows[:1], rows + [copy.deepcopy(rows[0])]]:
            with self.assertRaises(ValueError):
                dependency_artifacts(changed, {'serde', 'serde_derive'})

    def test_artifact_suffix_and_target_must_be_unambiguous(self):
        row = dict(reason='compiler-artifact', target=dict(name='serde', kind=['lib']),
                   filenames=['/owned/libserde-a.rlib', '/owned/libserde-b.rlib'])
        with self.assertRaises(ValueError):
            dependency_artifacts([row], {'serde'})
        row['filenames'] = ['/owned/libserde-a.rmeta']
        with self.assertRaises(ValueError):
            dependency_artifacts([row], {'serde'})

    def test_corpus_substitution_reordering_and_same_size_change(self):
        rows = [dict(path='a', text='one'), dict(path='b', text='two')]
        refs = [dict(path=row['path'], bytes=len(row['text'].encode()),
                     sha256=hashlib.sha256(row['text'].encode()).hexdigest()) for row in rows]
        native.checked_corpus(json.dumps(rows).encode(), refs)
        for changed in [rows[:1], list(reversed(rows)), [rows[0], rows[0]],
                        [rows[0], dict(path='b', text='six')]]:
            with self.assertRaises(ValueError):
                native.checked_corpus(json.dumps(changed).encode(), refs)

    def test_staged_subject_must_match_root_and_pinned_digest(self):
        raw = b'{"files":[]}'
        digest = hashlib.sha256(raw).hexdigest()
        self.assertEqual(native.checked_subject(raw, raw, digest), {'files': []})
        for staged, root, expected in [(raw + b' ', raw, digest),
                                       (raw, raw + b' ', digest), (raw, raw, '0' * 64)]:
            with self.assertRaises(ValueError):
                native.checked_subject(staged, root, expected)

    def test_file_bound_and_registered_tool_alias(self):
        with tempfile.TemporaryDirectory(dir=native.P / 'tmp', prefix='native081-control-') as name:
            root = Path(name)
            target = root / 'actual'
            target.write_bytes(b'abc')
            alias = root / 'alias'
            alias.symlink_to(target)
            digest = hashlib.sha256(b'abc').hexdigest()
            self.assertEqual(native.checked_tool(dict(path=str(alias), sha256=digest))['sha256'], digest)
            with self.assertRaises(ValueError):
                native.checked_file(target, 2)
            with self.assertRaises(ValueError):
                native.checked_file(alias)
            with self.assertRaises(ValueError):
                native.checked_tool(dict(path=str(alias), sha256='0' * 64))

    def test_exact_cargo_top_level_core_artifact_is_allowed(self):
        root = native.P / 'target/debug'
        self.assertEqual(native.artifact_path('behavior_core', str(root / 'libbehavior_core.rlib')),
                         root / 'libbehavior_core.rlib')
        self.assertEqual(native.artifact_path('serde', str(root / 'deps/libserde-123.rlib')),
                         root / 'deps/libserde-123.rlib')
        for name, path in [('serde', root / 'libserde.rlib'),
                           ('behavior_core', root / 'other.rlib'),
                           ('behavior_core', native.P / 'outside.rlib')]:
            with self.assertRaises(ValueError):
                native.artifact_path(name, str(path))


if __name__ == '__main__':
    unittest.main()
