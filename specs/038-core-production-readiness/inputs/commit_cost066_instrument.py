"""Temporary exact-source timing variant; restore production after closed jobs."""
import hashlib
import json
from pathlib import Path
import sys
import tomllib

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from source_manifest import verify, collect, retain
from phase_profile_logic import require_closed
from endpoint_baseline import command, executable_digest, validate_result
from endpoint_hash_compare import compare

W = guarded(P / 'commit-cost066-probe001')
sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(guarded(path)))
quality = load(E / 'current-native-quality-018.json')
mode = sys.argv[1]
assert mode in ['prepare', 'metadata', 'build', 'run', 'compare', 'restore']

MODULE = r'''
// CORE066: bounded synchronous diagnostic only; not a production API.
#[doc(hidden)]
pub mod core066_cost {
    use std::cell::Cell;
    use std::time::Instant;
    thread_local! {
        static ACTIVE: Cell<bool> = const { Cell::new(false) };
        static NS: Cell<[u64; 20]> = const { Cell::new([0; 20]) };
        static HITS: Cell<[u64; 20]> = const { Cell::new([0; 20]) };
    }
    pub struct Span { slot: usize, start: Option<Instant> }
    pub fn span(slot: usize) -> Span {
        let start = if ACTIVE.try_with(Cell::get).unwrap_or(false) { Some(Instant::now()) } else { None };
        Span { slot, start }
    }
    impl Drop for Span {
        fn drop(&mut self) {
            let Some(start) = self.start else { return };
            let ns = u64::try_from(start.elapsed().as_nanos()).unwrap_or(u64::MAX);
            let _ = NS.try_with(|cell| {
                let mut values = cell.get();
                if let Some(value) = values.get_mut(self.slot) { *value = value.saturating_add(ns); }
                cell.set(values);
            });
            let _ = HITS.try_with(|cell| {
                let mut values = cell.get();
                if let Some(value) = values.get_mut(self.slot) { *value = value.saturating_add(1); }
                cell.set(values);
            });
        }
    }
    pub fn reset() { NS.with(|v| v.set([0; 20])); HITS.with(|v| v.set([0; 20])); ACTIVE.with(|v| v.set(true)); }
    pub fn take() -> ([u64; 20], [u64; 20]) {
        ACTIVE.with(|v| v.set(false));
        (NS.with(|v| v.replace([0; 20])), HITS.with(|v| v.replace([0; 20])))
    }
}
'''

def closed(run, codes={0}):
    require_closed(load(E / run / 'receipt.json'), load(E / (run + '-source-after.json')), codes)

if mode == 'prepare':
    assert not guarded(P / 'active-tree.json').exists()
    closed('commit-cost-feedback001', {1})
    feedback = load(E / 'commit-cost-feedback-066.json')
    assert feedback['repeated_latency_miss'] and feedback['small_population_control_within_budget']
    verify(R, E, quality['files_manifest'])
    W.mkdir(mode=0o700, exist_ok=False)
    guarded(W / 'src').mkdir(); guarded(W / 'native-frames').mkdir()
    guarded(W / 'controller.py').write_bytes(read(Path(__file__)))
    originals = {}; values = {}; patches = []
    def edit(path, old, new):
        if path not in values:
            originals[path] = read(R / path).decode(); values[path] = originals[path]
        assert values[path].count(old) == 1, (path, old)
        values[path] = values[path].replace(old, new, 1)
        patches.append(dict(path=path, before=old, after=new))
    lib = 'crates/behavior-store/src/lib.rs'
    originals[lib] = read(R / lib).decode(); values[lib] = originals[lib] + MODULE
    session = 'crates/behavior-store/src/store/session.rs'
    edit(session, '    pub fn commit_with_recovery(&mut self, operation_id: &str) -> R<Confirmed> {',
         '    pub fn commit_with_recovery(&mut self, operation_id: &str) -> R<Confirmed> {\n        let _core066_total = crate::core066_cost::span(0);')
    edit(session, '        let original_text = observation.to_json_string();',
         '        let core066_encode = crate::core066_cost::span(1);\n        let original_text = observation.to_json_string();\n        drop(core066_encode);\n        let core066_provenance = crate::core066_cost::span(2);')
    edit(session, '            observation.diagnostics(),\n        )?;\n        pending.recovery_id',
         '            observation.diagnostics(),\n        )?;\n        drop(core066_provenance);\n        pending.recovery_id')
    edit(session, '        self.status = SessionStatus::Quarantined;\n        let record = crate::recovery::RecoveryRecord {\n            format: crate::recovery::FORMAT.into(),',
         '        self.status = SessionStatus::Quarantined;\n        let core066_record = crate::core066_cost::span(3);\n        let record = crate::recovery::RecoveryRecord {\n            format: crate::recovery::FORMAT.into(),')
    edit(session, '            provenance: Some(provenance),\n        };\n        self.store\n            .backend()\n            .save_operation',
         '            provenance: Some(provenance),\n        };\n        drop(core066_record);\n        let core066_save = crate::core066_cost::span(4);\n        self.store\n            .backend()\n            .save_operation')
    edit(session, '        self.status = SessionStatus::Prepared;\n        self.commit()\n',
         '        drop(core066_save);\n        self.status = SessionStatus::Prepared;\n        self.commit()\n')
    edit(session, '    fn accepted(&mut self, parent: &HistoryRef, publication: Committed) -> Confirmed {',
         '    fn accepted(&mut self, parent: &HistoryRef, publication: Committed) -> Confirmed {\n        let _core066_accepted = crate::core066_cost::span(11);')
    store = 'crates/behavior-store/src/store.rs'
    edit(store, '        context: Option<&behavior_verify::governance::trusted::AuthorizationContextV2>,\n    ) -> R<Committed> {\n        let _document_scope = self.document_scope();',
         '        context: Option<&behavior_verify::governance::trusted::AuthorizationContextV2>,\n    ) -> R<Committed> {\n        let _core066_store = crate::core066_cost::span(5);\n        let _document_scope = self.document_scope();')
    edit(store, '        let (parent_versions, derived_reads, derived_writes, derived_facts) =\n            self.rederive(module, &at_schema, parent, &bundle.record)?;',
         '        let core066_rederive = crate::core066_cost::span(6);\n        let (parent_versions, derived_reads, derived_writes, derived_facts) =\n            self.rederive(module, &at_schema, parent, &bundle.record)?;\n        drop(core066_rederive);')
    edit(store, '        let record = TransitionRecord {\n            format: if v2 {',
         '        let core066_product = crate::core066_cost::span(7);\n        let record = TransitionRecord {\n            format: if v2 {')
    edit(store, '        let carry = self.validate_incremental_child_at(\n            module,\n            parent,',
         '        drop(core066_product);\n        let core066_child = crate::core066_cost::span(8);\n        let carry = self.validate_incremental_child_at(\n            module,\n            parent,')
    edit(store, '        // 5. The atomic compare-and-set.\n',
         '        drop(core066_child);\n        // 5. The atomic compare-and-set.\n')
    before = '''        match self
            .backend
            .commit(
                &head.last_record,
                &versions,
                &removals,
                &ref_changes,
                &record,
                &new_head,
            )
            .map_err(backend_err)?
        {'''
    after = before.replace('        match self', '        let core066_backend = crate::core066_cost::span(9);\n        let core066_outcome = self').replace('            .map_err(backend_err)?\n        {', '            .map_err(backend_err)?;\n        drop(core066_backend);\n        match core066_outcome {')
    edit(store, before, after)
    edit(store, '                self.carry_incremental_child(carry, &new_head, &versions, &removals, &ref_changes);',
         '                let core066_carry = crate::core066_cost::span(10);\n                self.carry_incremental_child(carry, &new_head, &versions, &removals, &ref_changes);\n                drop(core066_carry);')
    edit(store, '    fn validate_snapshot_full(&self, module: &Module, position: u64) -> R<SeedFacts> {',
         '    fn validate_snapshot_full(&self, module: &Module, position: u64) -> R<SeedFacts> {\n        let _core066_full = crate::core066_cost::span(16);')
    edit(store, '            behavior_core::record::reproduce_observed_with(module, &record.to_string(), &facts)\n                .map(|(_, observed)| observed)',
         '            let _core066_fallback = crate::core066_cost::span(17);\n            behavior_core::record::reproduce_observed_with(module, &record.to_string(), &facts)\n                .map(|(_, observed)| observed)')
    journal = 'crates/behavior-store/src/journal.rs'
    edit(journal, '        let value = serde_json::to_value(entry).map_err(error)?;\n        let bytes = behavior_core::canonical::to_canonical_string(&value).map_err(error)?;',
         '        let core066_slot = if filename.starts_with("operation-") { 12 } else { 14 };\n        let core066_encode = crate::core066_cost::span(core066_slot);\n        let value = serde_json::to_value(entry).map_err(error)?;\n        let bytes = behavior_core::canonical::to_canonical_string(&value).map_err(error)?;\n        drop(core066_encode);\n        let _core066_io = crate::core066_cost::span(core066_slot + 1);')
    recovery = 'crates/behavior-store/src/recovery.rs'
    edit(recovery, '        let reproduced = match retained {',
         '        let core066_replay = crate::core066_cost::span(18);\n        let reproduced = match retained {')
    edit(recovery, '        if reproduced.to_json_string() != observation || reproduced.diagnostics() != diagnostics {',
         '        drop(core066_replay);\n        if reproduced.to_json_string() != observation || reproduced.diagnostics() != diagnostics {')
    inverse = dict(values); inverse[lib] = inverse[lib][:-len(MODULE)]
    for patch in reversed(patches):
        assert inverse[patch['path']].count(patch['after']) == 1
        inverse[patch['path']] = inverse[patch['path']].replace(patch['after'], patch['before'], 1)
    assert inverse == originals
    rows = []
    for i, path in enumerate(sorted(values)):
        before_path = guarded(W / 'native-frames' / (str(i) + '-before.rs'))
        after_path = guarded(W / 'native-frames' / (str(i) + '-after.rs'))
        before_path.write_text(originals[path]); after_path.write_text(values[path])
        rows.append(dict(path=path, before=dict(path=str(before_path), bytes=len(originals[path].encode()), sha256=sha(originals[path].encode())),
                         after=dict(path=str(after_path), bytes=len(values[path].encode()), sha256=sha(values[path].encode()))))
    caller_before = read(F / 'inputs/endpoint_main.rs').decode()
    caller = caller_before
    changes = [
        ('let t=Instant::now();let confirmed=session.commit_with_recovery(&id)?;let commit_ns=ns(t);',
         'behavior_store::core066_cost::reset();let t=Instant::now();let confirmed=session.commit_with_recovery(&id)?;let commit_ns=ns(t);let core066=behavior_store::core066_cost::take();'),
        ('"affected_entities":1,"file_syncs":1,"directory_syncs":1',
         '"affected_entities":1,"file_syncs":1,"directory_syncs":1,"core066_commit_phases":core066'),
        ('fn main(){let args:', 'fn main(){behavior_store::core066_cost::reset();{let _canary=behavior_store::core066_cost::span(19);std::thread::sleep(std::time::Duration::from_millis(1));}let(ns,hits)=behavior_store::core066_cost::take();assert!(ns[19]>0&&hits[19]==1);let args:'),
    ]
    for old, new in changes:
        assert caller.count(old) == 1; caller = caller.replace(old, new)
    restored = caller
    for old, new in reversed(changes):
        assert restored.count(new) == 1; restored = restored.replace(new, old)
    assert restored == caller_before
    guarded(W / 'src/main.rs').write_text(caller); guarded(W / 'caller-before.rs').write_text(caller_before)
    guarded(W / 'src/ld8.rs').write_bytes(read(F / 'inputs/endpoint_ld8.rs'))
    manifest = '[package]\nname="core066-cost-probe"\nversion="0.0.0"\nedition="2024"\n[workspace]\nresolver="3"\n[dependencies]\n'
    for crate in ['behavior-engine', 'behavior-store']:
        manifest += crate + '={path=' + json.dumps(str(R / 'crates' / crate)) + '}\n'
    manifest += 'serde_json="1"\nsha2="0.10"\n'
    guarded(W / 'Cargo.toml').write_text(manifest); guarded(W / 'Cargo.lock').write_bytes(read(R / 'Cargo.lock'))
    frame = dict(format='core038.commit-cost-instrument-source.v1', native_files=rows, patches=patches,
                 appended_module=MODULE, native_inverse_frame_exact=True, caller_patches=changes,
                 caller_inverse_frame_exact=True, baseline_native_source_manifest=quality['files_manifest'],
                 controller_sha256=sha(read(Path(__file__))), source_git_parent='cd356a8d48f6bb13e1f8ef345956ea1cc818020b',
                 scope='Temporary five-file actual-source timing variant and caller-only observer. All original validation/control/order/publication logic remains. No production API/assurance change; exact source restoration is mandatory after closed runs. Inclusive nested phase times are not additive.')
    guarded(W / 'source-frame.json').write_text(json.dumps(frame, indent=2) + '\n')
    for row in rows:
        assert read(R / row['path']) == read(Path(row['before']['path']))
    for row in rows:
        guarded(R / row['path']).write_bytes(read(Path(row['after']['path'])))
    original_refs = load(E / quality['files_manifest']['path'])
    actual = collect(R, [row['path'] for row in original_refs]); changes_by_path = {row['path']: row for row in rows}
    expected = [dict(path=row['path'], bytes=changes_by_path[row['path']]['after']['bytes'], sha256=changes_by_path[row['path']]['after']['sha256']) if row['path'] in changes_by_path else row for row in original_refs]
    assert actual == expected
    reference = dict(root_id='work', **retain(E, actual))
    frame['variant_native_source_manifest'] = reference
    guarded(W / 'source-frame.json').write_text(json.dumps(frame, indent=2) + '\n')
    guarded(E / 'commit-cost-source-066.json').write_bytes(read(W / 'source-frame.json'))
    print(json.dumps(dict(prepared=True, native_files=len(rows), inverse_frame=True)))
    raise SystemExit(0)

frame = load(W / 'source-frame.json')
verify(R, E, frame['variant_native_source_manifest'])
assert frame['controller_sha256'] == sha(read(Path(__file__)))
tools = load(F / 'inputs/tools.json')
if mode == 'metadata':
    command(W, 'metadata', [tools['native']['cargo']['path'], 'metadata', '--offline', '--format-version', '1', '--manifest-path', str(W / 'Cargo.toml')], 60)
    expected = {tuple(p.get(k) for k in ['name', 'version', 'source', 'checksum']) for p in tomllib.loads(read(R / 'Cargo.lock').decode())['package']}
    actual = {tuple(p.get(k) for k in ['name', 'version', 'source', 'checksum']) for p in tomllib.loads(read(W / 'Cargo.lock').decode())['package'] if p['name'] != 'core066-cost-probe'}
    assert actual <= expected
    sources = []
    for name in ['Cargo.toml', 'Cargo.lock', 'src/main.rs', 'src/ld8.rs', 'caller-before.rs', 'controller.py', 'source-frame.json']:
        raw = read(W / name); sources.append(dict(path=name, bytes=len(raw), sha256=sha(raw)))
    guarded(W / 'subject.json').write_text(json.dumps(dict(sources=sources, native_manifest=frame['variant_native_source_manifest']), indent=2) + '\n')
elif mode == 'restore':
    assert not guarded(P / 'active-tree.json').exists()
    for row in frame['native_files']:
        assert read(R / row['path']) == read(Path(row['after']['path']))
    for row in frame['native_files']:
        guarded(R / row['path']).write_bytes(read(Path(row['before']['path'])))
    verify(R, E, quality['files_manifest'])
    assert all(b'core066_cost' not in read(R / row['path']) for row in frame['native_files'])
    guarded(E / 'commit-cost-restoration-066.json').write_text(json.dumps(dict(exact_production_source_restored=True, native_manifest=quality['files_manifest'], frame_sha256=sha(read(W / 'source-frame.json'))), indent=2) + '\n')
else:
    subject = load(W / 'subject.json')
    for row in subject['sources']:
        raw = read(W / row['path']); assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
    if mode == 'build':
        closed('commit-cost-metadata001')
        command(W, 'build', [tools['native']['cargo']['path'], 'build', '--release', '--offline', '--locked', '--manifest-path', str(W / 'Cargo.toml'), '-vv'], 900)
        log = read(W / 'build.stderr.txt').decode(); assert 'overflow-checks=on' in log and 'opt-level=3' in log
        binary = guarded(W / 'endpoint.exe'); checksum = executable_digest(P / 'target/release/core066-cost-probe', binary); binary.chmod(0o700)
        assert checksum != load(F / 'inputs/commit-cost-plan-066.json')['baseline_binary_sha256']
        guarded(W / 'build-result.json').write_text(json.dumps(dict(binary_sha256=checksum, subject_sha256=sha(read(W / 'subject.json')), distinct_from_baseline=True)) + '\n')
    elif mode == 'run':
        closed('commit-cost-build001')
        build = load(W / 'build-result.json'); binary = guarded(W / 'endpoint.exe'); assert executable_digest(binary) == build['binary_sha256']
        root = guarded(P / 'tmp/commit-cost066-probe001'); assert not root.exists()
        case = load(F / 'inputs/commit-cost-plan-066.json')['cases']['baseline1']
        command(W, 'run', [str(binary), 'run', str(root)] + [str(case[key]) for key in ['population', 'history', 'warmup', 'samples']], 60)
        value = load(root / 'result.json'); validate_result(value, case)
        for row in value['samples']:
            ns, hits = row['core066_commit_phases']; assert len(ns) == len(hits) == 20
            assert all(hits[i] == 1 and ns[i] > 0 for i in [0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,18])
            assert hits[19] == ns[19] == 0
            assert sum(ns[i] for i in [1,2,3,4,5,11]) <= ns[0] <= row['commit_with_recovery_ns']
            assert ns[12] + ns[13] <= ns[4] and ns[14] + ns[15] <= ns[9]
        guarded(W / 'run-result.json').write_text(json.dumps(value, indent=2) + '\n')
    else:
        closed('commit-cost-probe-run001')
        rows = compare(P / 'tmp/commit-cost066-baseline1', P / 'tmp/commit-cost066-probe001')
        assert rows == compare(P / 'tmp/commit-cost066-baseline2', P / 'tmp/commit-cost066-probe001') and len(rows) == 17
        result = dict(format='core038.commit-cost-phases.v1', exact_original_files=rows,
                      samples=load(W / 'run-result.json')['samples'], frame_sha256=sha(read(W / 'source-frame.json')),
                      scope='Actual instrumented Native intervals, separate from uninstrumented latency. Nested inclusive times are not additive; finite exact output comparisons do not close native P1-P8 or production performance.', whole_product_complete=False)
        guarded(E / 'commit-cost-phases-066.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(dict(mode=mode, completed=True, whole_product_complete=False)))
