"""Preservation failures must leave complete recoverable bytes and honest records."""
import copy
import gzip
import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import closed_cache095 as helper
from closed_cache095 import preserve_one

P = Path('/var/tmp/behavior-ir-core036-v2/w039')


class ClosedCacheTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=P / 'tmp', prefix='closed095-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'original'
        self.staged = self.root / 'staged.gz'
        self.final = self.root / 'final.gz'
        self.raw = bytes(range(256)) * 64
        self.source.write_bytes(self.raw)
        self.expected = hashlib.sha256(self.raw).hexdigest()
        self.records = []

    def preserve(self, record=None, **options):
        return preserve_one(self.source, self.staged, self.final,
                            expected_sha256=self.expected,
                            persist_record=record or self.records.append,
                            max_encoded_bytes=options.pop('max_encoded_bytes', 16384),
                            **options)

    def test_complete_recovery_and_metadata_are_recorded_before_removal(self):
        info = self.source.stat()
        def record(row):
            self.assertTrue(self.source.exists())
            self.assertTrue(self.staged.exists())
            self.assertFalse(self.final.exists())
            self.assertEqual(gzip.decompress(self.staged.read_bytes()), self.raw)
            self.assertEqual(row['source_sha256'], self.expected)
            self.assertEqual(row['source_bytes'], len(self.raw))
            self.assertEqual(row['mode'], info.st_mode & 0o7777)
            self.assertEqual(row['mtime_ns'], info.st_mtime_ns)
            self.assertEqual(row['atime_ns'], info.st_atime_ns)
            self.assertEqual(row['uid'], info.st_uid)
            self.assertEqual(row['gid'], info.st_gid)
            self.assertEqual(row['inode'], info.st_ino)
            self.assertEqual(row['device'], info.st_dev)
            self.assertEqual(row['source'], str(self.source))
            self.assertEqual(row['temporary_archive'], str(self.staged))
            self.assertEqual(row['archive'], str(self.final))
            self.assertEqual(row['archive_bytes'], self.staged.stat().st_size)
            self.assertEqual(row['archive_sha256'], hashlib.sha256(self.staged.read_bytes()).hexdigest())
            self.records.append(copy.deepcopy(row))
        row = self.preserve(record)
        self.assertEqual(self.records, [row])
        self.assertFalse(self.source.exists())
        self.assertFalse(self.staged.exists())
        self.assertEqual(gzip.decompress(self.final.read_bytes()), self.raw)
        self.assertEqual(row['source_sha256'], self.expected)
        self.assertEqual(row['source_bytes'], len(self.raw))
        self.assertEqual(row['mode'], info.st_mode & 0o7777)
        self.assertEqual(row['mtime_ns'], info.st_mtime_ns)
        self.assertEqual(row['uid'], info.st_uid)
        self.assertEqual(row['gid'], info.st_gid)
        self.assertEqual(row['temporary_archive'], str(self.staged))
        self.assertEqual(row['archive'], str(self.final))

    def test_archive_sync_precedes_record_and_source_removal(self):
        events = []
        original_sync = helper.sync_retained
        original_unlink = Path.unlink
        def sync(files, directories):
            original_sync(files, directories)
            if self.staged in files and self.staged.parent in directories:
                events.append('archive-synced')
        def record(row):
            self.assertIn('archive-synced', events)
            events.append('record-persisted')
            self.records.append(copy.deepcopy(row))
        def unlink(path, *args, **kwargs):
            if path == self.source:
                self.assertIn('record-persisted', events)
                self.assertLess(events.index('archive-synced'), events.index('record-persisted'))
                events.append('source-removed')
            return original_unlink(path, *args, **kwargs)
        with patch.object(helper, 'sync_retained', side_effect=sync), patch.object(Path, 'unlink', new=unlink):
            self.preserve(record)
        self.assertIn('source-removed', events)
        self.assertLess(events.index('record-persisted'), events.index('source-removed'))

    def test_failed_record_does_not_remove_original(self):
        def record(row):
            raise OSError('record not durable')
        with self.assertRaises(OSError):
            self.preserve(record)
        self.assertEqual(self.source.read_bytes(), self.raw)
        self.assertEqual(gzip.decompress(self.staged.read_bytes()), self.raw)
        self.assertFalse(self.final.exists())

    def test_original_changed_after_record_is_not_removed(self):
        def record(row):
            self.records.append(row)
            self.source.write_bytes(b'changed source')
        with self.assertRaises(ValueError):
            self.preserve(record)
        self.assertEqual(self.source.read_bytes(), b'changed source')
        self.assertEqual(gzip.decompress(self.staged.read_bytes()), self.raw)

    def test_transport_corrupted_after_record_does_not_remove_original(self):
        def record(row):
            self.records.append(row)
            self.staged.write_bytes(b'corrupt transport')
        with self.assertRaises((ValueError, OSError, EOFError)):
            self.preserve(record)
        self.assertEqual(self.source.read_bytes(), self.raw)

    def test_failed_promotion_retains_complete_temporary_recovery(self):
        with patch('closed_cache095.os.link', side_effect=OSError('promotion failure')):
            with self.assertRaises(OSError):
                self.preserve()
        self.assertEqual(len(self.records), 1)
        self.assertEqual(gzip.decompress(self.staged.read_bytes()), self.raw)
        self.assertFalse(self.final.exists())
        if self.source.exists():
            self.assertEqual(self.source.read_bytes(), self.raw)

    def test_failed_final_name_sync_keeps_previously_durable_temporary_name(self):
        original_sync = helper.sync_retained
        def sync(files, directories):
            if self.final in files:
                raise OSError('final name not durable')
            original_sync(files, directories)
        with patch.object(helper, 'sync_retained', side_effect=sync):
            with self.assertRaises(OSError):
                self.preserve()
        self.assertEqual(len(self.records), 1)
        self.assertTrue(self.staged.exists())
        self.assertEqual(gzip.decompress(self.staged.read_bytes()), self.raw)
        if self.final.exists():
            self.assertEqual(gzip.decompress(self.final.read_bytes()), self.raw)

    def test_wrong_expected_source_rejects_before_archive_creation(self):
        self.expected = '0' * 64
        with self.assertRaises(ValueError):
            self.preserve()
        self.assertEqual(self.source.read_bytes(), self.raw)
        self.assertFalse(self.staged.exists())
        self.assertFalse(self.final.exists())
        self.assertFalse(self.records)

    def test_bound_and_no_space_saving_leave_source_and_no_retirement_record(self):
        with self.assertRaises(ValueError):
            self.preserve(max_encoded_bytes=64)
        self.assertEqual(self.source.read_bytes(), self.raw)
        self.assertFalse(self.records)
        self.staged.unlink(missing_ok=True)
        self.source.write_bytes(b'a')
        self.expected = hashlib.sha256(b'a').hexdigest()
        with self.assertRaises(ValueError):
            self.preserve()
        self.assertEqual(self.source.read_bytes(), b'a')
        self.assertFalse(self.records)

    def test_existing_destination_or_staging_file_is_never_overwritten(self):
        for path in [self.staged, self.final]:
            with self.subTest(path=path):
                path.write_bytes(b'existing bytes')
                with self.assertRaises((ValueError, FileExistsError)):
                    self.preserve()
                self.assertEqual(path.read_bytes(), b'existing bytes')
                self.assertEqual(self.source.read_bytes(), self.raw)
                path.unlink()

    def test_symlink_and_multiple_link_source_are_refused(self):
        alias = self.root / 'alias'
        alias.symlink_to(self.source)
        with self.assertRaises(ValueError):
            preserve_one(alias, self.staged, self.final, expected_sha256=self.expected,
                         persist_record=self.records.append, max_encoded_bytes=16384)
        alias.unlink()
        alias.hardlink_to(self.source)
        with self.assertRaises(ValueError):
            self.preserve()
        self.assertEqual(self.source.read_bytes(), self.raw)
        self.assertFalse(self.staged.exists())

    def test_protected_names_are_rejected_before_metadata_access(self):
        for name in ['parameters.bin', 'compression_prover_key.bin', 'core.mir',
                     'feature-before038.json', 'cleanup126-archive.gz',
                     'libbehavior_core-3c84244afc5e1a4f.rlib',
                     'libbehavior_core-3c84244afc5e1a4f.rmeta']:
            for position in range(3):
                for is_parent in [False, True]:
                    paths = [self.source, self.staged, self.final]
                    paths[position] = self.root / name / 'ordinary' if is_parent else self.root / name
                    with (self.subTest(name=name, position=position, is_parent=is_parent),
                          patch.object(Path, 'stat', side_effect=AssertionError('stat access')),
                          patch.object(Path, 'lstat', side_effect=AssertionError('lstat access')),
                          patch.object(Path, 'open', side_effect=AssertionError('open access')),
                          patch.object(os, 'stat', side_effect=AssertionError('os.stat access')),
                          patch.object(os, 'lstat', side_effect=AssertionError('os.lstat access')),
                          patch.object(os, 'open', side_effect=AssertionError('os.open access')),
                          patch('builtins.open', side_effect=AssertionError('builtin open access'))):
                        with self.assertRaises(ValueError):
                            preserve_one(*paths, expected_sha256=self.expected,
                                         persist_record=self.records.append, max_encoded_bytes=16384)

    def test_invalid_bounds_reject_before_creating_files(self):
        for bound in [True, 0, -1, 8 * 1024**2 + 1]:
            with self.subTest(bound=bound), self.assertRaises(ValueError):
                self.preserve(max_encoded_bytes=bound)
        self.assertFalse(self.staged.exists())
        self.assertTrue(self.source.exists())


if __name__ == '__main__':
    unittest.main()
