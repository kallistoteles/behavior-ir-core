"""Verify the timed cohort and exact enum proof bindings."""

import hashlib
import io
import json
from pathlib import Path
from math import ceil
from statistics import median
import tarfile

FORMAT = "core038.commit-and-enums555.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage555.tar.xz.part{slot:02d}"
        piece = (folder / item["name"]).read_bytes()
        assert 0 < len(piece) <= 45000 and binding(piece) == item["binding"]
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

    def record(name):
        return json.loads(files[name])

    timing = 'timing/'
    resident = timing + 'resident/'
    trial = resident + 'trials/01-n256-h8-candidate/'
    subject = record(timing + 'subject.json')
    profile = record(resident + 'profile.json')
    checked = record(resident + 'results.json')
    measured = record(timing + 'analysis.json')
    result = checked['trials']['01-n256-h8-candidate']
    completion = record(trial + 'completed.json')
    arm = record(resident + 'endpoints.json')['arms']['candidate']
    library = record(resident + 'libraries.json')['candidate']
    admission = record(resident + 'admission.json')
    assert checked['status'] == 'passed_scoped_exactness' and len(checked['trials']) == 1
    assert not profile['production_qualification'] and not profile['protected_artifact_access']
    assert profile['schedule'] == [['n256-h8', 'candidate']]
    assert subject == measured['subject'] and measured['diagnostic_only']
    assert subject['base_tree'] == '4d83d67745aee32bc76a52f053634beb4f5ae5f1'
    assert subject['base'] == '5be69936189cdb58a855503d3593af4ab3896f8d'
    assert subject['tree'] == library['tree'] == arm['tree'] == profile['runtime_tree'] == completion['tree']
    assert subject['tree'] == 'e4763955c15b74dba042e8957795c3a6a1527988'
    assert completion['endpoint'] == arm['endpoint'] and completion['result'] == result
    assert admission['endpoints']['candidate'] == arm and admission['profile'] == binding(files[resident + 'profile.json'])
    assert library['result']['exit'] == 0
    assert library['result']['log'] == binding(files[timing + 'receipts/locked-release-build.log'])
    assert record(timing + 'harness-binding.json')['main.rs'] == binding(files[timing + 'harness/main.rs'])
    for verb in ('run', 'restart'):
        receipt = record(trial + f'{verb}-receipt.json')
        assert receipt['exit'] == 0 and receipt['stop'] is None
        assert arm['endpoint']['path'] in receipt['argv']
    products = record(trial + 'products.json')
    assert record(resident + 'qualify191/expected/n256-h8.json') == products
    assert len(products) == result['products'] == 692
    observations = record(trial + 'work/case/result.json')
    restart = record(trial + 'work/case/restart-result.json')
    assert restart['no_append'] and restart['exact_original_response'] and result['recoveries_without_append'] == 1
    assert observations['final_history'] == restart['history'] and observations['full_original_eight_observations']
    entries = observations['all_samples']
    samples = record(trial + 'work/commit-spans.json')['samples']
    assert len(entries) == len(samples) == result['observations'] == 136
    assert observations['samples'] == entries[8:]
    assert all(row['exact_reply_history_record_support'] and row['affected_entities'] == 1 for row in entries)
    names = ('recovery_provenance', 'support_assembly', 'support_save', 'support_encode', 'support_decode',
             'rederive', 'event_hash', 'incremental_child', 'backend_acceptance', 'commit_after_support')
    rows = []
    for entry, sample in zip(entries[8:], samples[8:], strict=True):
        recovery, assembly, support, encode, decode, rederive, event_hash, child, acceptance, after = sample
        known = recovery + assembly + support + after
        inner = rederive + event_hash + child + acceptance
        full = entry['commit_with_recovery_ns']
        assert min(sample) > 0 and encode + decode <= support and inner <= after and known <= full
        rows.append((entry['complete_ns'], *sample, full, after - inner, full - known))
    rows.sort(key=lambda row: row[0])
    rank = ceil(0.95 * len(rows)) - 1
    assert len(rows[rank:]) == measured['tail_count'] == 7
    for index, name in enumerate(('complete', *names, 'commit', 'after_other', 'commit_other')):
        times = [row[index] for row in rows]
        ordered = sorted(times)
        assert measured['metrics'][name] == {'p50_ns': ordered[63], 'p95_ns': ordered[rank],
            'ordinary_median_ns': median(times[:rank]), 'tail_median_ns': median(times[rank:])}
    assert measured['metrics']['complete']['p95_ns'] == observations['p95_ns']
    enums = 'enums/'
    extraction = record(enums + 'result.json')
    enum_subject = record(enums + 'subject.json')
    assert extraction['exit'] == 0 and enum_subject == extraction['trial']
    assert enum_subject['tree'] == 'd5700c0ecc138a5844cc7483d35c69566b473240'
    assert enum_subject['commit'] == 'a8f819ba25fdcc51dea9aab088058f0d146498bd'
    assert extraction['ir'] == binding(files[enums + 'DirectModuleEnums552.llbc'])
    assert extraction['products']['translation.json'] == binding(files[enums + 'generated/translation.json'])
    axiom_report = record(enums + 'lean/axioms.json')
    for label, exit_code, marker in (
        ('EnumDecoder-complete', 0, b''),
        ('EnumDecoderChecks', 0, b"'EnumDecoder.exact' depends on axioms:"),
        ('enum-fresh-replay', 0, b'Fresh default kernel accepted 4 roots'),
        ('enum-fake-proof', 1, b"declaration type mismatch, 'EnumDecoder.exact'"),
        ('enum-rule-mutation', 1, b'StringList.expectedValue model.strings true'),
    ):
        prefix = enums + 'lean/logs/' + label
        receipt = record(prefix + '.json')
        content = files[prefix + '.log']
        assert receipt['exit'] == exit_code and receipt['log'] == binding(content) and marker in content
        if label == 'enum-fresh-replay':
            actual = {line.removeprefix('Declared axiom in closure ') for line in content.decode().splitlines()
                      if line.startswith('Declared axiom in closure ')}
            assert actual == set().union(*map(set, axiom_report.values()))
    print('Verified four scoped enum proof roots, two rejection controls and the 136 exact timed transitions.')


if __name__ == '__main__':
    verify(Path(__file__).resolve().parent)
