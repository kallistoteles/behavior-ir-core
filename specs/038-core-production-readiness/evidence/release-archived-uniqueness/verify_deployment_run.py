#!/usr/bin/env python3
"""Compare a verified Core run to a separately recorded deployment profile."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess

from verify_host_run import review

PROFILE = 'core038.expected-deployment.v1'
EXPECTED_FIELDS = ('host_label', 'mount', 'kernel', 'cpu_model', 'worker_cpu', 'controller_cpus')


def check(condition, message):
    if not condition:
        raise ValueError(message)


def validate_profile(profile):
    check(isinstance(profile, dict) and set(profile) == {'format', *EXPECTED_FIELDS} and
          profile['format'] == PROFILE, 'use a complete deployment profile')
    for key in ('host_label', 'kernel', 'cpu_model'):
        check(isinstance(profile[key], str) and profile[key].strip(), f'invalid {key}')
    mount = profile['mount']
    check(isinstance(mount, list) and len(mount) == 4 and
          all(isinstance(part, str) and part for part in mount), 'expected four mount fields')
    check(Path(mount[0]).is_absolute() and mount[1] == 'ext4' and
          'rw' in mount[3].split(','), 'expected a writable ext4 mount')
    worker, controllers = profile['worker_cpu'], profile['controller_cpus']
    check(type(worker) is int and worker >= 0 and isinstance(controllers, list) and controllers and
          all(type(cpu) is int and cpu >= 0 for cpu in controllers) and
          controllers == sorted(set(controllers)) and worker not in controllers,
          'expected disjoint worker and controller CPUs')


def capture(directory, host_label, worker, controllers):
    check(os.uname().sysname == 'Linux' and os.uname().machine == 'x86_64', 'use the intended Linux x86-64 host')
    check(directory.is_dir(), 'use an existing directory on the test volume')
    mount = subprocess.check_output(
        ['findmnt', '-rn', '-o', 'TARGET,FSTYPE,SOURCE,OPTIONS', '--target', directory.resolve()],
        text=True, timeout=5).split()
    model = next((line.split(':', 1)[1].strip()
                  for line in Path('/proc/cpuinfo').read_text().splitlines() if line.startswith('model name')), '')
    profile = {'format': PROFILE, 'host_label': host_label, 'mount': mount,
               'kernel': os.uname().release, 'cpu_model': model, 'worker_cpu': worker,
               'controller_cpus': sorted(controllers)}
    validate_profile(profile)
    check({worker, *controllers} <= os.sched_getaffinity(0), 'CPUs are unavailable to this process')
    return profile


def compare_profile(profile, result):
    for key in EXPECTED_FIELDS:
        check(profile[key] == result[key], f'recorded {key} differs from the expected deployment profile')


def verify(kit, resident, lifecycle, expected):
    expected = expected.resolve(strict=True)
    for directory in (kit, resident, lifecycle):
        check(not expected.is_relative_to(directory.resolve()), 'store the expected profile outside the trial and kit directories')
    with expected.open('rb') as stream:
        raw = stream.read(16385)
    check(len(raw) <= 16384, 'deployment profile exceeds 16384 bytes')
    profile = json.loads(raw)
    validate_profile(profile)
    result = review(kit, resident, lifecycle, profile['host_label'])
    compare_profile(profile, result)
    result['expected_deployment'] = {
        'profile': {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()},
        'matched_fields': list(EXPECTED_FIELDS),
    }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    snapshot = commands.add_parser('capture', help='record the intended test environment')
    snapshot.add_argument('directory', type=Path)
    snapshot.add_argument('--host-label', required=True)
    snapshot.add_argument('--worker-cpu', type=int, required=True)
    snapshot.add_argument('--controller-cpus', nargs='+', type=int, required=True)
    replay = commands.add_parser('review', help='verify the complete campaign and expected environment')
    replay.add_argument('kit', type=Path)
    replay.add_argument('resident', type=Path)
    replay.add_argument('lifecycle', type=Path)
    replay.add_argument('--expected-deployment', type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == 'capture':
            output = capture(args.directory, args.host_label, args.worker_cpu, args.controller_cpus)
            status = 0
        else:
            output = verify(args.kit, args.resident, args.lifecycle, args.expected_deployment)
            status = 0 if output['latency']['passed'] else 2
    except (OSError, ValueError, KeyError, TypeError, IndexError, EOFError, subprocess.SubprocessError) as error:
        parser.exit(1, f'deployment review rejected: {error}\n')
    print(json.dumps(output, indent=2))
    return status


if __name__ == '__main__':
    raise SystemExit(main())
