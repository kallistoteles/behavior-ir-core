"""Fresh source-bound dispatch checking; explicit logical Arc primitive boundary."""
import hashlib,json,os,stat,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
from model_gate import tools
from nonpos_lean_probe_v2 import dependency_library_paths
sha=lambda raw:hashlib.sha256(raw).hexdigest()
load=lambda path:json.loads(read(guarded(path)))
mode,name=sys.argv[1:3];case=sys.argv[3] if len(sys.argv)==4 else 'baseline'
assert len(sys.argv) in [3,4] and mode in ['smoke','audit','proof'] and name.isalnum()
assert case in ['baseline','benign','mutant','weak-root','axiom-root']
if case in ['benign','mutant']:
    from evaluation_dispatch_variants071 import verify_extraction
    producer,subject,closure,plan=verify_extraction(case)
else:
    producer=P/'typing-extractions/dispatch071001'
    require_closed(load(F/'evidence/evaluation-dispatch071-extract001/receipt.json'),load(F/'evidence/evaluation-dispatch071-extract001-source-after.json'),{0})
    subject=load(producer/'subject.json');closure=load(producer/'body-closure.json');prior=load(producer/'result.json');plan=load(F/'inputs/evaluation-dispatch-extraction071.json')
    assert subject['config']==plan and subject['source_mode']=='production' and subject['projection'] is None
    assert prior['charon_succeeded'] and prior['aeneas_succeeded'] and closure['complete']
    assert len(closure['methods'])==1 and closure['methods'][0]['name']=='is_integer' and closure['methods'][0]['complete_actual_body']
    assert sha(read(producer/'behavior_core.llbc'))==closure['llbc_sha256']
    assert read(producer/'types.rs')==read(R/plan['owner']['path'])
for owner in [plan['owner'],plan['additional_source_owner']]:
    raw=read(R/owner['path']);assert (len(raw),sha(raw))==(owner['bytes'],owner['sha256'])
assert read(producer/'generated/Types.lean')==read(P/'typing-extractions/command058001/generated/Types.lean')
config=tools();backend=guarded(Path(load(F/'inputs/tools.json')['backend']));library=guarded(backend/'.lake/build/lib/lean');canonical=P/'dispatch071-library002/imports'
work=guarded(P/'registry-construction-checks'/name);work.mkdir(parents=True,mode=0o700,exist_ok=False)
guarded(work/'controller.py').write_bytes(read(Path(__file__)))
guarded(work/'producer-closure.json').write_text(json.dumps(closure,indent=2)+'\n')
project,compiled,imports=[guarded(work/p) for p in ['project','compiled','imports']]
for p in [project,compiled,imports]:p.mkdir()
foundations=load(F/'inputs/evaluation-dispatch-foundations071.json')
for row in foundations['foundations']:
    assert sha(read(F/row['path']))==row['sha256'], 'DispatchFoundationChanged'
manifest_raw=read(P/'dispatch071-library002/manifest.json')
assert sha(manifest_raw)==foundations['library_manifest_sha256']
require_closed(load(F/'evidence/evaluation-dispatch071-library002/receipt.json'),load(F/'evidence/evaluation-dispatch071-library002-source-after.json'),{0})
entries=json.loads(manifest_raw)['entries'];assert len(entries)==3600
for row in entries:
    relative=Path(row['path']);assert not relative.is_absolute() and '..' not in relative.parts
    assert not any(part in {'parameters.bin','compression_prover_key.bin','core.mir'} for part in relative.parts)
    source=guarded(canonical/relative);info=source.lstat();assert stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid()
    raw=read(source);assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
    target=guarded(imports/relative);target.parent.mkdir(parents=True,exist_ok=True);os.link(source,target)
models=['Core038.Numeric','Core038.ValueDomain','Core038.Sequencing','Core038.References','Core038.Relational','Core038.Expressions','Core038.CommandScalar','Core038.EvaluationDispatch','Core038.EvaluationDispatchChecks']
rows=[]
sources=[('BehaviorCore.TypesExternal',F/'model/TypingPrimitives/TypesExternal.lean'),('BehaviorCore.Types',producer/'generated/Types.lean'),('BehaviorCore.FunsExternal',F/'model/TypingPrimitives/DispatchFunsExternal.lean'),('BehaviorCore.Funs',producer/'generated/Funs.lean')]+[(m,F/'model'/(m.replace('.','/')+'.lean')) for m in models]
for module,source in sources:
    raw=read(source)
    if module=='Core038.EvaluationDispatch' and case in ['weak-root','axiom-root']:
        text=raw.decode();start=text.index('theorem integer_is_integer ');end=text.index('\ntheorem boolean_not_integer',start)
        statement=text[start+len('theorem integer_is_integer'):text.index(' := rfl',start)]
        replacement='theorem integer_is_integer : True := by trivial\n'
        if case=='axiom-root':replacement='axiom injectedDispatch'+statement+'\ntheorem integer_is_integer'+statement+' := injectedDispatch\n'
        raw=(text[:start]+replacement+text[end:]).encode()
    target=guarded(project/(module.replace('.','/')+'.lean'));target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw);rows.append(dict(module=module,bytes=len(raw),sha256=sha(raw)))
context=dict(format='core036.declared-import-context.v2',root=str(imports),entries=entries)
guarded(work/'subject.json').write_text(json.dumps(dict(mode=mode,case=case,sources=rows,producer_subject_sha256=sha(read(producer/'subject.json')),producer_closure_sha256=sha(read(work/'producer-closure.json')),application_imports=context,arc_boundary='Explicit immutable value projection, pinned Rust source body; native heap/allocation/lifetime/compiler refinement not established.',native_correspondence='unestablished',whole_product_complete=False),indent=2)+'\n')
env={**os.environ,**config['environment'],'LEAN_PATH':os.pathsep.join(map(str,[compiled,imports,*dependency_library_paths(backend)])),'LEAN_NUM_THREADS':'1','MALLOC_ARENA_MAX':'2'};env.pop('LD_PRELOAD',None)
if mode in ['proof','audit']:
    roots=load(F/'inputs/evaluation-dispatch-roots071.json');guarded(work/'roots.json').write_bytes(read(F/'inputs/evaluation-dispatch-roots071.json'))
if mode=='proof':
    # Independently regenerate every generated Lean source from the sealed IR.
    from endpoint_baseline import executable_digest
    analysis=load(F/'inputs/tools.json');tool=analysis['analysis']['aeneas']
    assert executable_digest(Path(tool['path']))==tool['sha256']
    reproduced=guarded(work/'reproduced');reproduced.mkdir()
    argv=[tool['path'],*plan['aeneas_options'],'-dest',str(reproduced),str(producer/'behavior_core.llbc')]
    child=subprocess.run(argv,cwd=R,env={**os.environ,**analysis['analysis_environment'],'TMPDIR':str(P/'tmp')},capture_output=True,timeout=180)
    for channel,raw in [('stdout',child.stdout),('stderr',child.stderr)]:guarded(work/('reproduction.'+channel+'.txt')).write_bytes(raw)
    guarded(work/'reproduction.command.json').write_text(json.dumps(dict(argv=argv,exit_code=child.returncode))+'\n');assert child.returncode==0
    fence=[]
    for filename in ['Types.lean','Funs.lean','BehaviorCore.lean','TypesExternal_Template.lean','FunsExternal_Template.lean']:
        raw=read(reproduced/filename);assert raw==read(producer/'generated'/filename);fence.append(dict(name=filename,bytes=len(raw),sha256=sha(raw)))
    guarded(work/'generated-fence.json').write_text(json.dumps(dict(files=fence,llbc_sha256=closure['llbc_sha256'],aeneas_sha256=tool['sha256'],reproduction_equal=True),indent=2)+'\n')
    from proof_check_cached_tool import check_declared_proof_v2
    guarded(project/'lakefile.toml').write_text('name = "core038_actual_dispatch"\nversion = "0.0.0"\n')
    result=check_declared_proof_v2(project=project,compiled=compiled,sdk=Path(config['sdk']),backend=backend,env=env,modules=[row['module'] for row in rows],roots=roots,expected_files={row['module']:row['sha256'] for row in rows},out=guarded(P/'tmp'/(name+'-proof-output')),kernel_mode='selected-root-literal-replay-v2',imported_context=context,replay_cache=dict(python=sys.executable,helper=str(F/'inputs/replay_tool_cache.py'),policy=str(F/'inputs/replay-tool-cache-001.json')))
    print(json.dumps(dict(status=result['status'],roots=len(roots),whole_product_complete=False)));raise SystemExit(0)
if mode=='audit':
    from proof_check_cached_tool import theorem_audit_source_v2
    guarded(project/'Audit.lean').write_text(theorem_audit_source_v2(models[-1],roots));rows.append(dict(module='Audit'))
for row in rows:
    module=row['module'];target=guarded(compiled/(module.replace('.','/')+'.olean'));target.parent.mkdir(parents=True,exist_ok=True)
    argv=[str(Path(config['sdk'])/'bin/lean'),'-j1','-s131072','-M4096','-R',str(project),'-o',str(target),str(project/(module.replace('.','/')+'.lean'))]
    child=subprocess.run(argv,cwd=project,env=env,capture_output=True,timeout=300)
    for channel,raw in [('stdout',child.stdout),('stderr',child.stderr)]:guarded(work/(module+'.'+channel+'.txt')).write_bytes(raw)
    guarded(work/(module+'.command.json')).write_text(json.dumps(dict(argv=argv,exit_code=child.returncode))+'\n')
    print(child.stdout.decode(),end='');print(child.stderr.decode(),end='',file=sys.stderr)
    if child.returncode:raise SystemExit(child.returncode)
print(json.dumps(dict(status='elaborated_only',modules=len(rows),whole_product_complete=False)))
