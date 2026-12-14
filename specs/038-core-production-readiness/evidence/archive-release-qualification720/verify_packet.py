"""Verify the exact source binding and raw qualification products."""

from hashlib import sha1, sha256
import io
import json
from math import ceil
from pathlib import Path
import re
import tarfile

FORMAT = 'core038.archive-release-qualification720.v1'
DENIED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json', 'protected-source'}

def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage720.tar.xz.part{slot:02d}"
        piece = (folder / item["name"]).read_bytes()
        assert 0 < len(piece) <= 90000 and binding(piece) == item["binding"]
        pieces.append(piece)
    archive = b"".join(pieces)
    assert binding(archive) == index["archive"] and len(archive) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:xz") as tar:
        for member in tar:
            path = Path(member.name)
            assert not path.is_absolute() and ".." not in path.parts and not DENIED.intersection(path.parts)
            assert member.isfile() and member.name not in files and member.size <= 16 * 1024**2
            files[member.name] = data = tar.extractfile(member).read()
            assert binding(data) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files

def verify(folder):
    files = load_bytes(folder)

    def json_file(name):
        return json.loads(files[name])

    subject = json_file('canonical/subject.json')
    source = {'commit': '42003d56d72d38ef83177634b52a956372626cd4',
              'tree': '919aa091db78e3a2331f121c0ccd27f77c0e8010'}
    previous = {'commit': 'ffd7a12c0109676da6ffe57bc94e182c9dc98901',
                'tree': '6913f619654afcaf8783ce6852f19f547fb37020'}
    assert source == {key: subject[key] for key in source}
    revision = files['candidate-commit.raw']
    assert sha1(f'commit {len(revision)}\0'.encode() + revision).hexdigest() == source['commit']
    assert revision.splitlines()[0] == f"tree {source['tree']}".encode()
    delta = json_file('release-delta.json')
    assert (delta['previous'], delta['trial'], delta['tracked_paths_compared']) == (previous['tree'], source['tree'], 1683)
    assert set(delta['sources']) == {f'crates/behavior-core/src/{name}' for name in ('admit/hash.rs', 'commands.rs', 'record.rs')}
    assert delta['patch'] == binding(files['archive-release-candidate.patch'])
    assert files['archive-release-candidate.patch'] == (folder / 'archive-release-candidate.patch').read_bytes()

    comparison = json_file('release-comparison/result.json')
    old = comparison['results']['qualified']
    new = comparison['results']['archive_trial']
    assert old['source'] == previous and new['source'] == source and old['library'] != new['library']
    assert comparison['cases'] == 5132 and comparison['outcomes'] == {'accepted': 463, 'refused': 4669}
    assert comparison['mismatches'] == [] and comparison['observer'] == binding(files['release-comparison/observe.rs'])
    assert old['run']['exit'] == new['run']['exit'] == 0 and old['run']['log'] == new['run']['log']

    quality = json_file('canonical/canonical-result.json')
    receipt = json_file('canonical/receipts/canonical.json')
    quality_profile = json_file('canonical/profile.json')
    assert quality['subject'] == subject and quality['receipt'] == receipt
    assert receipt['status'] == 'finished' and (receipt['exit'], receipt['stop']) == (0, None)
    assert 0 < receipt['wall_seconds'] <= quality_profile['canonical_wall_seconds']
    assert receipt['max_sampled_bytes'] <= quality_profile['owned_limit_bytes']
    gates = re.findall(rb'^gate "([^"\n]+)" ', files['canonical/source/scripts/gates.sh'], re.M)
    assert len(gates) == 13 and set(quality['steps']) == {gate.decode() for gate in gates}
    assert re.findall(rb'^gates: ([^\n]+)', files['canonical/receipts/canonical.log'], re.M) == gates + [b'OK']
    for name in ('cargo test', 'external consumer'):
        assert quality['steps'][name]['passed'] > 0

    resident = json_file('resident/audit.json')
    run = json_file('resident/results.json')
    prior_resident = json_file('prior/stage700/resident-audit.json')
    recovery = json_file('recovery/result.json')
    journal = recovery['reports']['candidate']
    setup = json_file('recovery/first-setup-failure.json')
    assert setup['source'] == source['tree'] and (setup['exit'], setup['errno']) == (1, 2)
    assert setup['location'] == 'journal-recovery/candidate/scratch'
    before = files['recovery/before-output-directory.py']
    after = files['recovery/qualify.py']
    marker = b"    outputs = ROOT / role\n    scratch ="
    assert before.count(marker) == 1
    assert after == before.replace(marker, b"    outputs = ROOT / role\n    outputs.mkdir(mode=0o700)\n    scratch =")

    assert resident['source'] == journal['source'] == source and prior_resident['source'] == previous
    assert resident['p95_limit_ns'] == json_file('resident/performance-contract.json')['statistics']['p95_limit_ns'] == 65_000_000
    assert run['status'] == 'passed_scoped_exactness' and not run.get('failure')
    assert len(resident['trials']) == len(run['trials']) == 6 and resident['measured_trials'] == 5
    assert resident['whole_release_qualified'] is False
    result = {}
    total_products = total_restarts = 0
    for row in resident['trials']:
        case = row['case']
        trial_id = row['trial']
        old_trial, = [trial for trial in prior_resident['trials'] if trial['trial'] == trial_id]
        assert old_trial['case'] == case
        prefix = f"resident/trials/{row['trial']}/"
        samples = json_file(prefix + 'work/case/result.json')
        event_times = sorted(observation['complete_ns'] for observation in samples['samples'])
        p50 = event_times[ceil(len(event_times) / 2) - 1]
        p95 = event_times[ceil(len(event_times) * 95 / 100) - 1]
        assert (p50, p95) == (row['p50_ns'], row['p95_ns']) == (samples['p50_ns'], samples['p95_ns'])
        completion = json_file(prefix + 'completed.json')
        assert completion['tree'] == source['tree'] and completion['result'] == run['trials'][row['trial']]
        original = json_file(f'resident/qualify191/expected/{case}.json')
        products = json_file(prefix + 'products.json')
        assert products == original
        restart = json_file(prefix + 'work/case/restart-result.json')
        contract = json_file(prefix + 'work/case/restart-contract.json')
        assert restart['exact_original_response'] and restart['no_append']
        assert restart['history'] == contract['head'] == samples['final_history']
        assert restart['response_sha256'] == contract['response_sha256'] == products['responses/restarted.json']['sha256']
        assert row['products'] == old_trial['products'] == completion['result']['products'] == len(products)
        assert row['recoveries_without_append'] == old_trial['recoveries_without_append']
        total_products += row['products']
        total_restarts += row['recoveries_without_append']
        for phase in ('run', 'restart'):
            check = json_file(prefix + phase + '-receipt.json')
            assert (check['exit'], check['stop']) == (0, None)
            assert completion['endpoint']['path'] in check['argv']
            if phase == 'run':
                stream = files[prefix + 'run.stdout']
                assert check['stdout'] == binding(stream)
                assert f"forwarded_transition_count={sum(row['config'][1:])}\n".encode() in stream
        if row['smoke']:
            assert case == 'smoke' and row['p95_target_met'] is None
        else:
            assert len(event_times) == 128 and samples['warmup'] == 8
            meets_target = p95 <= resident['p95_limit_ns']
            assert meets_target == row['p95_target_met']
            result[trial_id] = {'case': case, 'previous_p95_ns': old_trial['p95_ns'], 'archive_p95_ns': p95, 'passes': meets_target}
    assert total_products == 3721 and total_restarts == 6
    assert len(result) == 5 and resident['calculated_passes'] == sum(row['passes'] for row in result.values())
    assert {name: row['passed'] for name, row in journal['tests'].items()} == {'process': 9, 'journal': 28}
    assert journal['exit_codes'] == {'86': 72, '87': 4}
    assert json_file('recovery/candidate/result.json') == journal
    trace = files['recovery/candidate/worker-exits.txt']
    assert journal['trace'] == binding(trace)
    assert {str(code): len(re.findall(rb'\bexit_group\(' + str(code).encode() + rb'\)', trace))
            for code in (86, 87)} == journal['exit_codes']
    for label, recorded in journal['tests'].items():
        prefix = f'recovery/candidate/{label}'
        observed = json_file(prefix + '.json')
        assert (observed['exit'], observed['cause']) == (0, None)
        assert observed == recorded['receipt']
        log = files[prefix + '.log']
        assert observed['stdout'] == binding(log) and observed['stderr'] == binding(files[prefix + '.stderr'])
        tests, failed = re.search(rb'test result: ok\. (\d+) passed; (\d+) failed;', log).groups()
        assert int(tests) == recorded['passed'] and int(failed) == 0

    package = 'package/receipts/'
    package_receipt = json_file(package + 'package.json')
    build = json_file(package + 'package-result.json')
    audit = json_file(package + 'independent-package-audit.json')
    boundary = json_file(package + 'shallow-boundary.json')
    package_profile = json_file('package/profile.json')
    assert boundary['subject'] == audit['source'] == subject == json_file('package/subject.json')
    assert audit['resident_p95_passes'] == resident['calculated_passes']
    assert (build['source'], build['tree'], build['quality_commit']) == (source['commit'], source['tree'], source['commit'])
    assert build['network'] == 'isolated' and build['release_check'] == 'pass' and build['independent_release_build'] == 'byte-identical'
    assert audit['package_receipt'] == package_receipt and package_receipt['status'] == 'finished'
    assert (package_receipt['exit'], package_receipt['stop']) == (0, None)
    assert package_receipt['wall_seconds'] <= package_profile['package_wall_seconds']
    assert package_receipt['max_sampled_bytes'] <= package_profile['owned_limit_bytes']
    assets = audit['arms']['a']
    assert assets == audit['arms']['b'] == build['assets'] and len(assets) == 4
    for name in ('release-manifest.json', 'SHA256SUMS'):
        data = (folder / name).read_bytes()
        assert data == files['package/out/a/' + name] == files['package/out/b/' + name]
        assert assets[name] == binding(data)
    manifest = json_file('package/out/a/release-manifest.json')
    checksums = files['package/out/a/SHA256SUMS'].decode().splitlines()
    assert manifest['commit'] == source['commit'] and manifest['release'] == audit['version'] == build['version']
    assert set(checksums) == {f"{entry['sha256']}  {name}" for name, entry in assets.items() if name != 'SHA256SUMS'}
    assert {row['file']: row['sha256'] for row in manifest['artifacts']} == {
        name: row['sha256'] for name, row in assets.items() if name.startswith('behavior')
    }
    elf = audit['elf']
    assert elf['machine'] == 62 and elf['program_headers'] > 0 and elf['interpreter'] is None and not elf['needed_libraries']
    packaged = audit['archive_member_manifest']
    assert audit['archive_member_count'] == len(packaged) == 1192
    for name, item in packaged.items():
        path = Path(name)
        assert not path.is_absolute() and '..' not in path.parts and not DENIED.intersection(path.parts)
        assert name == 'README.md' or name.startswith(('schema/', 'tests/fixtures/'))
        assert item['bytes'] >= 0 and re.fullmatch(r'[0-9a-f]{64}', item['sha256'])
    release_log = files[package + 'release-check.log'].decode()
    assert 'slow_release_build: OK' in release_log and 'release-check: OK' in release_log
    products, = [json.loads(line)['cases'] for line in release_log.splitlines() if line.startswith('{"cases":')]
    assert products == audit['conformance'] and len(products) == len({row['id'] for row in products}) == 10
    return {'source': source, 'workspace': quality['steps']['cargo test'], 'consumer': quality['steps']['external consumer'],
            'resident_p95': result, 'products': total_products, 'fresh_restarts': total_restarts,
            'journal_exits': journal['exit_codes'], 'package_files': len(packaged), 'packaged_cases': len(products)}


if __name__ == '__main__':
    print(json.dumps(verify(Path(__file__).resolve().parent), indent=2))
