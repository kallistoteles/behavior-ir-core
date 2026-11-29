#!/usr/bin/env python3
"""Serial supervised steps; each receipt binds an immutable source snapshot."""
import hashlib
import json
import os
from pathlib import Path
import sys
sys.dont_write_bytecode = True
from runner import GateRunner37, R, F, P, guarded, read

def write_once(path, data):
    path = guarded(path); path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f: f.write(data)

def main():
    mode, name = sys.argv[1:3]
    variant=sys.argv[3] if mode=='native' and len(sys.argv)>3 else 'baseline'
    controls=json.loads(read(F/'inputs/control-contract.json')) if variant!='baseline' else None
    if not name.replace('-', '').isalnum(): raise ValueError('StepName')
    tools = json.loads(read(F/'inputs/tools.json'))
    base = P/'steps'/name
    base.mkdir(parents=True, exist_ok=False)
    rows=[]
    source = R/'experiments/kernel037'
    for path in sorted(source.rglob('*')):
        guarded(path)
        if not path.is_file() or '__pycache__' in path.parts: continue
        data=read(path); rel=path.relative_to(source)
        if variant!='baseline' and str(rel)=='src/lib.rs':
            if hashlib.sha256(data).hexdigest()!=controls['baseline_source_sha256']: raise ValueError('ControlBaselineIdentity')
            case=next(c for c in controls['native_cases'] if c['id']==variant)
            if case['kind']=='append-comment': data+=case['new'].encode()
            else:
                if data.count(case['old'].encode())!=1: raise ValueError('ControlMatchCount')
                data=data.replace(case['old'].encode(),case['new'].encode())
        write_once(base/'source'/rel,data)
        rows.append({'path':str(rel),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
    subject=F/'evidence'/f'{name}-source.json'
    write_once(subject,json.dumps({'format':'core037.source.v1','source_root':str(base/'source'),'variant':variant,'canonical_gate_sha256':hashlib.sha256(read(F/'inputs/canonical-gate.json')).hexdigest() if mode=='canonical' else None,'control_contract_sha256':hashlib.sha256(read(F/'inputs/control-contract.json')).hexdigest() if controls else None,'files':rows},sort_keys=True).encode()+b'\n')
    data=read(subject)
    ref={'root_id':'repository','path':str(subject.relative_to(R)),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
    env=dict(os.environ)
    for k in ['RUSTC_WRAPPER','RUSTC_WORKSPACE_WRAPPER','LD_PRELOAD','RUSTUP_TOOLCHAIN']: env.pop(k,None)
    env.update(tools['analysis_environment'])
    env.update({'CARGO_HOME':str(P/'cargo-home'),'CARGO_TARGET_DIR':str(P/'target'),'CHARON_CACHE_DIR':str(P/'charon-cache'),'TMPDIR':str(P/'tmp'),'PYTHONDONTWRITEBYTECODE':'1'})
    native=tools['native']; analysis=tools['analysis']
    if mode in ('native','fmt','clippy','canonical'):
        env.update({'RUSTC':native['rustc']['path'],'PATH':str(Path(native['rustc']['path']).parent)+':'+env['PATH']})
        cargo=native['cargo']['path']; manifest=str(base/'source/Cargo.toml')
        if mode=='native': argv=[cargo,'test','--offline','--manifest-path',manifest,'--','--test-threads=1']
        elif mode=='fmt': argv=[native['rustfmt']['path'],'--edition','2024','--check',str(base/'source/src/lib.rs'),str(base/'source/tests/contract.rs')]
        elif mode=='canonical':
            config=json.loads(read(F/'inputs/canonical-gate.json'))
            for key in ['bash','script','coreutils']:
                if hashlib.sha256(read(config[key]['path'])).hexdigest()!=config[key]['sha256']: raise ValueError('CanonicalInputChanged')
            env['PATH'] += ':'+config['path_extra']
            argv=[config['bash']['path'],config['script']['path']]
        else: argv=[cargo,'clippy','--offline','--manifest-path',manifest,'--all-targets','--','-D','warnings']
    elif mode=='extract':
        env['RUSTC']=analysis['rustc']['path']
        argv=[analysis['charon']['path'],'rustc','--preset','aeneas','--sysroot','default','--dest-file',str(base/'kernel.llbc'),'--','--crate-type=lib','--edition=2024','--crate-name=core037_kernel',str(base/'source/src/lib.rs')]
    elif mode=='translate':
        previous=sys.argv[3]
        (base/'generated').mkdir()
        argv=[analysis['aeneas']['path'],'-backend','lean','-dest',str(base/'generated'),str(P/'steps'/previous/'kernel.llbc')]
    elif mode=='smoke': argv=[native['python']['path'],'-B','-c','print("owned 037 supervised smoke")']
    elif mode=='lean':
        env.update(tools['lean_environment'])
        from nonpos_lean_probe_v2 import dependency_library_paths
        backend=Path(tools['backend'])
        env['LEAN_PATH']=os.pathsep.join(map(str,[P/'compiled',backend/'.lake/build/lib/lean',*dependency_library_paths(backend)]))
        (P/'compiled').mkdir(exist_ok=True)
        module=sys.argv[3]
        project=P/'lean-project'
        project.mkdir(exist_ok=True)
        # Files are explicitly copied from the source snapshot or generated input by caller before this step.
        target=project/module
        out=P/'compiled'/Path(module).with_suffix('.olean');out.parent.mkdir(parents=True,exist_ok=True)
        argv=[tools['lean']['lean']['path'],'-j1','-s131072','-M4096','-R',str(project),'-o',str(out),str(target)]
        os.chdir(tools['backend'])
    else: raise ValueError('Mode')
    result=GateRunner37().run(argv,F/'evidence'/name,env=env,wall_seconds=300,lean=(mode=='lean'),source_subject_ref=ref,stack_mib=128)
    print(json.dumps({k:result.get(k) for k in ['record_id','exit_code','stop_reason','outcome','tree_closed','reason']}))
if __name__=='__main__':main()
