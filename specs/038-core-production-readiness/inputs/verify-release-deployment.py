"""Review saved performance and interruption evidence for one Core deployment."""

import argparse
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile


def directory(path):
    if not path.is_dir() or path.is_symlink():
        raise ValueError(f'not a saved directory: {path}')
    return path


def review_native_capture(case, kind, observed, result, log_size, checks):
    paths = {
        'capture': case / 'capture.json',
        'returned_head': case / 'recovered-head.json',
        'result': case / 'result.json',
    }
    if not any(paths[name].exists() or paths[name].is_symlink()
               for name in ('capture', 'returned_head')):
        return None

    require = checks['require']
    pins = {name: checks['file_binding'](path) for name, path in paths.items()}
    captured = checks['closed'](checks['load'](paths['capture']),
                                'fixture acknowledged before_recovery')
    fixture_kinds = {
        'creation': 'creation', 'action': 'action',
        'legacy-migration': 'migration', 'v2-migration': 'migration',
    }
    fixture = captured['fixture']
    require(isinstance(fixture, str) and fixture_kinds.get(fixture) == kind,
            f'{case.name} native fixture differs from the reference operation')
    require(type(captured['acknowledged']) is bool and
            captured['acknowledged'] == observed['acknowledged'],
            f'{case.name} native acknowledgement differs from the observed acknowledgement')
    require(captured['before_recovery'] == result['outcome'],
            f'{case.name} native recovery branch differs from the saved snapshots')
    if kind == 'migration':
        initial_entry = checks['load'](case / 'after-recovery/journal-00000000000000000000.json')
        genesis_format = {'legacy-migration': 'behavior.store_genesis.v1',
                          'v2-migration': 'behavior.store_genesis.v2'}[fixture]
        require(initial_entry['genesis']['format'] == genesis_format,
                f'{case.name} native migration fixture differs from the recovered Journal profile')

    native_head = checks['load'](paths['returned_head'])
    if native_head is not None:
        checks['history'](native_head)
    require(native_head == observed['head'],
            f'{case.name} native returned head differs from the observed head')
    native_result = checks['load'](paths['result'])
    require(json.dumps(native_result, sort_keys=True) == json.dumps(result, sort_keys=True),
            f'{case.name} native result differs from the reviewed snapshots or reply')

    markers = {'absent': b'ABSENT\n', 'accepted': b'RECOVERED_NO_APPEND\n',
               'support-only': b'RETRIED_ONCE\n'}
    marker = markers[result['outcome']]
    require(log_size == len(marker) and (case / 'recovery.log').read_bytes() == marker,
            f'{case.name} native recovery marker differs from the reviewed outcome')
    return {'fixture': fixture, **pins}


def review_device(root, deployment, preview, checks):
    manifest_path = root / 'device.json'
    manifest = checks['closed'](checks['load'](manifest_path), 'format source deployment scope storage cases')
    require = checks['require']
    require(manifest['format'] == 'core038.device-review.v1', 'unexpected device report format')
    require(checks['source'](manifest['source']) == preview, 'device evidence belongs to another preview')
    require(manifest['deployment'] == deployment, 'device deployment differs from the expected host or mount')
    require(manifest['scope'] in ('physical-interruption', 'rehearsal'), 'unknown device evidence scope')
    storage = checks['closed'](manifest['storage'], 'configuration cache interruption_method')
    require(all(isinstance(value, str) and value.strip() for value in storage.values()),
            'record the storage configuration, cache and interruption method')
    names = manifest['cases']
    require(isinstance(names, list) and names and
            all(checks['matches'](checks['ID'], name) for name in names) and len(names) == len(set(names)),
            'expected a list of distinct device case names')
    receipts = {}
    for name in names:
        case = directory(root / name)
        expected_file, observed_file = case / 'expected.json', case / 'observed.json'
        log_file = case / 'recovery.log'
        expected = checks['load'](expected_file)
        observed = checks['load'](observed_file)
        require(expected['source'] == observed['source'] == preview, f'{name} uses another preview')
        reply_path = case / 'recovered-response.json'
        reply = reply_path if reply_path.exists() or reply_path.is_symlink() else None
        checked = checks['review_snapshots'](
            expected, observed, directory(case / 'before-recovery'),
            directory(case / 'after-recovery'), reply,
        )
        log_binding = checks['file_binding'](log_file)
        require(log_binding['bytes'] > 0, f'{name} is missing the native recovery log')
        receipts[name] = {
            'kind': expected['kind'], 'acknowledged': observed['acknowledged'],
            'expected': checks['file_binding'](expected_file),
            'observed': checks['file_binding'](observed_file),
            'recovery_log': log_binding, **checked,
        }
        native_capture = review_native_capture(
            case, expected['kind'], observed, checked, log_binding['bytes'], checks,
        )
        if native_capture is not None:
            receipts[name]['native_capture'] = native_capture
    kinds = sorted({receipt['kind'] for receipt in receipts.values()})
    return {
        'scope': manifest['scope'], 'reported_storage': storage, 'report': checks['file_binding'](manifest_path),
        'kinds': kinds, 'case_kinds_complete': {'creation', 'action', 'migration'}.issubset(kinds),
        'cases': receipts,
    }


def review(scope, campaign, expected, device=None):
    checks = runpy.run_path(str(scope / 'inputs/verify-device-recovery.py'))
    require = checks['require']
    campaign = directory(campaign).resolve(strict=True)
    expected = expected.resolve(strict=True)
    expected_profile = checks['load'](expected)
    evidence = scope / 'evidence'
    packet_name = 'release-integration-deployment-preview'
    manifest = checks['load'](evidence / packet_name / 'manifest.json')
    preview = checks['source'](manifest['preview'])
    device_result = None
    if device is not None:
        device = directory(device).resolve(strict=True)
        require(not device.is_relative_to(campaign) and not campaign.is_relative_to(device),
                'keep the timing and device captures in separate directories')
        require(not expected.is_relative_to(device), 'keep the independently recorded deployment profile separate')
        device_result = review_device(device, expected_profile, preview, checks)

    closeout = runpy.run_path(str(evidence / 'release-predecessor-closeout/verify-selected-candidate.py'))
    with tempfile.TemporaryDirectory(prefix='core-release-deployment-') as name:
        kit, _ = closeout['open_packet'](
            evidence, Path(name), packet_name, 'deployment-preview.tar.xz', 'manifest.json', ('preview',), preview,
        )
        runner = kit / 'staging/specs/038-core-production-readiness/inputs/run-performance-campaign.py'
        result = subprocess.run(
            [sys.executable, '-B', runner, campaign, '--expected-deployment', expected, '--review-only'],
            stdin=subprocess.DEVNULL, capture_output=True, timeout=180,
        )
    require(result.returncode in (0, 2), result.stderr.decode(errors='replace').strip() or 'host review failed')
    host = json.loads(result.stdout)
    require(host['source'] == preview and host['endpoint'] == manifest['verification']['endpoint'],
            'timing evidence belongs to another preview')
    require(host['expected_deployment']['profile'] == checks['file_binding'](expected),
            'reviewed host profile changed')
    latency = host['latency']
    require(latency['limit_ns'] == manifest['verification']['p95_limit_ns'] == 65_000_000 and
            latency['measured'] == len(host['p95_ns']) == 5 and latency['passed'] == (result.returncode == 0),
            'timing verdict differs from the frozen threshold or schedule')
    require(latency['passing'] == sum(value <= latency['limit_ns'] for value in host['p95_ns']),
            'timing verdict differs from the recorded p95 values')
    ready_for_review = (
        latency['passed'] and device_result is not None and
        device_result['scope'] == 'physical-interruption' and device_result['case_kinds_complete']
    )
    return {
        'source': preview, 'endpoint': host['endpoint'], 'host': host, 'device': device_result,
        'ready_for_independent_deployment_review': ready_for_review,
        'independent_deployment_acceptance': 'pending',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('campaign', type=Path, help='completed frozen timing and lifecycle run')
    parser.add_argument('expected_deployment', type=Path, help='independently captured deployment profile')
    parser.add_argument('--device', type=Path, help='saved interruption snapshots and native recovery logs')
    args = parser.parse_args()
    try:
        scope = Path(__file__).resolve().parents[1]
        result = review(scope, args.campaign, args.expected_deployment, args.device)
    except (OSError, ValueError, KeyError, TypeError, IndexError, subprocess.SubprocessError) as error:
        parser.exit(1, f'deployment evidence rejected: {error}\n')
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result['ready_for_independent_deployment_review'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
