"""Reproduce the deployment-profile review and its rejection checks on the archived guest."""

import argparse
import json
from pathlib import Path
import tempfile

from verify_deployment_run import compare_profile, verify

HERE = Path(__file__).resolve().parent


def reject(function, message):
    try:
        function()
    except ValueError as error:
        assert str(error) == message, str(error)
    else:
        raise AssertionError(f'expected rejection: {message}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kit', type=Path)
    parser.add_argument('resident', type=Path)
    parser.add_argument('lifecycle', type=Path)
    args = parser.parse_args()
    guest = HERE / 'guest-deployment-profile.json'
    profile = json.loads(guest.read_bytes())
    original = verify(args.kit, args.resident, args.lifecycle, guest)
    assert original['products'] == 3721
    assert original['all_eight_compared_operations'] == 682
    assert (original['resident_restarts'], original['prefix_restarts']) == (6, 16)
    assert original['p95_ns'] == [23972891, 70134706, 23172956, 62928473, 58629794]
    assert original['latency'] == {'limit_ns': 65000000, 'passing': 4, 'measured': 5, 'passed': False}

    mismatches = {
        'host_label': 'other-host',
        'mount': [*profile['mount'][:2], '/dev/other-volume', profile['mount'][3]],
        'kernel': '6.18.67',
        'cpu_model': 'other CPU',
        'worker_cpu': 3,
        'controller_cpus': [5, 6],
    }
    for key, changed in mismatches.items():
        reject(lambda: compare_profile(profile | {key: changed}, original),
               f'recorded {key} differs from the expected deployment profile')
    with tempfile.TemporaryDirectory(prefix='core-deployment-review-') as name:
        path = Path(name) / 'expected.json'
        path.write_text(json.dumps(profile | {'mount': mismatches['mount']}) + '\n')
        reject(lambda: verify(args.kit, args.resident, args.lifecycle, path),
               'recorded mount differs from the expected deployment profile')
    reject(lambda: verify(args.kit, args.resident, args.lifecycle, args.resident / 'profile.json'),
           'store the expected profile outside the trial and kit directories')
    out = {'review': original, 'rejected_profile_mismatches': list(mismatches),
           'rejected_different_volume_end_to_end': True, 'rejected_profile_from_results': True}
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    assert __debug__
    main()
