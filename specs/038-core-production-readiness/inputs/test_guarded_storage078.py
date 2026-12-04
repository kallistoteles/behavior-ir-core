"""Protected entries must be refused before metadata, including indirect inventories."""
import stat
import unittest
from pathlib import Path
from types import SimpleNamespace
from guarded_storage078 import footprints, admit


class Entries:
    def __init__(self, rows): self.rows = rows
    def __iter__(self): return iter(self.rows)
    def __enter__(self): return iter(self.rows)
    def __exit__(self, *args): pass


def entry(path, *, inode=1, size=7, directory=False, forbidden=False):
    def inspect(**kwargs):
        if forbidden: raise AssertionError('ForbiddenMetadataAccess')
        return SimpleNamespace(st_mode=stat.S_IFDIR if directory else stat.S_IFREG,
                               st_dev=1, st_ino=inode, st_size=size)
    return SimpleNamespace(name=Path(path).name, path=path, stat=inspect)


class InventoryTests(unittest.TestCase):
    def scan(self, rows): return lambda path: Entries(rows.get(str(path), []))

    def test_reserved_mir_is_counted_without_metadata(self):
        path='/owned/core.mir'
        self.assertEqual(footprints({'cache': '/owned'}, scan=self.scan({
            '/owned': [entry(path, forbidden=True)]}), guard=Path,
            reserved={path: 50023034}), {'cache': 50023034})

    def test_unknown_protected_name_refused_before_metadata(self):
        for name in ['parameters.bin', 'compression_prover_key.bin']:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'ProtectedInventory'):
                footprints({'cache': '/owned'}, scan=self.scan({
                    '/owned': [entry('/owned/'+name, forbidden=True)]}), guard=Path, reserved={})

    def test_nested_roles_and_hardlinks_count_once(self):
        rows={'/owned': [entry('/owned/tmp', directory=True), entry('/owned/a', inode=2)],
              '/owned/tmp': [entry('/owned/tmp/b', inode=2), entry('/owned/tmp/c', inode=3)]}
        self.assertEqual(footprints({'cache': '/owned', 'temporary': '/owned/tmp'},
            scan=self.scan(rows), guard=Path, reserved={}), {'cache': 0, 'temporary': 14})

    def test_each_cap_and_floor_is_enforced_prospectively(self):
        limits={'cache_bytes': 100, 'temporary_bytes': 100, 'evidence_bytes': 100,
                'combined_bytes': 250, 'root_admission_bytes': 100, 'data_admission_bytes': 100}
        usage={'cache': 30, 'temporary': 30, 'artifacts': 30, 'shared_store': 0}
        free={'root': 200, 'data': 200}
        admit(limits, usage, free, cache_growth=20)
        for change in [dict(cache_growth=71), dict(temporary_growth=71),
                       dict(evidence_growth=71), dict(cache_growth=60, temporary_growth=60, evidence_growth=60),
                       dict(cache_growth=60, temporary_growth=50), dict(data_growth=101)]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                admit(limits, usage, free, **change)
        with self.assertRaises(ValueError): admit(limits, usage, free, cache_growth=True)


if __name__ == '__main__': unittest.main()
