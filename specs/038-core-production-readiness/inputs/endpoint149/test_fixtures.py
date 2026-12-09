"""Rebind the fixtures that the unchanged CI gates read outside the native inventory."""
from hashlib import sha1,sha256
import json
from pathlib import Path

repo=Path('/data/repos/behavior-ir-core-033')
here=Path(__file__).absolute().parent
protected={'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'}
snapshot=json.loads((here/'tree-before-complete.json').read_bytes())
assert snapshot['sha']=='48f7419add16045395e17b57b526966bcf7b8744'
entries={row['path']:row for row in snapshot['tree']
         if not protected.intersection(Path(row['path']).parts)}
s17='specs/017-resulting-state-validity/evidence/runs/'
s28='specs/028-query-summary-congruence/evidence/'
s29='specs/029-incremental-global-validation/'
s31='specs/031-scalable-execution-evidence/benchmarks/'
def append_file(table,name,reason):
    p=Path(name)
    assert not p.is_absolute() and '..' not in p.parts and not protected.intersection(p.parts)
    source=repo / p
    if name not in table:
        table[name]=set()
    table[name].add(reason)
    assert source.is_file() and not source.is_symlink()

needed={}
for leaf in ('archived-receipt-verifier-0.8.json','archive-proof-run.json'):
    append_file(needed,s17+'US2/profiles/'+leaf,'archived verifier compatibility')
for leaf in ('host-store/bundle.json','host-store/store.json','host-store/evidence.json',
             'host-store/context.json','committed-store.json','genesis-store.json','stream.stdout.txt'):
    append_file(needed,s17+'US4/signed-archive08-baseline/'+leaf,'historic Store and bundle replay')
for leaf in ('valid-create.json','receipt.json','partial-parent.json','invalid-create.json','project-margin-zero.json'):
    append_file(needed,s17+'US4/current-fixtures/attempt1/actual-records/'+leaf,'resulting-state gate harness')
baseline=json.loads((repo/(s28+'baseline.json')).read_bytes())
for name,digest in baseline['artifact_sha256'].items():
    assert Path(name).name==name
    append_file(needed,s28+name,'query-summary golden artifact')
    actual=sha256((repo/(s28+name)).read_bytes()).hexdigest()
    assert digest in (actual,'sha256:'+actual)
for leaf in ('baseline.json','semantic-identities.json','negative-baseline.json','missing-guard-baseline.json'):
    append_file(needed,s28+leaf,'query-summary semantic controls')
for leaf in ('evaluation-profile.json','benchmarks/corpus.json','benchmarks/evaluate.py','benchmarks/run.py',
             'benchmarks/test_evaluate.py','benchmarks/test_run.py'):
    append_file(needed,s29+leaf,'incremental-validation quality controls')
profile=json.loads((repo/(s29+'evaluation-profile.json')).read_bytes())
for name in profile['harness_sha256']:
    if name.startswith(s29):
        append_file(needed,name,'digest-locked incremental-validation harness')
for leaf in ('artifacts.py','prepare.py','run.py','package_evidence.py','smoke.py','cases.json','oracles.json',
             'profile.json','test_artifacts.py','test_compare.py','test_experiments.py','test_packed.py',
             'test_prepare.py','test_run.py'):
    append_file(needed,s31+leaf,'scalable-execution evidence test discovery')
output=[]
for path,reason in sorted(needed.items()):
    b=(repo/path).read_bytes()
    assert len(b)<2*1024**2
    sha=sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
    row=entries[path]
    assert row['type']=='blob' and row['mode'] in ('100644','100755')
    assert (row['sha'],row['size'])==(sha,len(b)),path
    output.append(dict(path=path,mode=row['mode'],type='blob',sha=sha,
                       sha256=sha256(b).hexdigest(),bytes=len(b),reason=sorted(reason)))
assert sum(x['bytes'] for x in output)<8*1024**2
(here/'test-fixtures.json').write_text(json.dumps(output,indent=2)+'\n')
print(f"{len(output)} verified test-fixture inputs, {sum(x['bytes'] for x in output)} bytes")
