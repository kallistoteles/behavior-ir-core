"""Bounded subprocess captures keep failures and never infer their success."""
import json
import resource
import subprocess

from runner import guarded, read
from admission_native081 import checked_file


def capture(work, label, argv, env, *, expected, timeout, spawn=subprocess.run,
            max_bytes=32 * 1024**2, file_limit_bytes=32 * 1024**2):
    if not label.replace('-', '').replace('_', '').isalnum() or type(max_bytes) is not int or not 0 <= max_bytes <= 32 * 1024**2:
        raise ValueError('NativeCaptureArguments')
    if type(file_limit_bytes) is not int or not max_bytes <= file_limit_bytes <= 64 * 1024**2:
        raise ValueError('NativeCaptureFileLimit')
    code = None
    expired = False
    error = None
    stdout = guarded(work / (label + '.stdout.txt'))
    stderr = guarded(work / (label + '.stderr.txt'))
    def restrict():
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        resource.setrlimit(resource.RLIMIT_FSIZE, (file_limit_bytes, file_limit_bytes))
    try:
        with stdout.open('xb') as out, stderr.open('xb') as err:
            child = spawn(argv, cwd=work, env=env, stdout=out, stderr=err,
                          timeout=timeout, check=False, preexec_fn=restrict)
            code = child.returncode
    except subprocess.TimeoutExpired:
        expired = True
    except (OSError, subprocess.SubprocessError) as failure:
        error = type(failure).__name__ + ': ' + str(failure)
    refs = {}
    for channel, path in [('stdout', stdout), ('stderr', stderr)]:
        try:
            refs[channel] = checked_file(path, max_bytes)
        except (OSError, ValueError) as failure:
            error = (error + '; ' if error else '') + type(failure).__name__ + ': ' + str(failure)
    record = dict(argv=argv, exit_code=code, timeout=expired, streams=refs, error=error,
                  file_limit_bytes=file_limit_bytes, log_read_limit_bytes=max_bytes)
    guarded(work / (label + '.command.json')).write_text(json.dumps(record) + '\n')
    if expired or type(code) is not int or code not in expected or error is not None:
        raise ValueError('NativeCaptureFailed:' + label)
    return code, read(stdout), read(stderr)
