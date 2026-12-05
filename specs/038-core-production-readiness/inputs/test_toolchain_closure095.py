"""Remote closure metadata is bounded accounting input, never payload acceptance."""
import copy
import unittest

from toolchain_closure095 import checked_closure


class ClosureTests(unittest.TestCase):
    compiler = '/nix/store/' + '0' * 32 + '-compiler'
    library = '/nix/store/' + '1' * 32 + '-library'
    unrelated = '/nix/store/' + '2' * 32 + '-unrelated'

    def values(self):
        return {self.compiler: dict(narSize=100, narHash='sha256-' + 'A' * 43 + '=',
                                   references=[self.library, self.compiler]),
                self.library: dict(narSize=20, narHash='sha256-' + 'A' * 43 + '=', references=[])}

    def test_complete_reachable_graph_counts_each_path_once(self):
        data = self.values()
        expected = copy.deepcopy(data)
        result = checked_closure(data, [self.compiler])
        self.assertEqual(result['paths'], sorted(data))
        self.assertEqual(result['nar_bytes'], 120)
        self.assertEqual(data, expected)

    def test_input_order_does_not_change_accounting(self):
        data = self.values()
        reverse = dict(reversed(list(data.items())))
        self.assertEqual(checked_closure(data, [self.compiler]),
                         checked_closure(reverse, [self.compiler]))

    def test_multiple_disjoint_roots_are_accepted(self):
        data = self.values()
        data[self.unrelated] = copy.deepcopy(data[self.library])
        self.assertEqual(checked_closure(data, [self.compiler, self.unrelated])['nar_bytes'], 140)

    def test_malformed_root_shapes_reject(self):
        for roots in [None, self.compiler, True, [False], [None]]:
            with self.subTest(roots=roots), self.assertRaises(ValueError):
                checked_closure(self.values(), roots)

    def test_missing_root_or_reference_rejects(self):
        data = self.values()
        for value, roots in [({self.library: data[self.library]}, [self.compiler]),
                             ({self.compiler: data[self.compiler]}, [self.compiler]),
                             (data, [self.unrelated]), (data, []),
                             (data, [self.compiler, self.compiler])]:
            with self.subTest(value=value, roots=roots), self.assertRaises(ValueError):
                checked_closure(value, roots)

    def test_unreachable_extra_objects_are_not_hidden_in_total(self):
        data = self.values()
        data[self.unrelated] = copy.deepcopy(data[self.library])
        with self.assertRaises(ValueError):
            checked_closure(data, [self.compiler])

    def test_invalid_store_paths_reject_without_reinterpretation(self):
        for path in ['/other/path', '/nix/store/' + 'e' * 32 + '-wrong',
                     '/nix/store/' + '0' * 32 + '-name/../escape',
                     self.compiler + '/child', self.compiler + '\n']:
            data = self.values()
            data[path] = data.pop(self.compiler)
            data[path]['references'] = [path if ref == self.compiler else ref
                                        for ref in data[path]['references']]
            with self.subTest(path=path), self.assertRaises(ValueError):
                checked_closure(data, [path])

    def test_sizes_are_positive_bounded_integers_not_booleans(self):
        for size in [True, False, -1, 0, '100', 512 * 1024**2 + 1]:
            data = self.values()
            data[self.compiler]['narSize'] = size
            with self.subTest(size=size), self.assertRaises(ValueError):
                checked_closure(data, [self.compiler])

    def test_hash_and_reference_shapes_reject(self):
        for change in [dict(narHash='not-a-hash'), dict(narHash='sha256-AA=='),
                       dict(narHash='sha256-' + 'A' * 42 + '!='),
                       dict(references='not-a-list'), dict(references=[self.library, self.library]),
                       dict(references=[False])]:
            data = self.values()
            data[self.compiler].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                checked_closure(data, [self.compiler])

    def test_node_and_total_bounds_are_independent(self):
        data = {}
        for index in range(65):
            path = '/nix/store/' + '0' * 30 + str(index).zfill(2) + '-entry'
            data[path] = dict(narSize=1, narHash='sha256-' + 'A' * 43 + '=', references=[])
        paths = list(data)
        for left, right in zip(paths, paths[1:]):
            data[left]['references'] = [right]
        with self.assertRaises(ValueError):
            checked_closure(data, paths[:1])
        data = self.values()
        data[self.compiler]['narSize'] = data[self.library]['narSize'] = 400 * 1024**2
        data[self.unrelated] = copy.deepcopy(data[self.library])
        data[self.compiler]['references'].append(self.unrelated)
        with self.assertRaises(ValueError):
            checked_closure(data, [self.compiler])

    def test_invalid_object_shapes_reject(self):
        for data in [[], None, {}, {self.compiler: None},
                     {self.compiler: {'narSize': 1}}]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                checked_closure(data, [self.compiler])

    def test_exact_node_limit_is_accepted(self):
        data = {}
        for index in range(64):
            path = '/nix/store/' + '0' * 30 + str(index).zfill(2) + '-entry'
            data[path] = dict(narSize=1, narHash='sha256-' + 'A' * 43 + '=', references=[])
        paths = list(data)
        for left, right in zip(paths, paths[1:]):
            data[left]['references'] = [right]
        self.assertEqual(checked_closure(data, paths[:1])['nar_bytes'], 64)

    def test_exact_size_limits_accept_and_one_extra_byte_rejects(self):
        data = self.values()
        data[self.compiler]['narSize'] = data[self.library]['narSize'] = 512 * 1024**2
        self.assertEqual(checked_closure(data, [self.compiler])['nar_bytes'], 1024**3)
        data[self.unrelated] = dict(narSize=1, narHash='sha256-' + 'A' * 43 + '=', references=[])
        data[self.compiler]['references'].append(self.unrelated)
        with self.assertRaises(ValueError):
            checked_closure(data, [self.compiler])


if __name__ == '__main__':
    unittest.main()
