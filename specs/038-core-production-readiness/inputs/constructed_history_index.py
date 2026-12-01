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
  if n.startswith(('constructed-history-','commit-syscall-diagnosis')) or n=='canonical-032':names.append(n)
negative={'constructed-history-red001':101,'constructed-history-red002':101,'constructed-history-red003':101,'commit-syscall-diagnosis001':1}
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
_,quality=load(E/'current-native-quality-014.json');assert quality['canonical_gate_passed']
_,cost=load(E/'constructed-history-cost-001.json')
assert cost['outcome']=='observed_diagnostic_latency_reduction' and cost['all_nontiming_files_identical'] and len(cost['exact_nontiming_files'])==420
plan_raw,plan=load(F/'inputs/constructed-history-pilot.json')
assert cost['plan_sha256']==sha(plan_raw)==cost['baseline_reused_build']['provenance']['plan_sha256']
projects=[]
for name in [plan['baseline_project'],plan['candidate_project']]:
 root=Path('/var/tmp/behavior-ir-core036-v2/w039/endpoint-projects')/name
 sr,subject=load(root/'subject.json');cr,cell=load(root/'cell-n256-h8.result.json');rr,restart=load(root/'restart-n256-h8.result.json');br,build=load(root/'build-result.json');cmdr,command=load(root/'cell-n256-h8.command.json')
 native=cell['native_result']
 assert all(native[k]==plan[p] for k,p in [('population','population'),('initial_history','history'),('warmup','warmup'),('sample_count','samples')])
 assert command['exit_code']==0 and command['argv']==[str(root/'endpoint.exe'),'run',cell['root'],str(plan['population']),str(plan['history']),str(plan['warmup']),str(plan['samples'])]
 assert build['subject_sha256']==sha(sr) and cell['binary_sha256']==restart['binary_sha256']==build['binary_sha256']
 projects.append({'project':name,'subject_sha256':sha(sr),'cell_sha256':sha(cr),'restart_sha256':sha(rr),'build_sha256':sha(br),'command_sha256':sha(cmdr),'subject':subject})
assert all(projects[0]['subject'][k]==projects[1]['subject'][k] for k in ['native_tools','hardware','release_environment','sources','plan_sha256'])
_,sources=load(E/'constructed-history-sources-001/index.json')
assert {v['run'] for v in sources['runs']}==set(names)
result={'format':'core038.constructed-history-hash-reuse.v1','source_git_parent':'4cf5bd16350f9c28b1c3e01dd83cc9f9c25837fb',
 'checks':checks,'frozen_metadata_binding':projects,'syscall_diagnostic':ref('evidence/commit-syscall-diagnosis-001.json'),'canonical_quality':ref('evidence/current-native-quality-014.json'),
 'source_retention':ref('evidence/constructed-history-sources-001/index.json'),
 'source_body_equality':ref('evidence/constructed-history-source-001.json'),
 'cost_comparison':ref('evidence/constructed-history-cost-001.json'),
 'complete_pilots':ref('evidence/constructed-history-pilot-001/manifest.json'),
 'separate_review_axes':ref('evidence/constructed-history-review-001.md'),
 'cleanup_ledger':ref('evidence/cleanup115-manifest.json'),
 'contract':ref('contracts/constructed-history-hash.md'),'frozen_diagnostic':ref('inputs/constructed-history-pilot.json'),
 'allocation':ref('inputs/allocation-phase19.json'),
 'native_result':'Zero repeated document hashes instead of one legacy/three v2 in the first fresh post-commit identity at three positions. One initial action-record digest uses the existing bounded successful full-record memo; exact Store source frame, fresh backend reads, error order, authority, publication and memo bodies otherwise unchanged.',
 'process_exit_scope':'Final seven Journal unit cases include64 abrupt exits and4 operational-error subprocesses; filesystem/device premises remain, not device power-loss certification.',
 'performance_result':'Observed diagnostic reduction: fresh baseline218.257/241.428ms vs candidate190.184/223.361ms p50/p95. Separately timed128-sample cohorts; no causal gain/regression or general SLO inference, and100ms remains unmet. Baseline explicitly reuses the exact closed published036 executable; candidate is freshly built from changed native source. All420 non-timing original files and actual no-append cold recovery match.',
 'failure_classification':{'constructed-history-red001':'Test compile failure: missing fully qualified EvidencePolicyV2 name; not semantic evidence.',
 'constructed-history-red002':'Genuine repeated-work failure at the first legacy post-commit identity: one repeated hash.',
 'constructed-history-red003':'Genuine repeated-work failure covering both formats at three positions: one legacy/three v2 repeated hashes each.',
 'commit-syscall-diagnosis001':'Prelaunch path qualification failure on the tracer symlink; no measurement produced.'},
 'scope':'Reuse of a successfully computed pure action-event digest through the existing complete-record memo, with native work/read/original/restart controls. No public API, serializer, disk format, identities, trust or finality change. Exact Store source frame is not full native/compiler/library/heap/P1-P8 correspondence. Whole-cohort syscall profiling is not commit attribution. Complete native/P1-P8/Safety, all-language comparisons, full performance/lifecycle and independent release remain required. Full goal active;10 of37 task checkboxes complete.',
 'controller_sha256':sha(read(guarded(Path(__file__)))),'whole_product_complete':False}
p=guarded(E/'constructed-history-001.json');assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'checks':len(checks),'canonical_passed':True,'outcome':cost['outcome'],'whole_product_complete':False}))
