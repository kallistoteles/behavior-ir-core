"""Run and review the frozen resident and recovery workload for the selected Core candidate."""

import argparse
import json
from pathlib import Path
import runpy
import subprocess
import sys

SPEC = Path(__file__).resolve().parents[1]
INPUTS = SPEC / 'inputs'


def run_stage(output, name, args):
    print(f'Running {name}. See {output / (name + ".log")}', file=sys.stderr, flush=True)
    with (output / (name + '.log')).open('xb') as log:
        process = subprocess.run([sys.executable, '-B', *args], stdin=subprocess.DEVNULL,
                                 stdout=log, stderr=subprocess.STDOUT)
    (output / (name + '.exit')).write_text(f'{process.returncode}\n')
    return process.returncode


def run(output, expected):
    helpers = runpy.run_path(str(INPUTS / 'verify-performance-campaign.py'))
    checked_file, kit_members = (helpers[name] for name in ('checked_file', 'kit_members'))
    selection = json.loads((INPUTS / 'performance.json').read_bytes())['selected_release_campaign']
    manifest = json.loads(checked_file(SPEC, selection['kit_manifest']))
    kit_bytes = checked_file(SPEC, selection['kit'])
    if selection['subject'] != manifest['source'] or selection['endpoint'] != manifest['endpoint']:
        raise ValueError('kit does not match the selected release candidate')
    kit_files = kit_members(kit_bytes, manifest['files'])

    reviewers = selection['reviewers']
    for name in reviewers:
        checked_file(SPEC, {'path': name, **reviewers[name]})
    [reviewer] = [SPEC / name for name in reviewers if Path(name).name == 'verify_deployment_run.py']

    output = output.resolve()
    expected = expected.resolve(strict=True)
    if expected.is_relative_to(output):
        raise ValueError('keep the independently recorded deployment profile outside the output directory')
    if output.exists():
        raise FileExistsError(f'preserve the existing output at {output} and choose a new directory')
    with expected.open('rb') as stream:
        raw = stream.read(16385)
    if len(raw) > 16384:
        raise ValueError('deployment profile exceeds 16384 bytes')
    profile = json.loads(raw)
    placement = [
        '--host-label', profile['host_label'],
        '--worker-cpu', str(profile['worker_cpu']),
        '--controller-cpus', *map(str, profile['controller_cpus']),
    ]
    current = subprocess.check_output(
        [sys.executable, '-B', reviewer, 'capture', output.parent, *placement],
        stdin=subprocess.DEVNULL, timeout=20,
    )
    if json.loads(current) != profile:
        raise ValueError('current host, CPU placement or ext4 mount differs from the expected deployment profile')

    output.mkdir(mode=0o700)
    kit = output / 'qualification-kit'
    for name, raw_file in kit_files.items():
        local = kit / name
        local.parent.mkdir(parents=True, exist_ok=True)
        local.write_bytes(raw_file)
    (kit / 'endpoint').chmod(0o700)

    resident = output / 'resident'
    lifecycle = output / 'lifecycle'
    resident_exit = run_stage(output, 'resident', [kit / 'qualify.py', resident, *placement])
    if resident_exit not in (0, 2):
        raise RuntimeError(f'resident workload stopped with exit {resident_exit}')
    lifecycle_exit = run_stage(output, 'lifecycle', [kit / 'qualify_lifecycle.py', resident, lifecycle])
    if lifecycle_exit != 0:
        raise RuntimeError(f'lifecycle workload stopped with exit {lifecycle_exit}')
    with (output / 'review.json').open('xb') as report, (output / 'review.stderr').open('xb') as diagnostics:
        review = subprocess.run(
            [sys.executable, '-B', reviewer, 'review', kit, resident, lifecycle,
             '--expected-deployment', expected],
            stdin=subprocess.DEVNULL, stdout=report, stderr=diagnostics,
        )
    (output / 'review.exit').write_text(f'{review.returncode}\n')
    if review.returncode != resident_exit:
        raise RuntimeError('review and resident verdicts differ. See review.stderr')
    sys.stdout.buffer.write((output / 'review.json').read_bytes())
    return review.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='new output directory on the selected ext4 volume')
    parser.add_argument('--expected-deployment', type=Path, required=True, help='previously captured host profile')
    args = parser.parse_args()
    try:
        if not __debug__:
            raise ValueError('run Python with assertions enabled')
        return run(args.output, args.expected_deployment)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError) as error:
        parser.exit(1, f'deployment campaign stopped. {error}\n')


if __name__ == '__main__':
    raise SystemExit(main())
