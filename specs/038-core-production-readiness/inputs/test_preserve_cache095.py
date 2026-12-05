"""Caller preparation must persist recovery ancestors and exclude advertised CLI names."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import preserve_cache095 as cohort


class CohortTests(unittest.TestCase):
    def test_cli_application_names_are_not_cache_candidates(self):
        for name in ['behavior-c0446d50ea56a86b', 'behavior-0000000000000000']:
            with self.subTest(name=name):
                self.assertIsNone(cohort.classify(name))

    def test_supported_cache_names_keep_exact_dependency_stamps(self):
        self.assertEqual(cohort.classify('behavior_core-358f4be233398d27'),
                         ('elf', 'behavior_core-358f4be233398d27.d'))
        self.assertEqual(cohort.classify('libzerocopy-d3fdf579e95d096e.rlib'),
                         ('rlib', 'zerocopy-d3fdf579e95d096e.d'))
        self.assertEqual(cohort.classify('libzerocopy-d3fdf579e95d096e.rmeta'),
                         ('rmeta', 'zerocopy-d3fdf579e95d096e.d'))

    def test_protected_and_unrecognized_names_reject_without_access(self):
        for name in ['parameters.bin', 'compression_prover_key.bin',
                     'libbehavior_core-3c84244afc5e1a4f.rlib',
                     'libbehavior_core-3c84244afc5e1a4f.rmeta',
                     'libcleanup126-0000000000000000.rlib', '../escape',
                     'library-without-hash.rlib', 'other.so']:
            with self.subTest(name=name), patch.object(Path, 'stat', side_effect=AssertionError('access')):
                self.assertIsNone(cohort.classify(name))

    def test_actual_prepare_syncs_new_recovery_roots_and_their_parents(self):
        actual_feature = cohort.F
        allocation = cohort.select_allocation(actual_feature, 'phase66')
        profile = cohort.select_profile(actual_feature, 'data-reserve3824')
        with tempfile.TemporaryDirectory(dir=cohort.P / 'tmp', prefix='cohort095-') as name:
            root = Path(name)
            feature = root / 'feature'
            (feature / 'inputs').mkdir(parents=True)
            (feature / 'evidence').mkdir()
            for source in cohort.NAMES:
                (feature / 'inputs' / source).write_bytes(cohort.read(actual_feature / 'inputs' / source))
            (feature / 'evidence/current-native-quality-022.json').write_text(json.dumps(dict(files_manifest={})))
            controls = root / 'closed-cache095-controls002'
            controls.mkdir()
            controls.joinpath('green.json').write_text(json.dumps(dict(exit_code=0, tests=13,
                source_hashes={source: cohort.sha(cohort.read(feature / 'inputs' / source))
                               for source in ['closed_cache095.py', 'test_closed_cache095.py']})))
            (root / 'tmp').mkdir()
            cargo = root / 'target/debug/deps'
            cargo.mkdir(parents=True)
            cargo.joinpath('fixture-1111111111111111').write_bytes(b'\x7fELF' + b'x' * 1024)
            cargo.joinpath('fixture-1111111111111111.d').write_bytes(b'fixture dependency')
            work = root / 'custody'
            temporary = root / 'tmp/custody'
            synced = []
            original_sync = cohort.sync_retained
            def sync(files, directories):
                original_sync(files, directories)
                synced.extend(directories)
            with (patch.object(cohort, 'P', root), patch.object(cohort, 'W', work),
                  patch.object(cohort, 'T', temporary), patch.object(cohort, 'F', feature),
                  patch.object(cohort, 'E', feature / 'evidence'),
                  patch.object(cohort, 'select_allocation', return_value=allocation),
                  patch.object(cohort, 'select_profile', return_value=profile),
                  patch.object(cohort, 'observe', return_value=(dict(cache=0, temporary=0, artifacts=0, shared_store=0),
                                                               dict(root=64 * 1024**3, data=64 * 1024**3))),
                  patch.object(cohort, 'canonical', return_value=(b'closed receipt', b'unchanged source', 2**80)),
                  patch.object(cohort, 'verify'), patch.object(cohort, 'sync_retained', side_effect=sync),
                  patch.object(cohort.sys, 'argv', ['preserve_cache095.py', 'prepare']),
                  contextlib.redirect_stdout(io.StringIO())):
                cohort.main()
            self.assertTrue((work / 'plan.json').exists())
            for directory in [work, work.parent, work / 'records', work / 'archives',
                              temporary, temporary.parent]:
                with self.subTest(directory=directory):
                    self.assertIn(directory, synced)


if __name__ == '__main__':
    unittest.main()
