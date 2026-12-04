"""Fail-first contract for the existing free-function diagnostic entry."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent))
from admission_min_artifact080 import root_contract
import admission_minimize080


class DiagnosticRootContract(unittest.TestCase):
    def test_existing_free_wrapper_is_the_complete_selected_subject(self):
        value = root_contract('admission080expr002')
        self.assertEqual(value, dict(
            root='crate::admit::typecheck::check_expr', name='check_expr',
            owner='crates/behavior-core/src/admit/typecheck.rs',
            marker='pub(crate) fn check_expr(',
            scope='check_expr-and-expression-dependencies-only'))

    def test_unsupported_inherent_and_unregistered_roots_fail_before_metadata(self):
        with patch.object(Path, 'stat', side_effect=AssertionError('metadata access')):
            for name in ['admission080expr001', 'expr', '../admission080expr002',
                         'admission080expr003', '', True, None]:
                with self.subTest(name=name):
                    with self.assertRaisesRegex(ValueError, 'UnregisteredDiagnosticRoot'):
                        root_contract(name)

    def test_driver_rejects_the_unsupported_root_before_owned_filesystem_setup(self):
        with patch.object(sys, 'argv', ['admission_minimize080.py', 'admission080expr001']), \
             patch.object(admission_minimize080, 'guarded', side_effect=AssertionError('owned setup accessed')):
            with self.assertRaisesRegex(ValueError, 'UnregisteredDiagnosticRoot'):
                admission_minimize080.main()


if __name__ == '__main__':
    unittest.main()
