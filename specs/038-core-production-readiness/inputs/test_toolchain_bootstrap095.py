"""Installed payload metadata must match the exact admitted closure."""
import base64
import copy
import unittest

from toolchain_bootstrap095 import verify_installed


class InstalledClosureTests(unittest.TestCase):
    root = '/nix/store/' + '0' * 32 + '-compiler'
    library = '/nix/store/' + '1' * 32 + '-library'

    def values(self):
        return {self.root: dict(narSize=100, narHash='sha256-' + 'A' * 43 + '=',
                               references=[self.library, self.root], signatures=['key:signature']),
                self.library: dict(narSize=20, narHash='sha256-' + 'A' * 43 + '=', references=[])}

    def test_exact_payload_and_dependencies_ignore_registration_metadata(self):
        expected = self.values()
        actual = copy.deepcopy(expected)
        actual[self.root].update(registrationTime=123, ultimate=False)
        actual[self.root]['references'].reverse()
        verify_installed(expected, actual, [self.root])
        self.assertEqual(expected, self.values())

    def test_changed_hash_size_or_dependency_rejects(self):
        expected = self.values()
        changed_hash = 'sha256-' + base64.b64encode(b'x' * 32).decode()
        for update in [dict(narHash=changed_hash), dict(narSize=101),
                       dict(references=[self.library])]:
            actual = copy.deepcopy(expected)
            actual[self.root].update(update)
            with self.subTest(update=update), self.assertRaises(ValueError):
                verify_installed(expected, actual, [self.root])

    def test_missing_and_additional_paths_reject(self):
        expected = self.values()
        missing = {self.root: expected[self.root]}
        extra = copy.deepcopy(expected)
        extra['/nix/store/' + '2' * 32 + '-extra'] = copy.deepcopy(expected[self.library])
        for actual in [missing, extra]:
            with self.subTest(actual=actual), self.assertRaises(ValueError):
                verify_installed(expected, actual, [self.root])

    def test_equal_totals_do_not_hide_changed_individual_objects(self):
        expected = self.values()
        actual = copy.deepcopy(expected)
        actual[self.root]['narSize'] += 1
        actual[self.library]['narSize'] -= 1
        with self.assertRaises(ValueError):
            verify_installed(expected, actual, [self.root])


if __name__ == '__main__':
    unittest.main()
