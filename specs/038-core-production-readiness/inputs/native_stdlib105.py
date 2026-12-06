"""One-off Lean package check for unchanged008 output; no Native/Core claim.

The generated external axiom template is retained, never activated. The package
imports the byte-identical existing101 concrete read models. Their physical
source/caller correspondence remains an explicit open condition.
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
W=P/'native-stdlib105-red002'
UP=P/'typing-extractions/sharedstr105build008'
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
from ascii_strings_green100 import library
from source_manifest import verify
H=lambda b:hashlib.sha256(b).hexdigest()
NAMES=['native_stdlib105.py','NativeStd105Red.lean','native-stdlib105-roots.json','AsciiHelpers101External.lean',
       'AsciiHelpers101Support.lean','ascii_strings_green100.py','native_command082.py',
       'admission_native081.py','admission_batch082.py','retention_io068.py']
MODULES=['BehaviorCore.Types','AsciiHelpers101External','BehaviorCore.FunsExternal',
         'BehaviorCore.Funs','BehaviorCore','AsciiHelpers101Support','NativeStd105']

def forecast():
    a=select_allocation(F,'phase78');allocation_check(a)
    p,h=select_profile(F,'core-work10g75-data3792')
    g=GateRunner37(profile_path=p,expected_sha=h,allocation_path=a);g.control_paths=(F,)
    u,f=observe(g)
    growth=dict(cache_growth=16*1024**2,temporary_growth=1024**2,
                evidence_growth=192*1024,data_growth=192*1024)
    admit(g.limits,u,f,**growth)
    return dict(usage=u,free=f,projection=growth)

def origin():
    n='sharedstr105-build008'
    rr,aa=read(E/n/'receipt.json'),read(E/(n+'-source-after.json'))
    require_closed(json.loads(rr),json.loads(aa),{0})
    raw=read(UP/'result.json');result=json.loads(raw)
    emitted=read(E/n/'stdout.txt')
    assert H(emitted)==json.loads(rr)['stdout_sha256']
    assert json.loads(emitted)['result_sha256']==H(raw)
    assert result['typed_controls_exit_code']==result['aeneas_exit_code']==0
    assert result['historical_paths_restored'] and result['original_IR_unchanged']
    refs=result['generated_files'];assert len(refs)==5
    for row in refs:assert checked_file(Path(row['path']))==row
    return dict(receipt_sha256=H(rr),after_sha256=H(aa),result_sha256=H(raw),generated=refs)

def classify_rfl_red(diagnostics,source,allowed_lines):
    errors=[line for line in diagnostics.splitlines() if b'error:' in line.lower()]
    if not errors:raise ValueError('MissingProofDiagnostic')
    selected=[]
    for line in errors:
        match=re.fullmatch(rb'(.+?\.lean):(\d+):(\d+): error: (.*)',line,re.IGNORECASE)
        if match is None:raise ValueError('UnclassifiedDiagnostic')
        file,number,_,message=match.groups()
        if file not in {str(source).encode(),source.name.encode()}:
            raise ValueError('WrongDiagnosticFile')
        if int(number) not in allowed_lines:raise ValueError('WrongProofLine')
        lowered=message.lower()
        if not all(word in lowered for word in [b'tactic',b'rfl',b'failed']):
            raise ValueError('NotRflFailure')
        selected.append(int(number))
    return sorted(set(selected))

def main():
    assert sys.argv[1:] in [['prepare'],['run']]
    binding=I/'native-stdlib105-red002-binding.json'
    if sys.argv[1]=='prepare':
        assert not guarded(P/'active-tree.json').exists()
        guarded(W).mkdir(mode=0o700,exist_ok=False)
        for n in NAMES:guarded(W/n).write_bytes(read(I/n))
        for sub in ['project/BehaviorCore','compiled/BehaviorCore']:
            guarded(W/sub).mkdir(mode=0o700,parents=True,exist_ok=True)
        catalog=json.loads(read(W/'native-stdlib105-roots.json'))
        assert H(read(W/'NativeStd105Red.lean'))==catalog['red_source_sha256']
        assert H(read(W/'AsciiHelpers101External.lean'))==catalog['existing_external_model_sha256']
        assert catalog['roots']==['NativeStd105.as_bytes_exact','NativeStd105.byte_view_exact','NativeStd105.first_model_exact','NativeStd105.boundary_exact']
        upstream=origin();context,lib=library()
        sdk=json.loads(read(L/'plan.json'))
        assert checked_file(Path(sdk['lean']['path']))==sdk['lean']
        frozen={}
        for n in ['Types.lean','Funs.lean']:
            b=read(UP/'generated'/n);target=guarded(W/'project/BehaviorCore'/n)
            target.write_bytes(b);frozen[str(target.relative_to(W))]=H(b)
        b=read(UP/'generated/BehaviorCore.lean')
        guarded(W/'project/BehaviorCore.lean').write_bytes(b);frozen['project/BehaviorCore.lean']=H(b)
        # Concrete existing model import, distinct from the original axiom template.
        external=b'module\npublic import AsciiHelpers101External\n'
        guarded(W/'project/BehaviorCore/FunsExternal.lean').write_bytes(external)
        frozen['project/BehaviorCore/FunsExternal.lean']=H(external)
        for n in ['AsciiHelpers101External','AsciiHelpers101Support']:
            b=read(W/(n+'.lean'));guarded(W/'project'/(n+'.lean')).write_bytes(b)
            frozen['project/'+n+'.lean']=H(b)
        b=read(W/'NativeStd105Red.lean');guarded(W/'project/NativeStd105.lean').write_bytes(b)
        frozen['project/NativeStd105.lean']=H(b)
        quality=json.loads(read(E/'current-native-quality-022.json'))
        verify(R,E,quality['files_manifest'])
        env=dict(sdk['environment'],LEAN_PATH=os.pathsep.join(map(str,
            [W/'compiled',L/'compiled',*sdk['external_paths']])))
        plan=dict(source_hashes={n:H(read(W/n))for n in NAMES},frozen=frozen,
            origin=upstream,library=lib,library_context_sha256=H(read(L/'library-manifest.json')),
            sdk_plan_sha256=H(read(L/'plan.json')),lean=sdk['lean'],environment=env,
            native_manifest=quality['files_manifest'],preflight=forecast(),
            expected='Compile generated definitions with unchanged existing concrete read model; correct universal boundary equality with rfl is a diagnostic RED, not a proof failure of its truth.',
            scope='Data/model equality package only; no physical span/borrow/caller/Rust-first correspondence, new Native theorem, full Core or product acceptance.',
            whole_orchestration_qualification='incomplete',whole_product_complete=False)
        guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
        guarded(binding).write_text(json.dumps(dict(plan_sha256=H(read(W/'plan.json'))))+'\n')
        sync_retained([*[W/n for n in NAMES],*[W/n for n in frozen],W/'plan.json',binding],
                      [W,W/'project',W/'project/BehaviorCore',W/'compiled',W/'compiled/BehaviorCore',I])
        print(json.dumps(dict(prepared=True,preflight=plan['preflight'])));return
    plan=json.loads(read(W/'plan.json'))
    def sources():
        assert H(read(W/'plan.json'))==json.loads(read(binding))['plan_sha256']
        for n,h in plan['source_hashes'].items():assert H(read(I/n))==H(read(W/n))==h
        for n,h in plan['frozen'].items():assert H(read(W/n))==h
        assert origin()==plan['origin']
        assert library()[1]==plan['library']
        assert H(read(L/'library-manifest.json'))==plan['library_context_sha256']
        assert H(read(L/'plan.json'))==plan['sdk_plan_sha256']
        assert checked_file(Path(plan['lean']['path']))==plan['lean']
        verify(R,E,plan['native_manifest'])
    def action():
        before=forecast();rows=[]
        report=dict(status='native_stdlib105_package_started',preflight=before,
            scope=plan['scope'],whole_orchestration_qualification='incomplete',whole_product_complete=False)
        try:
            for idx,module in enumerate(MODULES):
                name=module.replace('.','/')
                src=W/'project'/(name+'.lean')
                dest=guarded(W/'compiled'/(name+'.olean'))
                interface=guarded(W/'compiled'/(name+'.ilean'))
                args=[plan['lean']['path'],'-j1','-s131072','-M4096','-R',str(W/'project'),
                      '-o',str(dest),'-i',str(interface),str(src)]
                last=module=='NativeStd105'
                code,out,err=capture(W,'module-'+str(idx).zfill(2),args,
                    dict(plan['environment']),expected={0,1}if last else{0},timeout=300,
                    max_bytes=8*1024**2,file_limit_bytes=32*1024**2)
                rows.append(dict(module=module,exit_code=code,source_sha256=H(read(src)),
                    compiled=checked_file(dest)if dest.exists()else None))
                if last:
                    assert code==1 and b'rfl' in (out+err).lower() and b'failed' in (out+err).lower()
                    expected_lines={i+1 for i,line in enumerate(read(src).decode().splitlines()) if line.strip()=='rfl'}
                    diagnostics=out+err
                    lines=classify_rfl_red(diagnostics,src,expected_lines)
                    mutations=[b"Other.lean:1:1: error: Tactic `rfl` failed\n",
                        str(src).encode()+b":1:1: error: Tactic `rfl` failed\n",
                        b"error: unrelated package failure\n"]
                    for control,extra in enumerate(mutations):
                        changed=diagnostics+b"\n"+extra
                        path=guarded(W/('diagnostic-mutant-'+str(control)+'.txt'));path.write_bytes(changed)
                        try: classify_rfl_red(changed,src,expected_lines)
                        except ValueError: pass
                        else: raise ValueError('UnrelatedDiagnosticAccepted')
                    report.update(status='generated_package_compiles_expected_equalities_rfl_red',proof_exit=code,
                                  failed_proof_lines=lines,unrelated_diagnostic_controls=3)
        except BaseException as failure:
            report.update(status='native_stdlib105_package_failed',error=type(failure).__name__+': '+str(failure));raise
        finally:
            report['modules']=rows
            guarded(W/'result.json').write_text(json.dumps(report,indent=2)+'\n')
            sync_retained([W/'result.json'],[W])
            print(json.dumps(dict(status=report['status'],result_sha256=H(read(W/'result.json')),
                                 whole_product_complete=False)))
    run_guarded(sources,action)

if __name__=='__main__':main()
