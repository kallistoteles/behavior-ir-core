"""Fail-first contract for one registered256MiB output; general reads stay32MiB."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import guarded
import admission_artifact081 as artifact


class OneRegisteredOutput(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='artifact081-test-', dir=guarded(P))
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'behavior_core.llbc'
        self.path.write_bytes(b'{"full":"original"}\n')
        self.allowed = patch.object(artifact, 'ALLOWED', self.path)
        self.allowed.start()
        self.addCleanup(self.allowed.stop)
        self.reference = artifact.register(self.path)

    def test_exact_owned_bytes_and_declared_bound(self):
        self.assertEqual(artifact.CAP, 256 * 1024**2)
        self.assertEqual(self.reference['max_bytes'], 256 * 1024**2)
        self.assertEqual(artifact.checked(self.reference, self.path), self.path)

    def test_unregistered_or_protected_paths_reject_before_metadata(self):
        for path in [P / 'other/behavior_core.llbc', self.path.with_name('other.llbc'),
                     Path('/pretend/parameters.bin'), Path('/pretend/compression_prover_key.bin'),
                     Path('/pretend/core.mir')]:
            with self.subTest(path=str(path)):
                with patch.object(artifact, 'guarded', side_effect=AssertionError('unexpected access')):
                    with self.assertRaisesRegex(ValueError, 'AdmissionArtifactScope'):
                        artifact.register(path)
                    with self.assertRaisesRegex(ValueError, 'AdmissionArtifactScope'):
                        artifact.checked(dict(self.reference, path=str(path)), path)

    def test_forged_old_or_boolean_registration_rejects_before_access(self):
        for changes in [dict(max_bytes=True), dict(max_bytes=192 * 1024**2),
                        dict(max_bytes=artifact.CAP + 1), dict(format='core038.registered-admission-ir080.v1')]:
            with patch.object(artifact, 'guarded', side_effect=AssertionError('unexpected access')):
                with self.assertRaisesRegex(ValueError, 'AdmissionArtifactRegistration'):
                    artifact.checked(dict(self.reference, **changes), self.path)
        for value in [True, artifact.CAP + 1]:
            with patch.object(artifact, 'guarded', side_effect=AssertionError('unexpected access')):
                with self.assertRaisesRegex(ValueError, 'AdmissionArtifactSize'):
                    artifact.checked(dict(self.reference, bytes=value), self.path)

    def test_changed_bytes_and_forged_digest_reject(self):
        with self.assertRaisesRegex(ValueError, 'AdmissionArtifactIdentity'):
            artifact.checked(dict(self.reference, sha256='0' * 64), self.path)
        self.path.write_bytes(b'{"full":"changed!"}\n')
        with self.assertRaisesRegex(ValueError, 'AdmissionArtifactIdentity'):
            artifact.checked(self.reference, self.path)

    def test_real_file_above_old_bound_is_fully_streamed(self):
        with self.path.open('r+b') as out:
            out.truncate(192 * 1024**2 + 1)
        value = artifact.register(self.path)
        self.assertEqual(value['bytes'], 192 * 1024**2 + 1)
        self.assertEqual(artifact.checked(value, self.path), self.path)
        # A checker that counts all bytes but hashes only the old192MiB prefix
        # must not accept a same-size alteration in the newly admitted range.
        with self.path.open('r+b') as out:
            out.seek(192 * 1024**2)
            out.write(b'\x01')
        with self.assertRaisesRegex(ValueError, 'AdmissionArtifactIdentity'):
            artifact.checked(value, self.path)

    def test_real_oversize_file_rejects_without_streaming(self):
        with self.path.open('r+b') as out:
            out.truncate(artifact.CAP + 1)
        with patch.object(artifact, 'streamed', side_effect=AssertionError('oversize file read')):
            with self.assertRaisesRegex(ValueError, 'AdmissionArtifactSize'):
                artifact.register(self.path)


if __name__ == '__main__':
    unittest.main()
