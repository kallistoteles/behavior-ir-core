"""Instrument only the endpoint caller; production sources remain unchanged."""
import hashlib
import json
from pathlib import Path
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from source_manifest import verify
from endpoint_baseline import command, executable_digest, validate_result
from endpoint_hash_compare import compare
from acceptance_products_diagnosis import closed

W = P / 'acceptance-allocation065001'
sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(guarded(path)))


def main():
    mode = sys.argv[1]
    assert mode in ['prepare', 'build', 'run', 'compare']
    quality = load(E / 'current-native-quality-018.json')
    verify(R, E, quality['files_manifest'])
    tools = load(F / 'inputs/tools.json')
    plan_path = F / 'inputs/acceptance-allocation-plan-065.json'
    plan = load(plan_path)
    if mode == 'prepare':
        W.mkdir(mode=0o700, exist_ok=False)
        guarded(W / 'src').mkdir(mode=0o700)
        before = read(F / 'inputs/endpoint_main.rs').decode()
        patches = [
            ('let t=Instant::now();session.prepare(&req,NOW,None)?;let prepare_ns=ns(t);',
             'let allocation_start=core064_allocations();let t=Instant::now();session.prepare(&req,NOW,None)?;let prepare_ns=ns(t);let prepare_allocations=core064_since(allocation_start);'),
            ('let t=Instant::now();let confirmed=session.commit_with_recovery(&id)?;let commit_ns=ns(t);',
             'let allocation_start=core064_allocations();let t=Instant::now();let confirmed=session.commit_with_recovery(&id)?;let commit_ns=ns(t);let commit_allocations=core064_since(allocation_start);'),
            ('let t=Instant::now();let mut sink=Sink::open(&output)?;',
             'let allocation_start=core064_allocations();let t=Instant::now();let mut sink=Sink::open(&output)?;'),
            ('let delivery_ns=ns(t);let complete_ns=ns(started);',
             'let delivery_ns=ns(t);let delivery_allocations=core064_since(allocation_start);let complete_ns=ns(started);'),
            ('"affected_entities":1,"file_syncs":1,"directory_syncs":1',
             '"affected_entities":1,"file_syncs":1,"directory_syncs":1,"diagnostic_allocations":{"prepare":prepare_allocations,"commit":commit_allocations,"delivery":delivery_allocations}'),
            ('fn main(){let args:', 'fn main(){core064_allocation_canary();let args:'),
        ]
        after = before
        for old, new in patches:
            assert after.count(old) == 1
            after = after.replace(old, new, 1)
        restored = after
        for old, new in reversed(patches):
            assert restored.count(new) == 1
            restored = restored.replace(new, old, 1)
        assert restored == before
        probe = read(F / 'inputs/acceptance_allocation_probe064.rs')
        guarded(W / 'src/main.rs').write_bytes(after.encode() + b'\n' + probe)
        guarded(W / 'source-before.rs').write_text(before)
        guarded(W / 'probe.rs').write_bytes(probe)
        guarded(W / 'src/ld8.rs').write_bytes(read(F / 'inputs/endpoint_ld8.rs'))
        manifest = '[package]\nname="acceptance-allocation065"\nversion="0.0.0"\nedition="2024"\n[workspace]\nresolver="3"\n[dependencies]\n'
        manifest += 'behavior-engine={path=' + json.dumps(str(R / 'crates/behavior-engine')) + '}\nserde_json="1"\nsha2="0.10"\nserde={version="1",features=["derive"]}\n'
        guarded(W / 'Cargo.toml').write_text(manifest)
        guarded(W / 'Cargo.lock').write_bytes(read(R / 'Cargo.lock'))
        command(W, 'metadata', [tools['native']['cargo']['path'], 'metadata', '--offline', '--format-version', '1', '--manifest-path', str(W / 'Cargo.toml')], 60)
        sources = []
        for name in ['Cargo.toml', 'Cargo.lock', 'src/main.rs', 'src/ld8.rs', 'source-before.rs', 'probe.rs']:
            raw = read(W / name)
            sources.append(dict(path=name, bytes=len(raw), sha256=sha(raw)))
        subject = dict(format='core038.acceptance-allocation-subject.v1', sources=sources,
                       native_source_manifest=quality['files_manifest'], patches=patches,
                       caller_inverse_frame_checked=True, native_sources_changed=False,
                       controller_sha256=sha(read(Path(__file__))), plan_sha256=sha(read(plan_path)),
                       scope=plan['scope'], whole_product_complete=False)
        guarded(W / 'subject.json').write_text(json.dumps(subject, indent=2) + '\n')
        guarded(W / 'controller.py').write_bytes(read(Path(__file__)))
        guarded(W / 'plan.json').write_bytes(read(plan_path))
        print(json.dumps(dict(prepared=True, source_files=len(sources), inverse_frame=True)))
        return
    subject = load(W / 'subject.json')
    assert subject['native_source_manifest'] == quality['files_manifest']
    assert subject['controller_sha256'] == sha(read(Path(__file__)))
    assert subject['plan_sha256'] == sha(read(plan_path))
    for row in subject['sources']:
        raw = read(W / row['path'])
        assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
    if mode == 'build':
        closed('shared-record-allocation-prepare001', {0})
        assert not guarded(W / 'build-result.json').exists()
        command(W, 'build', [tools['native']['cargo']['path'], 'build', '--release', '--offline', '--locked', '--manifest-path', str(W / 'Cargo.toml'), '-vv'], 900)
        stderr = read(W / 'build.stderr.txt').decode()
        assert 'overflow-checks=on' in stderr and 'opt-level=3' in stderr
        binary = guarded(W / 'endpoint.exe')
        checksum = executable_digest(P / 'target/release/acceptance-allocation065', binary)
        binary.chmod(0o700)
        guarded(W / 'build-result.json').write_text(json.dumps(dict(binary_sha256=checksum, subject_sha256=sha(read(W / 'subject.json')), release_flags_observed=True)) + '\n')
    elif mode == 'run':
        closed('shared-record-allocation-build001', {0})
        build = load(W / 'build-result.json')
        binary = guarded(W / 'endpoint.exe')
        assert executable_digest(binary) == build['binary_sha256']
        assert sha(read(W / 'subject.json')) == build['subject_sha256']
        root = guarded(P / 'tmp/acceptance-allocation065001')
        assert not root.exists()
        case = plan['case']
        command(W, 'run', [str(binary), 'run', str(root)] + [str(case[k]) for k in ['population', 'history', 'warmup', 'samples']], 300)
        result = load(root / 'result.json')
        validate_result(result, case)
        assert all(set(row['diagnostic_allocations']) == {'prepare', 'commit', 'delivery'} for row in result['samples'])
        guarded(W / 'run-result.json').write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(dict(samples=[dict(complete_ns=row['complete_ns'], allocations=row['diagnostic_allocations']) for row in result['samples']], whole_product_complete=False)))
    else:
        closures = [closed(name, {0}) for name in ['shared-record-allocation-run001', 'acceptance-products-baseline1-run001', 'acceptance-products-baseline2-run001']]
        rows = compare(P / 'tmp/acceptance-products064-baseline1', P / 'tmp/acceptance-allocation065001')
        repeated = compare(P / 'tmp/acceptance-products064-baseline1', P / 'tmp/acceptance-products064-baseline2')
        assert rows == repeated
        result = dict(format='core038.acceptance-allocation-comparison.v1', closures=closures,
                      identical_original_files=rows, baseline_repetition_identical=True,
                      allocation_samples=load(W / 'run-result.json')['samples'],
                      scope=plan['scope'], whole_product_complete=False)
        target = guarded(E / 'acceptance-allocation-065.json')
        assert not target.exists()
        target.write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(dict(identical_original_files=len(rows), baseline_repetition_identical=True, whole_product_complete=False)))
    verify(R, E, quality['files_manifest'])


if __name__ == '__main__':
    main()
