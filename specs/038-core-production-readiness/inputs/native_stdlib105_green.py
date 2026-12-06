"""Attempt unchanged frozen105 statements against the compiled concrete package.

A failed proof attempt remains failed. Successful elaboration is not fresh
kernel replay, actual physical/Rust-first correspondence or Core acceptance.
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
RED=P/'native-stdlib105-red002'
W=P/'native-stdlib105-green004'
sys.path[:0]=[str(R/'experiments/kernel037'),str(I)]
from runner import read,guarded
from phase_profile_logic import require_closed
from native_command082 import capture
from admission_native081 import checked_file
from admission_batch082 import run_guarded
from retention_io068 import sync_retained
from source_manifest import verify
from native_stdlib105 import forecast,origin,library,L,MODULES
H=lambda b:hashlib.sha256(b).hexdigest()
NAMES=['native_stdlib105_green.py','native_stdlib105.py','NativeStd105.lean',
       'NativeStd105Red.lean','native-stdlib105-roots.json','native_command082.py',
       'admission_native081.py','admission_batch082.py','retention_io068.py']
SUFFIXES=['.olean','.olean.private','.olean.server','.ir','.ir.sig','.ilean']

def compiled_inventory(root,modules):
    expected={module.replace('.','/')+suffix for module in modules for suffix in SUFFIXES}
    actual=set()
    def walk(directory):
        with os.scandir(guarded(directory)) as entries:
            for entry in entries:
                # Reject protected names before any metadata operation.
                if entry.name in {'parameters.bin','compression_prover_key.bin'}:
                    raise ValueError('Std105ProtectedCompanion')
                path=guarded(Path(entry.path))
                if entry.is_symlink():raise ValueError('Std105CompanionSymlink')
                if entry.is_dir(follow_symlinks=False):walk(path)
                elif entry.is_file(follow_symlinks=False):actual.add(str(path.relative_to(root)))
                else:raise ValueError('Std105CompanionKind')
                if len(actual)>64:raise ValueError('Std105CompanionCount')
    walk(root)
    if actual!=expected:raise ValueError('Std105CompanionInventory')
    return [checked_file(root/name) for name in sorted(expected)]

def same_compiled(root,modules,expected):
    if compiled_inventory(root,modules)!=expected:raise ValueError('Std105CompanionChanged')

def same_statements(red,green):
    a=re.split(br'(?m)^theorem ',red);b=re.split(br'(?m)^theorem ',green)
    if len(a)!=len(b) or len(a)!=5 or a[0]!=b[0]:raise ValueError('Std105StatementPrefix')
    for x,y in zip(a[1:],b[1:],strict=True):
        sx,proof=x.split(b' := by\n',1);sy,_=y.split(b' := by\n',1)
        if sx!=sy or not proof.startswith(b'  rfl'):raise ValueError('Std105StatementChanged')
    if not green.endswith(b'end NativeStd105\n'):raise ValueError('Std105NamespaceSuffix')

def red_context():
    n=RED.name;rr,aa=read(E/n/'receipt.json'),read(E/(n+'-source-after.json'))
    require_closed(json.loads(rr),json.loads(aa),{0})
    stdout=read(E/n/'stdout.txt');raw=read(RED/'result.json');result=json.loads(raw)
    assert H(stdout)==json.loads(rr)['stdout_sha256']
    assert json.loads(stdout)['result_sha256']==H(raw)
    assert result['status']=='generated_package_compiles_expected_equalities_rfl_red'
    assert result['proof_exit']==1 and result['unrelated_diagnostic_controls']==3
    assert result['failed_proof_lines']==[22,28]
    plan_raw=read(RED/'plan.json');plan=json.loads(plan_raw)
    assert H(plan_raw)==json.loads(read(I/'native-stdlib105-red002-binding.json'))['plan_sha256']
    for n,h in plan['frozen'].items():assert H(read(RED/n))==h
    assert len(result['modules'])==7
    for row in result['modules'][:-1]:
        assert row['exit_code']==0 and checked_file(Path(row['compiled']['path']))==row['compiled']
    return plan,dict(receipt_sha256=H(rr),after_sha256=H(aa),result_sha256=H(raw),plan_sha256=H(plan_raw))

def main():
    assert sys.argv[1:] in [['prepare'],['run']]
    binding=I/'native-stdlib105-green004-binding.json'
    if sys.argv[1]=='prepare':
        assert not guarded(P/'active-tree.json').exists()
        guarded(W).mkdir(mode=0o700,exist_ok=False)
        for n in NAMES:guarded(W/n).write_bytes(read(I/n))
        captured={n:H(read(W/n))for n in NAMES}
        guarded(W/'source-before.json').write_text(json.dumps(captured,indent=2)+'\n')
        sync_retained([*[W/n for n in NAMES],W/'source-before.json'],[W,P])
        for n in ['project/BehaviorCore','compiled/BehaviorCore']:
            guarded(W/n).mkdir(mode=0o700,parents=True)
        frozen=read(W/'NativeStd105Red.lean');candidate=read(W/'NativeStd105.lean')
        same_statements(frozen,candidate)
        assert H(frozen)==json.loads(read(W/'native-stdlib105-roots.json'))['red_source_sha256']
        guarded(W/'project/NativeStd105.lean').write_bytes(candidate)
        parent,authority=red_context();context,lib=library()
        assert lib==parent['library'] and origin()==parent['origin']
        frozen={'project/NativeStd105.lean':H(candidate)}
        for n,h in parent['frozen'].items():
            if n=='project/NativeStd105.lean':continue
            data=read(RED/n);assert H(data)==h
            guarded(W/n).write_bytes(data);frozen[n]=h
        env=dict(parent['environment'],LEAN_PATH=os.pathsep.join(map(str,
            [W/'compiled',L/'compiled',*json.loads(read(L/'plan.json'))['external_paths']])))
        plan=dict(source_hashes=captured,
            frozen=frozen,
            red_authority=authority,origin=parent['origin'],library=lib,
            lean=parent['lean'],environment=env,native_manifest=parent['native_manifest'],
            proof_sha256=H(candidate),preflight=forecast(),
            scope='Fresh seven-module compilation, complete six-kind companion inventory before/after each consumer. No RED compiled inputs. Unchanged four data/model statements and concrete unchanged101 first model. Physical/native first/borrow/caller, fresh expected-type/axiom/kernel checks and full Core remain open.',
            whole_orchestration_qualification='incomplete',whole_product_complete=False)
        guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
        guarded(binding).write_text(json.dumps(dict(plan_sha256=H(read(W/'plan.json'))))+'\n')
        sync_retained([*[W/n for n in NAMES],*[W/n for n in frozen],W/'plan.json',binding],
                      [W,W/'project',W/'project/BehaviorCore',W/'compiled',W/'compiled/BehaviorCore',I]);print(json.dumps(dict(prepared=True,preflight=plan['preflight'])));return
    plan=json.loads(read(W/'plan.json'))
    def sources():
        assert H(read(W/'plan.json'))==json.loads(read(binding))['plan_sha256']
        for n,h in plan['source_hashes'].items():assert H(read(I/n))==H(read(W/n))==h
        for n,h in plan['frozen'].items():assert H(read(W/n))==h
        assert H(read(W/'project/NativeStd105.lean'))==plan['proof_sha256']
        same_statements(read(W/'NativeStd105Red.lean'),read(W/'project/NativeStd105.lean'))
        assert red_context()[1]==plan['red_authority'] and origin()==plan['origin']
        assert library()[1]==plan['library'] and checked_file(Path(plan['lean']['path']))==plan['lean']
        verify(R,E,plan['native_manifest'])
    def action():
        before=forecast();report=dict(status='std105_proof_attempt_started',preflight=before,
            scope=plan['scope'],whole_orchestration_qualification='incomplete',whole_product_complete=False)
        completed=[];inventory=[];rows=[]
        try:
            for module in MODULES:
                same_compiled(W/'compiled',completed,inventory)
                for n,h in plan['frozen'].items():assert H(read(W/n))==h
                name=module.replace('.','/');last=module=='NativeStd105'
                args=[plan['lean']['path'],'-j1','-s131072','-M4096','-R',str(W/'project'),
                      '-o',str(W/'compiled'/(name+'.olean')),'-i',str(W/'compiled'/(name+'.ilean')),
                      str(W/'project'/(name+'.lean'))]
                code,out,err=capture(W,'proof'if last else'module-'+name.replace('/','-'),args,
                    dict(plan['environment']),expected={0,1}if last else{0},timeout=600,
                    max_bytes=8*1024**2,file_limit_bytes=32*1024**2)
                for ref in inventory:assert checked_file(Path(ref['path']))==ref
                if code==0:
                    completed.append(module);inventory=compiled_inventory(W/'compiled',completed)
                else:same_compiled(W/'compiled',completed,inventory)
                rows.append(dict(module=module,exit_code=code,complete_companions=inventory))
                report['modules']=rows
                if last:
                    report.update(proof_exit=code,status='four_std105_equalities_elaborated'if code==0 else'std105_proof_attempt_failed')
                    if code==0:report['compiled']=checked_file(W/'compiled/NativeStd105.olean')
                if code:raise SystemExit(1)
        except BaseException as failure:
            report.update(status='std105_proof_attempt_failed',error=type(failure).__name__+': '+str(failure))
            raise
        finally:
            guarded(W/'result.json').write_text(json.dumps(report,indent=2)+'\n')
            sync_retained([W/'result.json'],[W])
            print(json.dumps(dict(status=report['status'],result_sha256=H(read(W/'result.json')),
                                 whole_product_complete=False)))
    run_guarded(sources,action)

if __name__=='__main__':main()
