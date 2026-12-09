"""Path-asserted native endpoint comparison on read-only-host tmpfs."""
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import time

R=Path('/data/repos/behavior-ir-core-033')
F=R/'specs/038-core-production-readiness'
E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import footprints,observe,admit
from admission_native081 import checked_file,checked_tool
from source_manifest import verify

MIB=1024**2
root=4*1024**3
planned=40*MIB
assert not guarded(P/'active-tree.json').exists()
allocation=select_allocation(F, sys.argv[1] if len(sys.argv)>1 else 'phase111')
p,d=select_profile(F,'core-work10g75-root6g-data3792-active')
g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=allocation)
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
for kind,bound in [(resource.RLIMIT_AS,8*1024**3),(resource.RLIMIT_CPU,420),
                   (resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,32*MIB)]:
    resource.setrlimit(kind,(bound,bound))
known=('129-typed','129-typed-checked','129-typed-resumed','129-endpoint-checked','130-replay','131-commit',
       '132-content','132-content-retry','133-recovery','134-journal-fault','136-codec-red','136-codec-green','137-recovery','138-recovery')
roots=[Path('/dev/shm')/f'behavior-core{n}-{os.getuid()}' for n in known]
roots += [Path('/dev/shm')/n for n in ('core038-transition138-first','core038-transition138-source','core038-transition138-check',
    'core038-transition139-handoff','core038-transition139-handoff-retry','core038-transition139-integration',
    'core038-transition139-tests','core038-transition139-tests-retry','core038-transition139-tests-scoped',
    'core038-transition140-inputs','core038-transition140-inputs-retry','core038-transition140-comparison',
    'core038-transition140-comparison-retry','core038-endpoint141-inputs','core038-endpoint141-custody')]
usage,free=observe(g)
charged={**usage,'temporary':usage['temporary']+sum(footprints({r.name:r for r in roots if guarded(r).exists()}).values())}
admit({**g.limits,'root_admission_bytes':root},charged,free,temporary_growth=planned,evidence_growth=4096,data_growth=4096)
work=guarded(Path('/dev/shm/core038-endpoint141'))
work.mkdir(mode=0o700)
scratch=work/'scratch'
scratch.mkdir()
old_build=E/'recovery133/result.json'
type_path=Path('/dev/shm/core038-transition139-handoff-retry/result.json')
store_path=Path('/dev/shm/core038-transition139-integration/result.json')
retirement_path=Path('/dev/shm/core038-endpoint141-custody/result.json')
old,typed,linked,retired=[json.loads(read(path)) for path in (old_build,type_path,store_path,retirement_path)]
assert typed['status']==linked['status']=='passed'
assert all(x['group_empty'] and x['exit_code']==0 and x['stop_reason'] is None
           for report in (old,typed,linked) for x in report['commands'].values())
assert retired['retired_bytes']==31854616
manifest=old['native_source_manifest']
assert manifest==typed['native_source_manifest']
native=verify(R,E,manifest)
assert len(native)==1631
staged={}
inputs={}
bindings={}
artifacts={name:typed['bindings'][name] for name in ('behavior_core','behavior_verify')}
artifacts['behavior_store']=linked['compiled_library']
assert all(checked_file(Path(x['path']),32*MIB)==x for x in artifacts.values())
old_root=Path(old['staged']['endpoint/src/main.rs']['path']).parents[3]
assert old_root==Path('/dev/shm')/f'behavior-core133-recovery-{os.getuid()}'
endpoint=work/'src'
models=work/'model-source'
model_prefix=Path(old['commands']['build-behavior_models']['argv'][4]).parents[3]
assert model_prefix.is_relative_to(R) and model_prefix.name=='8c0849f'
engine_source=old_root/'sources/crates/behavior-engine/src/lib.rs'
profile_tools=json.loads(read(F/'inputs/tools.json'))['native']
compiler=checked_tool(profile_tools['rustc'])
linker=checked_tool(profile_tools['cc'])
prior=[checked_file(path,MIB) for path in (old_build,type_path,store_path,retirement_path)]
deps=P/'target/release/deps'
sandbox=[typed['bwrap']['path'],'--unshare-all','--die-with-parent','--new-session','--clearenv',
         '--dev','/dev','--proc','/proc','--ro-bind','/nix/store','/nix/store']
for path in (deps,old_root,type_path.parent,store_path.parent):
    sandbox.extend(('--ro-bind',str(path),str(path)))
sandbox.extend(('--bind',str(work),str(work),'--chdir',str(work),'--setenv','TMPDIR',str(scratch),
                '--setenv','TZ','UTC'))
receipt=dict(format='core038.endpoint141-composed.v1',profile_sha256=d,source_manifest=manifest,
             bounds=dict(root=root,temporary=planned,charged=charged,free=free),prior=prior,
             controller=checked_file(Path(__file__),MIB),compiler=compiler,linker=linker,
             commands={}, whole_product_complete=False)
with (work/'prospective.json').open('x') as out:
    json.dump(receipt,out,indent=2)
    out.flush()
    os.fsync(out.fileno())
print('endpoint diagnostic admitted',free,charged['temporary'],flush=True)
peak=0

def watch():
    global peak
    allocation_check(allocation)
    peak=max(peak,footprints({'work':work})['work'])
    if peak>planned-3*MIB:
        raise ValueError(f'TmpfsStopMargin:{peak}')
    for path, floor in ((P,root),(R,g.limits['data_stop_bytes']),(work,64*MIB)):
        x=os.statvfs(path)
        if x.f_bavail*x.f_frsize<floor:
            raise ValueError('PhysicalFreeFloor')
    line=next(x for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:'))
    if int(line.split()[1])*1024<g.limits['host_available_stop_bytes']:
        raise ValueError('HostMemoryFloor')

def execute(label,args,env=None):
    cmd=sandbox.copy()
    for k,v in (env or {}).items():
        cmd.extend(('--setenv',k,v))
    cmd+=['--',*args]
    stdout,stderr=work/(label+'.stdout'),work/(label+'.stderr')
    start=time.monotonic()
    stop=None
    with stdout.open('xb') as out,stderr.open('xb') as err:
        proc=subprocess.Popen(cmd,stdout=out,stderr=err,stdin=subprocess.DEVNULL,start_new_session=True)
        while proc.poll() is None:
            try:
                watch()
                if time.monotonic()-start>200:
                    raise ValueError('ChildDeadline')
            except BaseException as ex:
                stop=f'{type(ex).__name__}:{ex}'
                try:
                    os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError:
                    pass
                break
            time.sleep(.2)
        code=proc.wait(timeout=5)
    try:
        os.killpg(proc.pid,0)
    except ProcessLookupError:
        closed=True
    else:
        os.killpg(proc.pid,signal.SIGKILL)
        closed=False
    receipt['commands'][label]=dict(argv=cmd,exit_code=code,group_empty=closed,stop_reason=stop,
                                    stdout=checked_file(stdout,MIB),stderr=checked_file(stderr,MIB))
    print(label,code,stop,peak,flush=True)
    if stop or code:
        print(read(stderr)[-4700:].decode(errors='replace'),flush=True)
    assert code==0 and closed and not stop
    watch()
    return stdout

def exact_replace(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new,1)

def capture(text):
    text=exact_replace(text,'use serde::Serialize;','use serde::Serialize;\nuse behavior_store::store::HashedTransition;')
    text=exact_replace(text,'use std::{cell::RefCell, rc::Rc, sync::Arc};','use std::{cell::{Cell, RefCell}, rc::Rc, sync::Arc};')
    text=exact_replace(text,'pub struct Capture<B> { inner: B, pub last: Handle }',
                       'pub struct Capture<B> { inner: B, pub last: Handle, handoff: bool, pub forwarded: Rc<Cell<u64>> }')
    text=exact_replace(text,'Self { inner, last: Rc::new(RefCell::new(None)) }',
                       'Self { inner, last: Rc::new(RefCell::new(None)), handoff:false, forwarded:Rc::new(Cell::new(0)) }')
    text=exact_replace(text,'impl<B: Backend> Backend for Capture<B> {', '''impl<B> Capture<B> {
    pub fn with_handoff(inner: B, handoff: bool) -> Self {
        Self { handoff, ..Self::new(inner) }
    }
}
impl<B: Backend> Backend for Capture<B> {''')
    before='''        let captured=CommitCall{expected_last_record:e.into(),versions:v.to_vec(),removals:r.to_vec(),ref_changes:f.to_vec(),record:t.clone(),new_head:h.clone()};'''
    assert text.count(before)==1
    old='''}
impl<B:RecoveryBackend> RecoveryBackend for Capture<B>{'''
    return exact_replace(text,old,'''    fn commit_hashed(&mut self,e:&str,v:&[EntityVersion],r:&[EntityKey],f:&[RefChange],t:&HashedTransition,h:&Head)->Result<CasOutcome,BackendError>{
        if !self.handoff { return self.commit(e,v,r,f,t.record(),h); }
        let captured=CommitCall{expected_last_record:e.into(),versions:v.to_vec(),removals:r.to_vec(),ref_changes:f.to_vec(),record:t.record().clone(),new_head:h.clone()};
        let outcome=self.inner.commit_hashed(e,v,r,f,t,h)?;
        if outcome==CasOutcome::Applied {
            *self.last.borrow_mut()=Some(captured);
            self.forwarded.set(self.forwarded.get()+1);
        }
        Ok(outcome)
    }
}
impl<B:RecoveryBackend> RecoveryBackend for Capture<B>{''')

def main_source(text):
    marker='    let t=Instant::now();let mut actual=Store::create(Capture::new(JournalBackend::open(&journal)?),&m,g)?;let creation_ns=ns(t);'
    text=exact_replace(text,marker,'''    let handoff=match std::env::var("CORE141_PATH")?.as_str(){
        "raw"=>false, "handoff"=>true, _=>return Err("unknown CORE141_PATH".into())
    };
    let t=Instant::now();let mut actual=Store::create(Capture::with_handoff(JournalBackend::open(&journal)?,handoff),&m,g)?;let creation_ns=ns(t);
    let forwarded=actual.backend().forwarded.clone();''')
    anchor='        assert_eq!(session.status(),SessionStatus::Ready);'
    assert text.count(anchor)==1
    text=exact_replace(text,anchor,'        assert_eq!(forwarded.get(),if handoff {confirmed.history.position} else {0});\n'+anchor)
    anchor='    drop(session);let t=Instant::now();'
    return exact_replace(text,anchor,'    println!("forwarded_transition_count={}",forwarded.get());\n'+anchor)

def stage(path,target,edit=None):
    path,target=guarded(path),guarded(target)
    prior=checked_file(path,4*MIB)
    raw=read(path)
    target.parent.mkdir(parents=True,exist_ok=True)
    if edit:
        raw=edit(raw.decode()).encode()
    with target.open('xb') as out:
        out.write(raw)
    inputs[str(path)]=prior
    staged[str(target.relative_to(work))]=checked_file(target,4*MIB)

def build(name,src,env=None):
    args=old['commands']['build-'+name]['argv'].copy()
    assert args[0]==compiler['path'] and args[1:3]==['--crate-name',name]
    index,=(i for i,x in enumerate(args) if x.endswith(('/src/lib.rs','/src/main.rs')))
    args[index]=str(src)
    output=work/('endpoint' if name=='candidate_endpoint079' else 'lib'+name+'.rlib')
    args[args.index('-o')+1]=str(output)
    for i,x in enumerate(args):
        if x=='--extern':
            label,path=args[i+1].split('=',1)
            if label in artifacts:
                ref=artifacts[label]
            else:
                assert Path(path).parent==deps
                ref=old['dependency_inputs'][path]
            assert checked_file(Path(ref['path']),32*MIB)==ref
            bindings[ref['path']]=ref
            args[i+1]=f'{label}={ref["path"]}'
        elif x.startswith('-Cmetadata=recovery133_'):
            args[i]=x.replace('recovery133_','endpoint141_',1)
        elif x==f'-Ldependency={old_root}':
            args[i]=f'-Ldependency={work}'
    args+=['-Ldependency='+str(type_path.parent),'-Ldependency='+str(store_path.parent)]
    if name=='candidate_endpoint079':
        args+=['--extern','behavior_store='+artifacts['behavior_store']['path']]
    setvars={'CARGO_MANIFEST_DIR':str(src.parent.parent),**(env or {})}
    execute('build-'+name,args,setvars)
    artifacts[name]=checked_file(output,32*MIB)
    return output

results={}
status='incomplete'
try:
    for rel,ref in sorted(old['staged'].items()):
        path=guarded(Path(ref['path']))
        if rel.startswith('crates/behavior-engine/src/'):
            assert checked_file(path,4*MIB)==ref
            inputs[str(path)]=ref
        if not rel.startswith('endpoint/src/'):
            continue
        assert checked_file(path,4*MIB)==ref
        edit={'main.rs':main_source,'capture.rs':capture}.get(path.name)
        stage(path,endpoint/path.name,edit)
    for row in old['model_inputs']:
        path=guarded(R/row['path'])
        assert path.is_relative_to(model_prefix)
        r=checked_file(path,4*MIB)
        assert all(r[k]==row[k] for k in ('sha256','bytes'))
        stage(path,models/path.relative_to(model_prefix))
    assert len(old['model_inputs'])==120
    watch()
    build('behavior_engine',engine_source)
    build('behavior_models',models/'crates/behavior-models/src/lib.rs',old['exact_model_build_stamp'])
    binary=build('candidate_endpoint079',endpoint/'main.rs')
    baseline=P/'tmp/endpoint128-profile-filtered'
    expected=json.loads(read(baseline/'result.json'))['non_timing_products']
    assert len(expected)==22 and len(set(row['name'] for row in expected))==22
    names={'journal','responses','observations'}
    for mode in ('raw','handoff'):
        dest=work/mode
        output=execute(mode,[str(binary),'run',str(dest),'256','8','0','2'],{'CORE141_PATH':mode})
        assert ('forwarded_transition_count='+('10' if mode=='handoff' else '0')).encode() in read(output)
        execute(mode+'-restart',[str(binary),'restart',str(dest)])
        timing=json.loads(read(dest/'result.json'))
        restart=json.loads(read(dest/'restart-result.json'))
        assert timing['full_original_eight_observations'] and timing['sample_count']==2
        assert restart['exact_original_response'] and restart['no_append'] and restart['history']==timing['final_history']
        actual=set()
        for top in (dest, *(dest/k for k in names)):
            with os.scandir(top) as entries:
                for item in entries:
                    assert item.name not in {'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'}
                    if item.name not in names|{'result.json','restart-result.json'}:
                        actual.add(str(Path(item.path).relative_to(dest)))
        assert actual==set(row['name'] for row in expected)
        for row in expected:
            assert checked_file(baseline/'products'/row['name'],4*MIB)['sha256']==row['sha256']
            assert read(dest/row['name'])==read(baseline/'products'/row['name'])
        results[mode]=dict(timing=timing,restart=restart,exact_products=len(expected),
                           forwarded=10 if mode=='handoff' else 0)
    assert results['raw']['restart']['history']==results['handoff']['restart']['history']
    assert results['raw']['restart']['response_sha256']==results['handoff']['restart']['response_sha256']
    status='passed'
finally:
    assert verify(R,E,manifest)==native
    for group in (inputs,staged,bindings,artifacts):
        assert all(checked_file(Path(x['path']),32*MIB)==x for x in group.values())
    receipt.update(status=status,staged=staged,inputs=inputs,bindings=bindings,artifacts=artifacts,
                   results=results,peak_tmpfs_bytes=peak)
    path=work/'result.json'
    with path.open('x') as out:
        json.dump(receipt,out,indent=2)
        out.flush()
        os.fsync(out.fileno())
    print(status,path,flush=True)
