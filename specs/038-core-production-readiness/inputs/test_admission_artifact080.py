"""Large-artifact registration refuses scope/bound changes before file access."""
import copy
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
import admission_artifact080 as artifact


class RegisteredArtifact(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='admission080-artifact-', dir=guarded(P / 'tmp'))
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'behavior_core.llbc'
        self.path.write_bytes(b'{"complete":"original"}\n')
        self.reference = artifact.register(self.path)

    def test_exact_owned_artifact_rechecks_complete_bytes(self):
        self.assertEqual(artifact.checked(self.reference, self.path), self.path)
        self.assertEqual(self.reference['bytes'], self.path.stat().st_size)

    def test_wrong_and_protected_paths_refuse_before_guard_or_metadata(self):
        for path in [str(self.path.with_name('other.llbc')), '/pretend/parameters.bin', '/pretend/compression_prover_key.bin']:
            value = dict(self.reference, path=path)
            with patch.object(artifact, 'guarded', side_effect=AssertionError('unexpected file access')):
                with self.assertRaisesRegex(ValueError, 'AdmissionArtifactScope'):
                    artifact.checked(value, self.path)

    def test_forged_and_boolean_limits_refuse_before_file_access(self):
        for change, expected in [({'max_bytes': True}, 'AdmissionArtifactRegistration'),
                ({'max_bytes': artifact.CAP + 1}, 'AdmissionArtifactRegistration'),
                ({'bytes': True}, 'AdmissionArtifactSize'),
                ({'bytes': artifact.CAP + 1}, 'AdmissionArtifactSize')]:
            value = dict(self.reference, **change)
            with patch.object(artifact, 'guarded', side_effect=AssertionError('unexpected file access')):
                with self.assertRaisesRegex(ValueError, expected):
                    artifact.checked(value, self.path)

    def test_changed_digest_or_actual_file_is_rejected(self):
        value = dict(self.reference, sha256='0' * 64)
        with self.assertRaisesRegex(ValueError, 'AdmissionArtifactIdentity'):
            artifact.checked(value, self.path)
        self.path.write_bytes(b'{"complete":"changed!"}\n')
        with self.assertRaisesRegex(ValueError, 'AdmissionArtifactIdentity'):
            artifact.checked(self.reference, self.path)


if __name__ == '__main__':
    unittest.main()
