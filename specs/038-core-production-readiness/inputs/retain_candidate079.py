"""Retain complete selected actual candidate red/green products and source frames."""
import gzip,hashlib,io,json,os,resource,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');W=P/'candidate-probe079002'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check,GateRunner37
from run import select_allocation,select_profile
from source_manifest import verify
from phase_profile_logic import require_closed
from endpoint_baseline import executable_digest
from retention_io068 import sync_retained
from guarded_storage078 import observe,admit
resource.setrlimit(resource.RLIMIT_CPU,(180,180));resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2));resource.setrlimit(resource.RLIMIT_CORE,(0,0));os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
assert not guarded(P/'active-tree.json').exists();allocation_check(select_allocation(F,'phase54'))
sha=lambda raw:hashlib.sha256(raw).hexdigest();load=lambda p:json.loads(read(p));rows=[];payloads={};closures=[]
def add(name,path):
    path=Path(path);assert not {'parameters.bin','compression_prover_key.bin','core.mir'}&set(path.parts)
    raw=read(guarded(path));digest=sha(raw);payloads.setdefault(digest,raw)
    rows.append(dict(name=name,source=str(path),bytes=len(raw),sha256=digest,payload=digest+'.payload'))
for run,codes in [('candidate079-baseline001',{1}),('candidate079-candidate002',{0})]:
    rec=load(E/run/'receipt.json');after=load(E/(run+'-source-after.json'));require_closed(rec,after,codes)
    subject_raw=read(E/(run+'-subject.json'));assert sha(subject_raw)==rec['source_subject_ref']['sha256']
    for stream in ['stdout','stderr']:assert sha(read(E/run/(stream+'.txt')))==rec[stream+'_sha256']
    closures.append(dict(run=run,exit_code=rec['exit_code'],stop_reason=rec['stop_reason'],receipt_sha256=sha(read(E/run/'receipt.json')),source_after_sha256=sha(read(E/(run+'-source-after.json')))))
# Preserve the resource-stopped attempt as failed; it is not acceptance evidence.
failed=load(E/'candidate079-candidate001/receipt.json');assert failed['stop_reason']=='DataFreeFloor' and failed['exit_code'] is None and failed['tree_empty'] and failed['group_empty']
for run in ['candidate079-baseline001','candidate079-candidate001','candidate079-candidate002']:
    for name in ['receipt.json','stdout.txt','stderr.txt','source-context/recorder.py']:add('runs/'+run+'/'+name,E/run/name)
    for suffix in ['-subject.json','-source-after.json']:add('runs/'+run+suffix,E/(run+suffix))
for name in ['subject.json','controller.py','prepare-controller.py','Cargo.toml','Cargo.lock','src/main.rs','final-driver.py','final-build-context.json']:
    add('probe/'+name,W/name)
for label in ['baseline','candidate']:
    build=load(W/(label+'-build.json'));assert executable_digest(W/(label+'.exe'))==build['binary_sha256']
    add('probe/'+label+'-build.json',W/(label+'-build.json'))
    build_label='build-baseline' if label=='baseline' else 'build-candidate-final'
    for name in [build_label+'.stdout.txt',build_label+'.stderr.txt',build_label+'.command.json','corpus-'+label+'.stdout.txt','corpus-'+label+'.stderr.txt','corpus-'+label+'.command.json']:
        add('probe/'+name,W/name)
    for mode in ['bounded','unbounded']:
        for suffix in ['.json','.stdout.txt','.stderr.txt']:add('probe/'+mode+'-'+label+suffix,W/(mode+'-'+label+suffix))
base=load(W/'bounded-baseline.json');candidate=load(W/'bounded-candidate.json')
assert base['child_exit_code']==-6 and base['allocation_abort'] and base['supervision_failure'] is None
assert candidate['child_exit_code']==0 and candidate['expected_error_returned'] and candidate['supervision_failure'] is None
assert base['address_space_bytes']==candidate['address_space_bytes']==56634368
corpus=read(W/'corpus-baseline.stdout.txt');assert corpus==read(W/'corpus-candidate.stdout.txt') and len(corpus.splitlines())==131
assert read(W/'unbounded-baseline.stdout.txt').splitlines()[-1]==read(W/'bounded-candidate.stdout.txt').splitlines()[-1]
frame=load(E/'candidate079-source-final001.json');native=frame['files_manifest'];verify(R,E,native)
for name in [native['path'],frame['baseline_native_manifest']['path'],'candidate079-source-final001.json']:add('evidence/'+name,E/name)
for i,relative in enumerate(['crates/behavior-verify/src/governance/trusted.rs','crates/behavior-verify/tests/value_normalization.rs']):
    add('native-before/'+relative,P/'candidate-source079001'/(str(i)+'-before.rs'));add('native-after/'+relative,R/relative)
for name in ['tests/fixtures/verify/purchase_fixed.json','tests/fixtures/governance/approve_request.json']:add('fixtures/'+name,R/name)
for name in ['candidate_probe079.py','candidate_probe079.rs','candidate_finish079.py','retain_candidate079.py','run_guarded078.py','guarded_storage078.py']:
    add('controllers/'+name,F/'inputs'/name)
add('controllers/executed-run.py',P/'allocation-phase54-source001/before-run.py')
assert sha(read(P/'allocation-phase54-source001/before-run.py'))==load(E/'candidate079-candidate002-subject.json')['controller_sha256']
output=io.BytesIO()
with tarfile.open(fileobj=output,mode='w:xz',preset=6) as archive:
    for digest,raw in sorted(payloads.items()):
        item=tarfile.TarInfo(digest+'.payload');item.size=len(raw);item.mode=0o644;item.mtime=0;archive.addfile(item,io.BytesIO(raw))
encoded=output.getvalue();assert len(encoded)+65536<512*1024
seen=set()
with tarfile.open(fileobj=io.BytesIO(encoded),mode='r:xz') as archive:
    for item in archive:
        assert item.isfile() and item.name not in seen;raw=archive.extractfile(item).read(32*1024**2+1)
        assert raw==payloads[item.name.removesuffix('.payload')];seen.add(item.name)
assert seen=={d+'.payload' for d in payloads}
profile,digest=select_profile(F,'data-reserve3824');gate=GateRunner37(profile_path=profile,expected_sha=digest,allocation_path=select_allocation(F,'phase54'));gate.control_paths=(F,)
usage,free=observe(gate);admit(gate.profile['limits'],usage,free,evidence_growth=512*1024,data_growth=512*1024)
root=guarded(E/'complete-candidate079');root.mkdir(mode=0o755)
manifest=dict(format='core038.complete-selected-candidate079.v1',files=rows,members=[dict(name=d+'.payload',bytes=len(raw),sha256=d) for d,raw in sorted(payloads.items())],restoration='Every archive member is its complete original bytes. Restore each named file from its payload and verify full bytes/SHA. Frozen executables remain private and are identified by their complete verified hashes in build records. This selected probe package is not whole-source proof or independent release reproduction.',whole_product_complete=False)
mraw=(json.dumps(manifest,indent=2)+'\n').encode();mgz=gzip.compress(mraw,compresslevel=1,mtime=0)
(root/'inputs.tar.xz').write_bytes(encoded);(root/'manifest.json.gz').write_bytes(mgz)
index=dict(format=manifest['format'],archive_bytes=len(encoded),archive_sha256=sha(encoded),manifest_gzip_sha256=sha(mgz),files=len(rows),members=len(payloads),whole_product_complete=False)
(root/'index.json').write_text(json.dumps(index,indent=2)+'\n')
result=dict(format='core038.candidate-conformance079.v1',native_manifest=native,baseline_native_manifest=frame['baseline_native_manifest'],closures=closures,classified_baseline_allocation_abort=base,candidate_bounded_error=candidate,exact_corpus_rows=131,complete_corpus_sha256=sha(corpus),complete_selected_inputs=index,exact_source_frame='candidate079-source-final001.json',resource_stopped_attempt_preserved=True,canonical_final_source_validation='pending',endpoint_cost='not measured',scope='Actual constructor resource regression and selected complete observation equality only. Not a complete native/serde/compiler/heap theorem, whole Core language/P1-P8/Safety proof, endpoint/SLO or independent release result.',whole_product_complete=False)
p=guarded(E/'candidate079-conformance001.json');assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n')
sync_retained([p,root/'inputs.tar.xz',root/'manifest.json.gz',root/'index.json',Path(__file__)],[root,E,F/'inputs']);verify(R,E,native)
print(json.dumps(dict(files=len(rows),members=len(payloads),archive_bytes=len(encoded),exact_corpus_rows=131,classified_memory_regression_green=True,whole_product_complete=False)))
