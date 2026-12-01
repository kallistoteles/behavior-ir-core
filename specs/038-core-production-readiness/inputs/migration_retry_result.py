"""Bind performed exact-original migration retry results to retained complete sources."""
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
 if len(raw)>32*1024**2:raise ValueError('RetryResultDecodeBound')
 return raw,json.loads(raw)
def result(n):
 raw,r=load(E/n/'receipt.json');assert r['tree_empty'] and r['group_empty'] and not r['leftovers_killed']
 text=read(guarded(E/n/'stdout.txt')).decode();err=read(guarded(E/n/'stderr.txt')).decode()
 g=re.findall(r'test result: (\w+)\. (\d+) passed; (\d+) failed; (\d+) ignored',text)
 return {'run':n,'receipt_sha256':sha(raw),'exit_code':r['exit_code'],'stop_reason':r['stop_reason'],
 'rust_passed':sum(int(t[1]) for t in g),'rust_failed':sum(int(t[2]) for t in g),
 'rust_ignored':sum(int(t[3]) for t in g),'reported_python_tests':[int(t) for t in re.findall(r'Ran (\d+) tests in',err)],'wall_ns':r['wall_ns']}
qraw,q=load(E/'current-native-quality-011.json');assert q['canonical_gate_passed'] and q['rust_test_failed_occurrences']==0
sraw,sources=load(E/'migration-retry-sources-001/index.json');assert len(sources['runs'])==14 and all(r['all_source_bytes_retained'] for r in sources['runs'])
checks=[result(n) for n in ['migration-retry-red001','migration-retry-red002','migration-retry-red003',
 'migration-retry-green001','migration-retry-green002','migration-retry-scoped001','migration-retry-clippy001',
 'migration-retry-inventory001','migration-retry-inventory-controls001','migration-retry-workspace-prepare001',
 'migration-retry-consumer-prepare001']]
assert [r['exit_code'] for r in checks]==[101,None,101,0,0,0,0,0,0,0,0]
assert checks[1]['stop_reason']=='ArtifactGrowthLimit' and checks[2]['rust_passed']==1 and checks[2]['rust_failed']==2
assert checks[4]['rust_passed']==4 and checks[5]['rust_passed']==78
allocation=[result(n) for n in ['allocation-phase17-red','allocation-phase17-green']]
assert allocation[0]['exit_code']==1 and allocation[1]['exit_code']==0 and allocation[1]['reported_python_tests']==[6]
x={'format':'core038.exact-migration-acceptance.v1','checks':checks,'allocation_checks':allocation,
 'current_native_quality':{'path':'evidence/current-native-quality-011.json','sha256':sha(qraw)},
 'complete_source_retention':{'path':'evidence/migration-retry-sources-001/index.json','sha256':sha(sraw)},
 'constructor_body':sources['constructor_body'],
 'counterexamples':[
  'V2 accepts a prepared operation with a changed original commit time as already accepted (red001 and separate red003 timestamp test).',
  'Legacy fails to recognize its already published migration after actual lost acknowledgement, journal reopen and a later independent writer (red003 retry test).'],
 'native_controls':[
  'Both history formats, genesis/earlier-migration parents, actual journal publication followed by lost acknowledgement, reopen, independent later writer, two exact retries and changed-time refusal.',
  'A real structurally consistent journal publication with an unrequested deposit passes actual target snapshot validation but is refused as a different complete original event in both formats.',
  'Authenticated migration with nonempty rewritten entity versions recognizes both explicit original evidence/context and existing archived-evidence retries without changing event/head or appending again.',
  'All32 original parent-interleaving schedules and complete ordinary publication-product comparisons still pass.'],
 'source_note':'Red002 never starts. Red003 separates two genuine defects. Its retry-only progress label is overbroad; green source prints the explicit changed-time-case boolean. Assertion outcomes determine acceptance. All raw failures and source variants remain exact.',
 'scope':'Exact original migration acceptance prerequisite. Shared original product construction and actual historical-parent validation, never fresh authority from a reconstructed old head. No format/identity/trust/finality change. Original migration response retention/recovery, complete native/P1-P8/Safety, full performance/lifecycle and independent release remain open.',
 'controller_sha256':sha(read(guarded(Path(__file__)))),'whole_product_complete':False}
p=guarded(E/'migration-retry-001.json');assert not p.exists();p.write_text(json.dumps(x,indent=2)+'\n')
print(json.dumps({'scoped_passes':checks[5]['rust_passed'],'local_passes':checks[4]['rust_passed'],'canonical_passes':q['rust_test_pass_occurrences'],'native_inputs':q['native_input_files_rechecked'],'whole_product_complete':False}))
