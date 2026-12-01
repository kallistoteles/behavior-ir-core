"""Bind performed migration-parent and physical delivery results to exact evidence."""
import gzip,hashlib,io,json,re,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):
 p=guarded(p)
 if not p.exists():p=guarded(p.with_name(p.name+'.gz'))
 raw=read(p)
 if p.suffix=='.gz':
  with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:raw=stream.read(32*1024**2+1)
 if len(raw)>32*1024**2:raise ValueError('MigrationResultDecodeBound')
 return raw,json.loads(raw)
def result(n):
 raw,r=load(E/n/'receipt.json');assert r['tree_empty'] and r['group_empty'] and not r['leftovers_killed']
 text=read(guarded(E/n/'stdout.txt')).decode();g=re.findall(r'test result: (\w+)\. (\d+) passed; (\d+) failed; (\d+) ignored',text)
 return {'run':n,'receipt_sha256':sha(raw),'exit_code':r['exit_code'],'stop_reason':r['stop_reason'],
 'passed':sum(int(t[1]) for t in g),'failed':sum(int(t[2]) for t in g),'ignored':sum(int(t[3]) for t in g),'wall_ns':r['wall_ns']}
qraw,q=load(E/'current-native-quality-010.json');assert q['canonical_gate_passed'] and q['rust_test_failed_occurrences']==0
sraw,sources=load(E/'migration-parent-sources-001/index.json');assert len(sources['runs'])==17 and all(r['all_source_bytes_retained'] for r in sources['runs'])
checks=[result(n) for n in ['migration-parent-red001','migration-parent-red002','migration-parent-red003','migration-parent-green001','migration-parent-green002','migration-parent-scoped001','migration-parent-clippy001','migration-parent-clippy002']]
assert [r['exit_code'] for r in checks]==[101,101,101,0,0,0,None,0]
assert checks[6]['stop_reason']=='ArtifactGrowthLimit' and checks[5]['passed']==54
common={'source_retention':{'path':'evidence/migration-parent-sources-001/index.json','sha256':sha(sraw)},
 'current_native_quality':{'path':'evidence/current-native-quality-010.json','sha256':sha(qraw)},
 'controller_sha256':sha(read(guarded(Path(__file__)))),'whole_product_complete':False}
x={**common,'format':'core038.prepared-migration-parent.v1','checks':checks,
 'counterexample':'A legacy migration prepared at position0 was accepted at position2 after a genuine second Store deposit committed position1 between the original-parent check and a fresh head recapture. Red003 is the semantic counterexample; red001/002 are distinct rejected fixtures.',
 'fix':'Carry the checked captured head and original rederived parent versions/outcome into the existing physical constructor and exact-parent CAS. Do not call fresh migrate after checking a prepared parent.',
 'schedule_count':32,'per_history_format':{'interrupted_and_rejected':4,'ordinary_complete_product_matches':12},
 'history_formats':['legacy','trusted-none'],'ordinary_comparison':'Every Committed field and complete serialized event/head equal an independent unchanged migrate route from the same genesis.',
 'scope':'Exact-parent native correctness repair. No event/history/support format, identity, trust or finality change. Migration-operation response retention/recovery, complete native/P1-P8, full performance/lifecycle and independent release remain open.'}
p=guarded(E/'migration-parent-001.json');assert not p.exists();p.write_text(json.dumps(x,indent=2)+'\n')
old=[result(n) for n in ['delivery-red','delivery-green002','diagnostic-red','diagnostic-green']];assert [r['exit_code'] for r in old]==[101,0,101,0]
new=[result(n) for n in ['public-delivery-cli001','public-delivery-consumer001']];assert [r['passed'] for r in new]==[5,3] and all(r['exit_code']==0 and r['failed']==0 and r['stop_reason'] is None for r in new)
x={**common,'format':'core038.physical-delivery.v1','original_tests_first':old,'scoped_checks':new,
 'completed_tasks':['T017','T018'],
 'cli':'Actual /dev/full write, flush, help and diagnostic failures report exit3 without panic. A complete published canonical diagnostic sidecar survives failed response delivery; successful repeat reproduces exact original response/sidecar and leaves no temporary artifact.',
 'public_session':'Immediate write failure,17-byte partial failure and final flush failure retain complete Confirmed/history/CommittedUndelivered; commit and retry_pending reject. A fresh sink receives exact original bytes with the same receipt and no second event.',
 'source_note':'The first CLI artifact variant passes; its source is retained. The final variant establishes its root cleanup guard only after exclusive directory creation and passes the complete canonical gate. Consumer fault controls exercise already-correct runtime behavior without a runtime repair.',
 'scope':'Physical delivery implementation tasks only. P6 mathematical correspondence, all original observations, migration response recovery and whole-product acceptance remain open.'}
p=guarded(E/'public-delivery-001.json');assert not p.exists();p.write_text(json.dumps(x,indent=2)+'\n')
print(json.dumps({'migration_scope_tests':checks[5]['passed'],'delivery_cli':new[0]['passed'],'public_consumer':new[1]['passed'],'canonical_rust':q['rust_test_pass_occurrences'],'completed_tasks':['T017','T018']}))
