"""Actual capture retention and rejection at the subprocess boundary."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest

from native_command082 import capture

P = Path('/var/tmp/behavior-ir-core036-v2/w039')


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=P / 'tmp', prefix='command082-')
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)

    def fake(self, code=0, timeout=False):
        def run(argv, **kwargs):
            kwargs['stdout'].write(b'whole output')
            kwargs['stderr'].write(b'diagnostic')
            if timeout:
                raise subprocess.TimeoutExpired(argv, kwargs['timeout'])
            return SimpleNamespace(returncode=code)
        return run

    def test_complete_stdout_stderr_and_command_are_retained(self):
        result = capture(self.work, 'positive', ['recorded-tool'], {}, expected={0},
                         timeout=5, spawn=self.fake())
        self.assertEqual(result, (0, b'whole output', b'diagnostic'))
        record = json.loads((self.work / 'positive.command.json').read_text())
        self.assertFalse(record['timeout'])
        self.assertEqual(record['exit_code'], 0)

    def test_registered_python_suite_label_and_path_escape_refusal(self):
        result = capture(self.work, 'test_admission_batch082', ['recorded-tool'], {},
                         expected={0}, timeout=5, spawn=self.fake())
        self.assertEqual(result[0], 0)
        for label in ['', '../escape', 'nested/path']:
            with self.assertRaises(ValueError):
                capture(self.work, label, ['recorded-tool'], {}, expected={0}, timeout=5,
                        spawn=self.fake())

    def test_failed_or_non_integer_exit_never_becomes_success(self):
        for label, code in [('failed', 1), ('boolean', True)]:
            with self.assertRaises(ValueError):
                capture(self.work, label, ['recorded-tool'], {}, expected={0},
                        timeout=5, spawn=self.fake(code=code))
            self.assertEqual((self.work / (label + '.stdout.txt')).read_bytes(), b'whole output')
            self.assertTrue((self.work / (label + '.command.json')).exists())

    def test_timeout_preserves_partial_streams_and_is_not_success(self):
        with self.assertRaises(ValueError):
            capture(self.work, 'timeout', ['recorded-tool'], {}, expected={0},
                    timeout=5, spawn=self.fake(timeout=True))
        record = json.loads((self.work / 'timeout.command.json').read_text())
        self.assertTrue(record['timeout'])
        self.assertIsNone(record['exit_code'])
        self.assertEqual((self.work / 'timeout.stdout.txt').read_bytes(), b'whole output')

    def test_output_beyond_declared_bound_rejects_with_complete_record(self):
        with self.assertRaises(ValueError):
            capture(self.work, 'oversize', ['recorded-tool'], {}, expected={0},
                    timeout=5, spawn=self.fake(), max_bytes=4)
        self.assertTrue((self.work / 'oversize.command.json').exists())

    def test_actual_missing_tool_and_subprocess_setup_errors_are_retained(self):
        missing = str(self.work / 'missing-tool')
        with self.assertRaises(ValueError):
            capture(self.work, 'missing-tool', [missing], {}, expected={0}, timeout=5)
        record = json.loads((self.work / 'missing-tool.command.json').read_text())
        self.assertIn('FileNotFoundError', record['error'])
        self.assertIsNone(record['exit_code'])
        def broken(argv, **kwargs):
            raise subprocess.SubprocessError('injected setup error')
        with self.assertRaises(ValueError):
            capture(self.work, 'setup', ['recorded-tool'], {}, expected={0}, timeout=5, spawn=broken)
        record = json.loads((self.work / 'setup.command.json').read_text())
        self.assertIn('SubprocessError', record['error'])

    def test_artifact_file_limit_is_separate_from_log_read_bound(self):
        artifact = self.work / 'compiled-artifact'
        program = "from pathlib import Path; Path(" + repr(str(artifact)) + ").write_bytes(b'x'*33); print('ok')"
        result = capture(self.work, 'artifact', [sys.executable, '-c', program], {},
                         expected={0}, timeout=5, max_bytes=16, file_limit_bytes=64)
        self.assertEqual(result[1], b'ok\n')
        self.assertEqual(artifact.stat().st_size, 33)
        with self.assertRaises(ValueError):
            capture(self.work, 'logs-still-bounded', ['recorded-tool'], {}, expected={0}, timeout=5,
                    spawn=self.fake(), max_bytes=4, file_limit_bytes=64)


if __name__ == '__main__':
    unittest.main()
