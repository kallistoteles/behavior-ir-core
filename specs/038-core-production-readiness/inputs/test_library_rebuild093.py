"""Dependency closure must include every consumer of a changed Lean module."""
import unittest
from pathlib import Path
from library_rebuild093 import resolve_dependencies, rebuild_order


class RebuildTests(unittest.TestCase):
    def test_change_rebuilds_transitive_consumers_in_dependency_order(self):
        graph = {'Core': [], 'Iter': ['Core'], 'Slice': ['Iter'],
                 'Std': ['Core', 'Slice'], 'Independent': ['Core']}
        self.assertEqual(rebuild_order(graph, {'Iter'}), ['Iter', 'Slice', 'Std'])

    def test_all_changed_components_and_deterministic_order(self):
        graph = {'Top': ['B', 'A'], 'B': [], 'A': [], 'Other': []}
        self.assertEqual(rebuild_order(graph, {'B', 'A'}), ['A', 'B', 'Top'])
        reverse = dict(reversed(list(graph.items())))
        self.assertEqual(rebuild_order(reverse, {'A', 'B'}), ['A', 'B', 'Top'])

    def test_invalid_graph_or_changed_node_cannot_silently_disappear(self):
        for graph, changed in [({'A': []}, {'missing'}),
                               ({'A': ['missing']}, {'A'}),
                               ({'A': ['B'], 'B': ['A']}, {'A'}),
                               ({'A': [], 'B': ['C'], 'C': ['B']}, {'A'}),
                               ({'A': [], 'B': ['C'], 'C': ['B']}, set()),
                               ({'A': [], 'B': ['missing']}, {'A'}),
                               ({'A': [], 'B': ['missing']}, set())]:
            with self.subTest(graph=graph), self.assertRaises(ValueError):
                rebuild_order(graph, changed)

    def test_actual_dependency_paths_bind_only_known_local_modules(self):
        known = {'A': 'A.olean', 'B.C': 'B/C.olean'}
        raw = b'/owned/lib/B/C.olean\n/sdk/Init.olean\n/owned/lib/B/C.olean\n'
        self.assertEqual(resolve_dependencies(raw, Path('/owned/lib'), known,
                                              [Path('/sdk')]), ['B.C'])
        raw += b'/owned/lib/A.olean\n'
        self.assertEqual(resolve_dependencies(raw, Path('/owned/lib'), known,
                                              [Path('/sdk')]), ['A', 'B.C'])

    def test_missing_local_module_or_unadmitted_path_rejects(self):
        for raw in [b'/owned/lib/Missing.olean\n', b'/owned/library/A.olean\n',
                    b'/owned/lib/../A.olean\n', b'relative/A.olean\n',
                    b'/owned/lib/A.lean\n', b'/unexpected/A.olean\n',
                    b'/sdk-other/A.olean\n', b'/sdk/../unexpected/A.olean\n']:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                resolve_dependencies(raw, Path('/owned/lib'), {'A': 'A.olean'},
                                     [Path('/sdk')])

    def test_external_parent_cannot_hide_unknown_local_dependency(self):
        with self.assertRaises(ValueError):
            resolve_dependencies(b'/owned/lib/Missing.olean\n', Path('/owned/lib'),
                                 {'A': 'A.olean'}, [Path('/owned')])

    def test_empty_external_only_and_empty_change(self):
        self.assertEqual(resolve_dependencies(b'', Path('/owned/lib'), {}, []), [])
        self.assertEqual(resolve_dependencies(b'/sdk/Init.olean\n',
                                              Path('/owned/lib'), {}, [Path('/sdk')]), [])
        self.assertEqual(rebuild_order({'A': []}, set()), [])


if __name__ == '__main__':
    unittest.main()
