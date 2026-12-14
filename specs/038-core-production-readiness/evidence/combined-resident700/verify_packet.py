"""Verify the combined source, original product identities and resident p95 result."""

import hashlib
import io
import json
import re
from math import ceil
from pathlib import Path
from statistics import median
import tarfile

FORMAT = "core038.combined-resident700.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage700.tar.xz.part{slot:02d}"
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

TREE = '6913f619654afcaf8783ce6852f19f547fb37020'
COMMIT = 'ffd7a12c0109676da6ffe57bc94e182c9dc98901'
BASELINE = 'f991097c41674442399c5141b2b660d536ddb47b'
THRESHOLD = 65_000_000


def verify(folder):
    files = load_bytes(folder)

    def record(name):
        return json.loads(files[name])

    subject = record('canonical/subject.json')
    canonical = record('canonical/canonical-result.json')
    quality = record('qualification/quality-verification.json')
    qualification = record('qualification/resident-independent-audit.json')
    assert record('qualification/remote-readback.json')['commit'] == '66eff7f0674e222b048346ee177b943adca9fa22'
    assert quality['candidate'] == canonical['subject'] == qualification['subject'] == subject
    assert (subject['tree'], subject['commit']) == (TREE, COMMIT)
    assert quality['baseline']['tree'] == BASELINE
    code = files['canonical/source/' + subject['source']['path']]
    assert subject['source']['binding'] == binding(code)
    assert subject['source']['blob'] == hashlib.sha1(f'blob {len(code)}\0'.encode() + code).hexdigest()
    assert qualification['canonical'] == canonical['receipt'] == record('canonical/receipts/canonical.json')
    assert canonical['receipt'] == quality['pass']['receipt']
    assert canonical['receipt']['status'] == 'finished' and (canonical['receipt']['exit'], canonical['receipt']['stop']) == (0, None)
    log = files['canonical/receipts/canonical.log']
    assert log.rstrip().endswith(b'gates: OK') and quality['pass']['log'] == binding(log)
    assert canonical['steps'] == quality['steps'] and len(canonical['steps']) == 13
    assert canonical['steps']['cargo test'] == {'passed': 1797, 'ignored': 29}
    assert canonical['steps']['external consumer'] == {'passed': 143, 'ignored': 0}

    assert record('prior/remote-readback.json')['commit'] == '1cbacab026b165c9e4da79dc02376c152d37ae5d'
    baseline_index = record('prior/archive-index.json')['files']
    for name in ('audit.json', 'admission.json'):
        assert baseline_index['resident/' + name] == binding(files['prior/' + name])
    prior = record('prior/audit.json')
    audit = record('resident/audit.json')
    scope = record('resident/profile.json')
    admission = record('resident/admission.json')
    old_admission = record('prior/admission.json')
    endpoints = record('resident/endpoints.json')
    library = record('resident/libraries.json')['candidate']
    contract = record('resident/performance-contract.json')
    assert prior['source']['tree'] == BASELINE
    assert audit['source'] == {'tree': TREE, 'commit': COMMIT}
    assert scope['runtime_tree'] == library['tree'] == TREE and scope['candidate'] == library['commit'] == COMMIT
    assert endpoints['arms']['candidate']['tree'] == TREE
    assert library['result']['exit'] == 0 and library['result']['log'] == binding(files['canonical/receipts/locked-release-build.log'])
    assert library['lock'] == binding(files['canonical/source/Cargo.lock'])
    assert audit['contract_binding'] == prior['contract_binding'] == qualification['contract'] == binding(files['resident/performance-contract.json'])
    assert contract['statistics']['acceptance_metric'] == 'p95'
    assert contract['statistics']['p95_limit_ns'] == scope['targets_ns']['p95'] == audit['p95_limit_ns'] == qualification['p95_limit_ns'] == THRESHOLD
    assert admission['profile'] == binding(files['resident/profile.json'])
    assert audit['admission_binding'] == binding(files['resident/admission.json'])
    assert admission['endpoints'] == endpoints['arms']
    assert qualification['host'] == qualification['comparison_host']
    for key, value in qualification['host'].items():
        assert admission[key] == old_admission[key] == value
    allocator = endpoints['allocator']
    assert allocator == {'bytes': 889144, 'sha256': '40ea6a67a5651c31beaea192d764ef8887a0a35ffdc2839e3463184017e5acdb'}
    endpoint = endpoints['arms']['candidate']
    path = endpoint['dependencies']['libjemalloc.so.2']
    assert endpoint['symbols'] == dict.fromkeys(('malloc', 'calloc', 'realloc', 'free'), path)
    assert not audit['whole_release_qualified']

    frozen = record('resident/qualify191/freeze.json')
    campaign = record('resident/results.json')
    assert campaign['status'] == 'passed_scoped_exactness' and not campaign.get('failure')
    assert len(campaign['trials']) == len(qualification['trials']) == len(prior['trials']) == len(audit['trials']) == len(scope['schedule']) == 6
    accepted = 0
    products = 0
    recoveries = 0
    cohorts = 0
    for index, (arm, old, sample) in enumerate(zip(audit['trials'], prior['trials'], qualification['trials'], strict=True)):
        trial = arm['trial']
        tag, role = scope['schedule'][index]
        assert tag == arm['case'] and role == 'candidate' and trial == f'{index + 1:02}-{tag}-{role}'
        base = f'trials/{trial}/'
        here = 'resident/' + base
        assert trial == old['trial'] == sample['trial'] and arm['config'] == old['config'] == sample['config']
        assert {(field, arm[field]) for field in ('products', 'observations', 'recoveries_without_append')} == {
            (field, old[field]) for field in ('products', 'observations', 'recoveries_without_append')
        }
        expected = f'resident/qualify191/expected/{tag}.json'
        assert admission['inputs'][tag] == {'configuration': arm['config'], 'original_products': binding(files[expected])}
        assert frozen['cells'][tag]['manifest'] == binding(files[expected])
        assert baseline_index[here + 'products.json'] == binding(files['prior/' + base + 'products.json'])
        manifest = record(here + 'products.json')
        assert manifest == record(expected) == record('prior/' + base + 'products.json')
        assert len(manifest) == arm['products']
        products += arm['products']
        committed = record(here + 'completed.json')
        assert committed['tree'] == TREE and committed['endpoint'] == endpoint['endpoint']
        assert committed['result'] == campaign['trials'][trial]
        for phase in ('run', 'restart'):
            child = record(here + f'{phase}-receipt.json')
            assert (child['exit'], child['stop']) == (0, None)
        restart = record(here + 'work/case/restart-result.json')
        assert restart['no_append'] and restart['exact_original_response'] and arm['recoveries_without_append'] == 1
        recoveries += 1
        result = record(here + 'work/case/result.json')
        assert not result['debug_assertions'] and result['full_original_eight_observations']
        assert result['final_history'] == restart['history']
        assert [result[k] for k in ('population', 'initial_history', 'warmup', 'sample_count')] == arm['config']
        reached = result['samples']
        assert reached == result['all_samples'][result['warmup']:]
        assert reached[-1]['response_sha256'] == restart['response_sha256']
        assert all(operation['exact_reply_history_record_support'] and operation['affected_entities'] == 1 for operation in reached)
        ranked = sorted(reached, key=lambda operation: operation['complete_ns'])
        p50 = ranked[ceil(len(ranked) / 2) - 1]['complete_ns']
        position = ceil(len(ranked) * 0.95) - 1
        p95 = ranked[position]['complete_ns']
        assert p50 == result['p50_ns'] == arm['p50_ns'] == sample['p50_ns']
        assert p95 == result['p95_ns'] == arm['p95_ns'] == sample['p95_ns']
        assert sample['old_p95_ns'] == old['p95_ns']
        if tag == 'smoke':
            assert arm['smoke'] and arm['p95_target_met'] is None
            continue
        cohorts += 1
        assert not arm['smoke'] and len(ranked) == 128 and result['warmup'] == 8
        assert (p95 <= THRESHOLD) == arm['p95_target_met'] == sample['p95_met']
        accepted += int(p95 <= THRESHOLD)
        for phase in ('prepare_ns', 'commit_with_recovery_ns', 'delivery_ns'):
            assert sample['phase_medians_ns'][phase] == {
                'at_or_above_p95': median(row[phase] for row in ranked[position:]),
                'before_p95': median(row[phase] for row in ranked[:position]),
            }
    assert products == 3721 and recoveries == 6 and cohorts == audit['measured_trials'] == 5
    assert accepted == qualification['pass_count'] == audit['calculated_passes']
    print(f'Verified {accepted}/5 measured cohorts within 65 ms p95, {products} original products and {recoveries} exact restarts.')


if __name__ == '__main__':
    verify(Path(__file__).resolve().parent)
