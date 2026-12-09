"""Reconstruct the composed endpoint sources on the pinned Native954 inputs."""
import difflib
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

repo = Path('/data/repos/behavior-ir-core-033')
feature = repo / 'specs/038-core-production-readiness'
evidence = feature/'evidence'
sys.path[:0] = [str(feature/'inputs'), str(repo/'experiments/kernel037'),
               str(feature/'inputs/candidate129')]
from source_manifest import verify
from runner import read, guarded
from typed_patch129 import store_typed, verify_typed

RAM = Path('/dev/shm')
work = Path(__file__).absolute().parent
verify_rel = 'crates/behavior-verify/src/governance/trusted.rs'
memo_rel = 'crates/behavior-store/src/documents/candidate_memo.rs'
protected = {'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'}

def safe(path):
    assert not protected.intersection(Path(path).parts)
    return guarded(Path(path))

def load(path):
    raw = read(safe(path))
    return json.loads(gzip.decompress(raw) if Path(path).suffix=='.gz' else raw)

def ref(raw):
    return {'bytes':len(raw), 'sha256':sha256(raw).hexdigest()}

def confirmed(row):
    raw = read(safe(row['path']))
    assert ref(raw)=={key:row[key] for key in ('bytes','sha256')}
    return raw

def successful(receipt):
    assert receipt['commands']
    assert all(x['exit_code']==0 and x['group_empty'] and x['stop_reason'] is None
               for x in receipt['commands'].values())

def phrase(body, start, end):
    return body[body.index(start):body.index(end,body.index(start))]

def write_patch(path, before, after):
    edits=[]
    for rel in sorted(after):
        original, candidate = before[rel], after[rel]
        if original != candidate:
            edits.extend(difflib.unified_diff(original.decode().splitlines(keepends=True),
                                                candidate.decode().splitlines(keepends=True),
                                                fromfile='a/'+rel,tofile='b/'+rel))
    path.write_text(''.join(edits))

build_path=RAM/'core038-endpoint145-build/result.json'
core_path=RAM/'core038-replay144-retry/result.json'
store_path=RAM/'core038-transition139-integration/result.json'
original_verify_prefix=RAM/'behavior-core133-recovery-1000/sources'
matrix_path=RAM/'core038-endpoint145-matrix/result.json'
old_typed_path=evidence/'candidate129/typed-endpoint.json.gz'
build, core, store, matrix, old_typed=map(load,(build_path,core_path,store_path,matrix_path,old_typed_path))
assert build['status']=='passed' and matrix['status']=='passed_diagnostic'
assert old_typed['source_unchanged'] and set(old_typed['changed_source'])=={verify_rel,memo_rel}
for record in (build,store,matrix,old_typed):
    successful(record)
assert core['commands']['compile-core']['exit_code']==0 and core['commands']['compile-core']['group_empty']
assert core['manifest']==old_typed['native_source_manifest']==build['source_manifest']
assert core['artifacts']['candidate_core']==build['artifacts']['behavior_core']
assert matrix['binary']==build['artifacts']['candidate_endpoint079']
assert matrix['compile']=={'path':str(build_path),**ref(read(safe(build_path)))}
confirmed(matrix['binary'])
assert not protected.intersection(part for row in load(evidence/build['source_manifest']['path'])
                                  for part in Path(row['path']).parts)
native=verify(repo,evidence,build['source_manifest'])
assert len(native)==1631
catalog={row['path']:row for row in native}
produced={}
origins={}

def stage(rel, row):
    assert rel not in produced and rel in catalog, rel
    produced[rel]=confirmed(row)
    origins[rel]=row

for rel, row in core['staged'].items():
    assert rel.startswith('crates/behavior-core/src/')
    stage(rel,row)
for rel,row in store['sources'].items():
    if rel.startswith('crates/behavior-store/src/'):
        assert build['inputs'][row['path']]==row
        stage(rel,row)
for path,row in build['inputs'].items():
    p=Path(path)
    if p.is_relative_to(original_verify_prefix):
        rel=str(p.relative_to(original_verify_prefix))
        if rel.startswith(('crates/behavior-verify/src/','crates/behavior-engine/src/')):
            stage(rel,row)
assert {p.split('/')[1] for p in produced}=={'behavior-core','behavior-store','behavior-verify','behavior-engine'}
baseline={rel:confirmed({**catalog[rel],'path':str(repo/rel)}) for rel in produced}
typed_verify=confirmed(old_typed['staged'][verify_rel])
typed_store=confirmed(old_typed['staged'][memo_rel])
assert verify_typed(produced[verify_rel])==typed_verify
new_memo=store_typed(produced[memo_rel])
start=b'fn compute('
end=b'\n}\n'
assert phrase(new_memo,start,end)==phrase(typed_store,start,end)
start=b'pub(super) fn normalize('
assert new_memo[new_memo.index(start):]==produced[memo_rel][produced[memo_rel].index(start):]
old_prefix=produced[memo_rel][:produced[memo_rel].index(b'fn compute(')]
new_prefix=new_memo[:new_memo.index(b'fn compute(')]
assert old_prefix.replace(b'use super::{Json, R, StoreError, hash_of};',
                          b'use super::{Json, R, StoreError};')==new_prefix
candidate={**produced, verify_rel:typed_verify, memo_rel:new_memo}
before_format=candidate.copy()
session_rel='crates/behavior-store/src/store/session.rs'
reformats={
    session_rel:[
        (b'            self.store.capture_invocation_provenance(self.program, &parent, observation)?;',
         b'            self.store\n                .capture_invocation_provenance(self.program, &parent, observation)?;'),
        (b'            self.store.capture_invocation_provenance(self.program, &pending.parent, observation)?;',
         b'            self.store\n                .capture_invocation_provenance(self.program, &pending.parent, observation)?;'),
    ],
    verify_rel:[
        (b'''                && left.iter().zip(right).all(|((key, value), (other_key, other_value))| {
                    key == other_key && same_json_order(value, other_value)
                })''',
         b'''                && left
                    .iter()
                    .zip(right)
                    .all(|((key, value), (other_key, other_value))| {
                        key == other_key && same_json_order(value, other_value)
                    })'''),
        (b'                && left.iter().zip(right).all(|(value, other)| same_json_order(value, other))',
         b'''                && left
                    .iter()
                    .zip(right)
                    .all(|(value, other)| same_json_order(value, other))'''),
    ],
}
for rel, replacements in reformats.items():
    for old,new in replacements:
        assert candidate[rel].count(old)==1
        candidate[rel]=candidate[rel].replace(old,new)
    assert b''.join(before_format[rel].split())==b''.join(candidate[rel].split())
write_patch(work/'composed145.patch',baseline,produced)
write_patch(work/'ordered-reuse.patch',produced,before_format)
write_patch(work/'format.patch',before_format,candidate)
write_patch(work/'composed148.patch',baseline,candidate)

changes=[]
for rel in sorted(candidate):
    same=baseline[rel]==candidate[rel]
    if not same:
        changes.append({'path':rel,'native':ref(baseline[rel]),'measured':ref(produced[rel]),
                        'candidate':ref(candidate[rel]),'measured_source':origins[rel]})
    for folder,data in [('native',baseline[rel]),('measured',produced[rel]),('candidate',candidate[rel])]:
        if not same:
            target=work/folder/rel
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(data)
assert sum(produced[k]!=before_format[k] for k in candidate)==2
receipt={'format':'core038.endpoint148-composition.v1',
         'native_source_manifest':build['source_manifest'],'native_files_verified':len(native),
         'staged_compiler_source_files':len(produced),'changed_files':changes,
         'measured_matrix':{'path':str(matrix_path),**ref(read(safe(matrix_path)))},
         'typed_endpoint':{'path':str(old_typed_path),**ref(read(safe(old_typed_path)))},
         'verify_matches_typed_endpoint_before_format':True,
         'format_only_paths':sorted(reformats),'store_compute_matches_typed_endpoint':True,
         'store_borrowed_lookup_preserved':True,'composed148_native_executed':False,
         'whole_product_complete':False}
(work/'composition.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(f"{len(native)} Native inputs, {len(produced)} compiled source inputs, {len(changes)} changed source files")
for row in changes:
    print(row['path'])
