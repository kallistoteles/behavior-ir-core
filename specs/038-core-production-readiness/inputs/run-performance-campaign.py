"""Run or independently review the frozen Core deployment campaign."""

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


def selected_kit():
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
    return kit_files, reviewer


def external_profile(output, expected):
    expected = expected.resolve(strict=True)
    if expected.is_relative_to(output):
        raise ValueError('keep the independently recorded deployment profile outside the output directory')
    return expected


def review_command(reviewer, output, expected):
    return [sys.executable, '-B', reviewer, 'review',
            output / 'qualification-kit', output / 'resident', output / 'lifecycle',
            '--expected-deployment', expected]


def run(output, expected):
    kit_files, reviewer = selected_kit()
    output = output.resolve()
    expected = external_profile(output, expected)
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
        review = subprocess.run(review_command(reviewer, output, expected),
                                stdin=subprocess.DEVNULL, stdout=report, stderr=diagnostics)
    (output / 'review.exit').write_text(f'{review.returncode}\n')
    if review.returncode != resident_exit:
        raise RuntimeError('review and resident verdicts differ. See review.stderr')
    sys.stdout.buffer.write((output / 'review.json').read_bytes())
    return review.returncode


def review_completed(output, expected):
    kit_files, reviewer = selected_kit()
    output = output.resolve(strict=True)
    expected = external_profile(output, expected)
    kit = output / 'qualification-kit'
    paths = list(kit.rglob('*'))
    present = {path.relative_to(kit).as_posix() for path in paths if path.is_file()}
    unexpected = any(path.is_symlink() or not (path.is_file() or path.is_dir()) for path in paths)
    if kit.is_symlink() or unexpected or present != kit_files.keys():
        raise ValueError('saved qualification kit inventory differs from the selected kit')
    for name, frozen in kit_files.items():
        path = kit / name
        if path.stat().st_size != len(frozen) or path.read_bytes() != frozen:
            raise ValueError(f'saved qualification kit differs at {name}')

    status = {name: (output / (name + '.exit')).read_text().strip()
              for name in ('resident', 'lifecycle', 'review')}
    if status['resident'] not in ('0', '2') or status['lifecycle'] != '0' or status['review'] != status['resident']:
        raise ValueError('saved campaign did not complete all required stages')
    verified = subprocess.run(review_command(reviewer, output, expected),
                              stdin=subprocess.DEVNULL, capture_output=True)
    if verified.returncode not in (0, 2):
        raise ValueError(verified.stderr.decode(errors='replace').strip() or 'deployment review failed')
    if verified.returncode != int(status['review']):
        raise ValueError('recomputed latency verdict differs from the saved exit receipt')
    if json.loads(verified.stdout) != json.loads((output / 'review.json').read_bytes()):
        raise ValueError('recomputed deployment review differs from the saved review')
    sys.stdout.buffer.write(verified.stdout)
    return verified.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='new output directory or previously completed campaign directory')
    parser.add_argument('--expected-deployment', type=Path, required=True, help='previously captured host profile')
    parser.add_argument('--review-only', action='store_true',
                        help='recompute the campaign review from saved output without running the endpoint')
    args = parser.parse_args()
    try:
        if not __debug__:
            raise ValueError('run Python with assertions enabled')
        operation = review_completed if args.review_only else run
        return operation(args.output, args.expected_deployment)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError) as error:
        parser.exit(1, f'deployment campaign stopped. {error}\n')


if __name__ == '__main__':
    raise SystemExit(main())
