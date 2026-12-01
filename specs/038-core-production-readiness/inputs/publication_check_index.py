"""Bind performed physical-publication checks without promoting broader requirements."""
import gzip,hashlib,io,json,re,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
sys.path[:0]=[str(R/'experiments/kernel037')]
from runner import read,guarded
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):
 p=guarded(p)
 if not p.exists():p=guarded(p.with_name(p.name+'.gz'))
 raw=read(p)
 if p.suffix=='.gz':
  with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:raw=stream.read(32*1024**2+1)
 assert len(raw)<=32*1024**2
 return raw,json.loads(raw)
def ref(name):
 p=guarded(F/name);raw=read(p);return {'path':name,'bytes':len(raw),'sha256':sha(raw)}
checks=[]
names=[]
for p in guarded(E).iterdir():
 if p.name in {'parameters.bin','compression_prover_key.bin'}:continue
 if p.name.endswith('-source-after.json'):
  n=p.name[:-len('-source-after.json')]
  if n.startswith(('publication-check-','allocation-phase19-')) or n=='canonical-031':names.append(n)
negative={'publication-check-red001':101,'publication-check-api-red002':101,'allocation-phase19-red':1}
for name in sorted(names):
 rr,r=load(E/name/'receipt.json');aa,a=load(E/(name+'-source-after.json'))
 assert r['exit_code']==negative.get(name,0) and r['stop_reason'] is None
 assert r['tree_empty'] and r['group_empty'] and not r['leftovers_killed'] and a['source_unchanged']
 out,_=load(E/(name+'-subject.json'))
 stdout=read(guarded(E/name/'stdout.txt')).decode();stderr=read(guarded(E/name/'stderr.txt')).decode()
 results=re.findall(r'test result: (\w+)\. (\d+) passed; (\d+) failed;',stdout)
 checks.append({'run':name,'receipt_sha256':sha(rr),'source_after_sha256':sha(aa),'subject_sha256':sha(out),
 'exit_code':r['exit_code'],'stop_reason':r['stop_reason'],'wall_ns':r['wall_ns'],
 'rust_passed':sum(int(v[1]) for v in results),'rust_failed':sum(int(v[2]) for v in results),
 'python_test_counts':[int(v) for v in re.findall(r'Ran (\d+) tests in ',stderr)],'native_source_manifest':a['manifest']})
assert set(negative)<=set(names)
_,quality=load(E/'current-native-quality-013.json');assert quality['canonical_gate_passed']
_,cost=load(E/'publication-check-cost-001.json')
assert cost['outcome']=='work_reduced_latency_gain_not_demonstrated' and cost['all_nontiming_files_identical'] and len(cost['exact_nontiming_files'])==420
_,sources=load(E/'publication-check-sources-001/index.json')
assert {v['run'] for v in sources['runs']}==set(names)
result={'format':'core038.checked-physical-publication.v1','source_git_parent':'880695f885db27d525dd9e8ad0be79d11b79011f',
 'checks':checks,'canonical_quality':ref('evidence/current-native-quality-013.json'),
 'source_retention':ref('evidence/publication-check-sources-001/index.json'),
 'source_body_equality':ref('evidence/publication-check-body-001.json'),
 'cost_comparison':ref('evidence/publication-check-cost-001.json'),
 'complete_pilots':ref('evidence/publication-check-pilot-001/manifest.json'),
 'separate_review_axes':ref('evidence/publication-check-review-001.md'),
 'cleanup_ledger':ref('evidence/cleanup114-manifest.json'),
 'contract':ref('contracts/publication-check-reuse.md'),'frozen_diagnostic':ref('inputs/publication-check-pilot.json'),
 'allocation':ref('inputs/allocation-phase19.json'),
 'native_result':'One complete physical-product guard per successful Journal publication in both formats; same guard and infallible application bodies, original lock scope, exact complete products and callback/error ordering.',
 'process_exit_scope':'Final seven Journal unit cases include64 abrupt exits and4 operational-error subprocesses; filesystem/device premises remain, not device power-loss certification.',
 'performance_result':'No demonstrated whole-endpoint gain: fresh original206.636/230.584ms vs candidate229.500/258.885ms p50/p95. Separately timed128-sample diagnostic cohorts; no causal regression or general SLO inference. All420 non-timing original files and actual no-append cold recovery match.',
 'failure_classification':{'publication-check-red001':'Genuine work-counter failure: original legacy Journal executes complete product guard twice.',
 'publication-check-api-red002':'Test-first missing private commit_with_publication API; compile failure.',
 'allocation-phase19-red':'Unknown phase19 selector; six controls, three failures and two errors before selector implementation.'},
 'scope':'Private structural ownership refactor with native validation. No public Backend, serializer, disk format, identities, trust or finality change. Source-body equality is not full native/compiler/library/P5 correspondence. Complete native/P1-P8/Safety, all-language comparisons, full performance/lifecycle and independent release remain required. Full goal active;10 of37 task checkboxes complete.',
 'controller_sha256':sha(read(guarded(Path(__file__)))),'whole_product_complete':False}
p=guarded(E/'publication-check-001.json');assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'checks':len(checks),'canonical_passed':True,'outcome':cost['outcome'],'whole_product_complete':False}))
