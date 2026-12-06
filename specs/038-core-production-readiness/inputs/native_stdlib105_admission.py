"""Fresh exact-type/axiom/default-kernel admission for four frozen model laws.

No Native physical span/borrow/caller or complete Core acceptance is claimed.
All seven source modules are compiled anew; no previous package output is an
import. The qualified ABI library remains a complete, read-only import context.
"""
import hashlib
import json
import os
import re
import sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033')
F=R/'specs/038-core-production-readiness'
I=F/'inputs'
E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039')
W=P/'native-stdlib105-admission003'
GREEN=P/'native-stdlib105-green004'
L=P/'library097-abi002'
sys.path[:0]=[str(R/'experiments/kernel037'),str(I)]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from phase_profile_logic import require_closed
from admission_native081 import checked_file
from admission_batch082 import run_guarded
from native_command082 import capture
from retention_io068 import sync_retained
from source_manifest import verify
from native_stdlib105 import origin,library,MODULES
from native_stdlib105_green import same_statements,compiled_inventory,same_compiled,SUFFIXES
H=lambda b:hashlib.sha256(b).hexdigest()
NAMES=['native_stdlib105_admission.py','NativeStd105.lean','NativeStd105Red.lean',
       'native-stdlib105-admission-roots.json','native-stdlib105-roots.json',
       'native_stdlib105.py','native_stdlib105_green.py','reused_proofs105.py',
       'reused-proofs105-derivation.json','reused_proofs091.py','replay_tool091.py',
       'model_gate.py','semantic-model-tools.json',
       'native_command082.py','admission_native081.py','admission_batch082.py','retention_io068.py']

def forecast():
    a=select_allocation(F,'phase78');allocation_check(a)
    p,h=select_profile(F,'core-work10g75-data3792')
    g=GateRunner37(profile_path=p,expected_sha=h,allocation_path=a);g.control_paths=(F,)
    u,f=observe(g)
    growth=dict(cache_growth=96*1024**2,temporary_growth=1024**2,
                evidence_growth=256*1024,data_growth=256*1024)
    admit(g.limits,u,f,**growth)
    return dict(usage=u,free=f,projection=growth)

def parent():
    name=GREEN.name;rr=read(E/name/'receipt.json');aa=read(E/(name+'-source-after.json'))
    require_closed(json.loads(rr),json.loads(aa),{0})
    stdout=read(E/name/'stdout.txt');raw=read(GREEN/'result.json');result=json.loads(raw)
    assert H(stdout)==json.loads(rr)['stdout_sha256']
    assert json.loads(stdout)['result_sha256']==H(raw)
    assert result['status']=='four_std105_equalities_elaborated' and result['proof_exit']==0
    assert [(x['module'],x['exit_code'])for x in result['modules']]==[(n,0)for n in MODULES]
    same_compiled(GREEN/'compiled',MODULES,result['modules'][-1]['complete_companions'])
    plan_raw=read(GREEN/'plan.json');plan=json.loads(plan_raw)
    assert H(plan_raw)==json.loads(read(I/'native-stdlib105-green004-binding.json'))['plan_sha256']
    for n,h in plan['source_hashes'].items():assert H(read(GREEN/n))==h
    for n,h in plan['frozen'].items():assert H(read(GREEN/n))==h
    same_statements(read(I/'NativeStd105Red.lean'),read(GREEN/'project/NativeStd105.lean'))
    return plan,dict(receipt_sha256=H(rr),after_sha256=H(aa),result_sha256=H(raw),plan_sha256=H(plan_raw))

def derivation():
    d=json.loads(read(I/'reused-proofs105-derivation.json'))
    base=read(I/d['base']);candidate=base
    assert H(base)==d['base_sha256']
    for row in d['patches']:
        a,b=row['before'].encode(),row['after'].encode()
        assert candidate.count(a)==1;candidate=candidate.replace(a,b)
    assert candidate==read(I/'reused_proofs105.py') and H(candidate)==d['candidate_sha256']
    for row in reversed(d['patches']):
        candidate=candidate.replace(row['after'].encode(),row['before'].encode())
    assert candidate==base

def generated_inventory():
    allowed={m.replace('.','/')+suffix for m in [*MODULES,'Audit']for suffix in SUFFIXES}
    actual=set()
    def walk(directory):
        with os.scandir(guarded(directory)) as entries:
            for entry in entries:
                if entry.name in {'parameters.bin','compression_prover_key.bin'}:
                    raise ValueError('ProtectedGeneratedArtifact')
                path=guarded(Path(entry.path))
                if entry.is_symlink():raise ValueError('GeneratedSymlink')
                if entry.is_dir(follow_symlinks=False):walk(path)
                elif entry.is_file(follow_symlinks=False):
                    name=str(path.relative_to(W/'compiled'))
                    if name not in allowed:raise ValueError('UnexpectedGeneratedArtifact')
                    actual.add(name)
                else:raise ValueError('GeneratedKind')
                if len(actual)>64:raise ValueError('GeneratedCount')
    walk(W/'compiled')
    return [checked_file(W/'compiled'/n)for n in sorted(actual)]

def companion_controls():
    fixture=guarded(W/'companion-fixture');fixture.mkdir(mode=0o700)
    (fixture/'BehaviorCore').mkdir(mode=0o700)
    for suffix in SUFFIXES:
        name='BehaviorCore/Types'+suffix
        guarded(fixture/name).write_bytes(read(GREEN/'compiled'/name))
    expected=compiled_inventory(fixture,['BehaviorCore.Types'])
    target=guarded(fixture/'BehaviorCore/Types.olean.private');original=read(target)
    target.write_bytes(original+b'\ncontrolled-companion-tamper105\n')
    # Demonstrate the old main-only check's blind spot on an actual mutation.
    main=next(r for r in expected if r['path'].endswith('/Types.olean'))
    assert checked_file(Path(main['path']))==main
    rejected=[]
    try:same_compiled(fixture,['BehaviorCore.Types'],expected)
    except ValueError as failure:rejected.append(str(failure))
    else:raise ValueError('TamperedCompanionAccepted')
    retained=guarded(W/'tampered-companion.private');retained.write_bytes(read(target))
    tampered=checked_file(retained)
    target.write_bytes(original)
    target.unlink()
    try:same_compiled(fixture,['BehaviorCore.Types'],expected)
    except ValueError as failure:rejected.append(str(failure))
    else:raise ValueError('MissingCompanionAccepted')
    target.write_bytes(original)
    extra=guarded(fixture/'unexpected-companion');extra.write_bytes(b'controlled-extra105\n')
    try:same_compiled(fixture,['BehaviorCore.Types'],expected)
    except ValueError as failure:rejected.append(str(failure))
    else:raise ValueError('ExtraCompanionAccepted')
    extra.unlink();same_compiled(fixture,['BehaviorCore.Types'],expected)
    return dict(rejections=rejected,tampered=tampered,original_manifest=expected,
                old_main_only_check_accepted_mutation=True,restored=True)

def main():
    assert sys.argv[1:] in [['prepare'],['run']]
    binding=I/'native-stdlib105-admission003-binding.json'
    if sys.argv[1]=='prepare':
        assert not guarded(P/'active-tree.json').exists()
        guarded(W).mkdir(mode=0o700)
        for n in NAMES:guarded(W/n).write_bytes(read(I/n))
        captured={n:H(read(W/n))for n in NAMES}
        guarded(W/'source-before.json').write_text(json.dumps(captured,indent=2)+'\n')
        sync_retained([*[W/n for n in NAMES],W/'source-before.json'],[W,P])
        from model_gate import tools
        checker_configuration=tools()
        before=forecast();par,authority=parent();context,lib=library();derivation()
        assert lib==par['library'] and origin()==par['origin']
        for sub in ['project/BehaviorCore','compiled','imports']:
            guarded(W/sub).mkdir(mode=0o700,parents=True)
        frozen={}
        for n,h in par['frozen'].items():
            data=read(GREEN/n);assert H(data)==h
            guarded(W/n).write_bytes(data);frozen[n]=h
        assert H(read(W/'NativeStd105.lean'))==frozen['project/NativeStd105.lean']
        same_statements(read(W/'NativeStd105Red.lean'),read(W/'NativeStd105.lean'))
        catalog=json.loads(read(W/'native-stdlib105-admission-roots.json'))
        assert catalog['red_source_sha256']==H(read(W/'NativeStd105Red.lean'))
        assert [x['declaration']for x in catalog['roots']]==json.loads(read(W/'native-stdlib105-roots.json'))['roots']
        for row in context['entries']:
            src=guarded(L/'compiled'/row['path']);dest=guarded(W/'imports'/row['path'])
            dest.parent.mkdir(mode=0o700,parents=True,exist_ok=True);os.link(src,dest)
        from nonpos_lean_probe_v2 import dependency_library_paths
        backend=Path(json.loads(read(I/'tools.json'))['backend'])
        sdk=Path(checker_configuration['sdk'])
        lean=checked_file(sdk/'bin/lean')
        assert lean['sha256']==next(t['sha256']for t in checker_configuration['tools']if t['path']==lean['path'])
        ext=json.loads(read(L/'plan.json'))['external_paths']
        assert list(map(str,dependency_library_paths(backend)))==ext
        env=dict(par['environment'],**checker_configuration['environment'],PATH=str(sdk/'bin'),
            LEAN_PATH=os.pathsep.join(map(str,[W/'compiled',W/'imports',*ext])))
        wrong=('module\npublic import NativeStd105\n@[expose] public section\n'
          'open Aeneas Aeneas.Std Result\n'
          'theorem wrong_boundary (s : Str) (i : Usize) :\n'
          '    native104probe.boundary s i = ok (!AsciiHelpers101.boundary s i.val) := by\n'
          '  exact NativeStd105.boundary_exact s i\n').encode()
        guarded(W/'project/WrongBoundary105.lean').write_bytes(wrong)
        replay=P/'stdmap091-proof-reused001/replay-tool.json'
        from replay_tool091 import validate
        validate(json.loads(read(replay)),sdk)
        plan=dict(source_hashes=captured,frozen=frozen,parent=authority,origin=par['origin'],
            library=lib,import_context_sha256=H(read(L/'library-manifest.json')),
            native_manifest=par['native_manifest'],lean=lean,sdk=str(sdk),backend=str(backend),
            previous_elaboration_lean=par['lean'],
            environment=env,wrong_source_sha256=H(wrong),wrong_line=7,
            replay_tool=checked_file(replay),checker_configuration=checker_configuration,preflight=before,
            scope=catalog['scope'],whole_orchestration_qualification='incomplete',whole_product_complete=False)
        guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
        guarded(binding).write_text(json.dumps(dict(plan_sha256=H(read(W/'plan.json'))))+'\n')
        sync_retained([W/'plan.json',binding,W/'project/WrongBoundary105.lean',*[W/n for n in frozen]],
            [W,W/'project',W/'project/BehaviorCore',W/'compiled',W/'imports',I])
        print(json.dumps(dict(prepared=True,preflight=before)));return
    plan=json.loads(read(W/'plan.json'))
    def sources():
        from model_gate import tools
        assert tools()==plan['checker_configuration']
        assert H(read(W/'plan.json'))==json.loads(read(binding))['plan_sha256']
        for n,h in plan['source_hashes'].items():assert H(read(W/n))==H(read(I/n))==h
        for n,h in plan['frozen'].items():assert H(read(W/n))==h
        assert H(read(W/'project/WrongBoundary105.lean'))==plan['wrong_source_sha256']
        assert parent()[1]==plan['parent'] and origin()==plan['origin'];derivation()
        assert library()[1]==plan['library']
        assert H(read(L/'library-manifest.json'))==plan['import_context_sha256']
        assert checked_file(Path(plan['lean']['path']))==plan['lean']
        assert checked_file(Path(plan['replay_tool']['path']))==plan['replay_tool']
        verify(R,E,plan['native_manifest'])
    def action():
        before=forecast();report=dict(status='std105_admission_started',preflight=before,
            scope=plan['scope'],whole_orchestration_qualification='incomplete',whole_product_complete=False)
        trace=[];current=[]
        def checkpoint(when,label):
            nonlocal current
            observed=generated_inventory()
            if when=='before':
                if observed!=current:raise ValueError('GeneratedInputsChanged')
            else:
                for ref in current:assert checked_file(Path(ref['path']))==ref
                added=[r for r in observed if r['path']not in {x['path']for x in current}]
                if label.startswith('lean-'):
                    names={m.replace('.','-'):m for m in [*MODULES,'Audit']}
                    module=names[label.removeprefix('lean-')].replace('.','/')
                    allowed={str(W/'compiled'/(module+s))for s in SUFFIXES}
                    assert added and all(r['path']in allowed for r in added)
                    assert str(W/'compiled'/(module+'.olean'))in {r['path']for r in added}
                elif observed!=current:raise ValueError('GeneratedConsumerMutation')
                current=observed
            trace.append(dict(when=when,label=label,artifacts=observed))
            guarded(W/'generated-checkpoints.json').write_text(json.dumps(trace,indent=2)+'\n')
            sync_retained([W/'generated-checkpoints.json'],[W])
        try:
            from model_gate import tools
            assert tools()==plan['checker_configuration']
            from reused_proofs105 import check_declared_proof_reused105
            context=json.loads(read(L/'library-manifest.json'));context['root']=str(W/'imports')
            expected={n:plan['frozen']['project/'+n.replace('.','/')+'.lean']for n in MODULES}
            catalog=json.loads(read(W/'native-stdlib105-admission-roots.json'))
            proof=check_declared_proof_reused105(project=W/'project',compiled=W/'compiled',
                sdk=Path(plan['sdk']),backend=Path(plan['backend']),env=dict(plan['environment']),
                modules=MODULES,roots=catalog['roots'],expected_files=expected,out=W/'check',
                kernel_mode='selected-root-literal-replay-v2',imported_context=context,
                replay_tool=json.loads(read(Path(plan['replay_tool']['path']))),generated_checkpoint=checkpoint)
            controls=companion_controls()
            checkpoint('before','wrong-boundary')
            code,out,err=capture(W,'wrong-boundary',[plan['lean']['path'],'-j1','-s131072','-M4096',
                '-R',str(W/'project'),str(W/'project/WrongBoundary105.lean')],dict(plan['environment']),
                expected={1},timeout=120,max_bytes=1024**2,file_limit_bytes=8*1024**2)
            checkpoint('after','wrong-boundary')
            errors=[line for line in out.decode().splitlines()if ': error:'in line]
            assert err==b'' and len(errors)==1
            assert re.fullmatch(re.escape(str(W/'project/WrongBoundary105.lean'))+':'+str(plan['wrong_line'])+
                r':\d+: error: (Application type mismatch|Type mismatch)(?::.*)?',errors[0])
            assert b'boundary_exact'in out and b'unknown identifier'not in out
            report.update(status='four_std105_model_equalities_kernel_checked',proof=proof,
                companion_controls=controls,wrong_boundary_exit=code,generated_artifacts=current)
        except BaseException as failure:
            report.update(status='std105_admission_failed',error=type(failure).__name__+': '+str(failure));raise
        finally:
            guarded(W/'result.json').write_text(json.dumps(report,indent=2)+'\n')
            sync_retained([W/'result.json'],[W])
            print(json.dumps(dict(status=report['status'],result_sha256=H(read(W/'result.json')),
                whole_product_complete=False)))
    run_guarded(sources,action)

if __name__=='__main__':main()
