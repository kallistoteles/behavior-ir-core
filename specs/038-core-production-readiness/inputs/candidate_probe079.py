"""Frozen public candidate resource/conformance probe; no new semantic authority."""
import hashlib,json,os,resource,selectors,signal,subprocess,sys,time,tomllib
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from run import select_allocation
from endpoint_baseline import command,executable_digest,environment
from source_manifest import verify
sha=lambda raw:hashlib.sha256(raw).hexdigest()
W=guarded(P/'candidate-probe079002')


def frozen():
    value=json.loads(read(W/'subject.json'))
    assert value['controller_sha256']==sha(read(Path(__file__)))
    for row in value['sources']:
        raw=read(W/row['path']);assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
    for row in value['fixtures']:
        raw=read(R/row['path']);assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
    return value


def main():
    allocation_check(select_allocation(F,'phase53'));mode=sys.argv[1]
    tools=json.loads(read(F/'inputs/tools.json'))['native']
    if mode=='prepare':
        W.mkdir(mode=0o700);guarded(W/'prepare-controller.py').write_bytes(read(Path(__file__)))
        quality=json.loads(read(E/'current-native-quality-021.json'));verify(R,E,quality['files_manifest'])
        guarded(W/'src').mkdir(mode=0o700)
        guarded(W/'src/main.rs').write_bytes(read(F/'inputs/candidate_probe079.rs'))
        manifest='[package]\nname="candidate-probe079"\nversion="0.0.0"\nedition="2024"\n[workspace]\nresolver="3"\n[dependencies]\nbehavior-core={path='+json.dumps(str(R/'crates/behavior-core'))+'}\nbehavior-verify={path='+json.dumps(str(R/'crates/behavior-verify'))+'}\nserde_json="1"\n'
        guarded(W/'Cargo.toml').write_text(manifest);guarded(W/'Cargo.lock').write_bytes(read(R/'Cargo.lock'))
        command(W,'metadata',[tools['cargo']['path'],'metadata','--offline','--format-version','1'],60)
        identity=lambda row:tuple(row.get(k) for k in ['name','version','source','checksum'])
        allowed={identity(row) for row in tomllib.loads(read(R/'Cargo.lock').decode())['package']}
        assert {identity(row) for row in tomllib.loads(read(W/'Cargo.lock').decode())['package'] if row['name']!='candidate-probe079'}<=allowed
        sources=[]
        for name in ['Cargo.toml','Cargo.lock','src/main.rs']:
            raw=read(W/name);sources.append(dict(path=name,bytes=len(raw),sha256=sha(raw)))
        fixtures=[]
        for name in ['tests/fixtures/verify/purchase_fixed.json','tests/fixtures/governance/approve_request.json']:
            raw=read(R/name);fixtures.append(dict(path=name,bytes=len(raw),sha256=sha(raw)))
        guarded(W/'controller.py').write_bytes(read(Path(__file__)))
        value=dict(controller_sha256=sha(read(Path(__file__))),sources=sources,fixtures=fixtures,baseline_native_manifest=quality['files_manifest'],prospective_growth=dict(cache_bytes=40*1024**2,temporary_bytes=2*1024**2,evidence_bytes=96*1024),scope='Exact public candidate observations and a bounded-memory rejection at the real public constructor. Does not establish whole-source proof or endpoint/SLO acceptance.',whole_product_complete=False)
        guarded(W/'subject.json').write_text(json.dumps(value,indent=2)+'\n')
    elif mode in ['baseline','candidate']:
        label=mode
        for step in ['build','corpus','unbounded','bounded']:
            sys.argv=[sys.argv[0],step,label];main()
    elif mode=='build':
        frozen();label=sys.argv[2];assert label in ['baseline','candidate']
        native=json.loads(read(E/('candidate079-'+label+'001-subject.json')))['files_manifest']
        verify(R,E,native)
        if label=='baseline':assert native==frozen()['baseline_native_manifest']
        command(W,'build-'+label,[tools['cargo']['path'],'build','--release','--offline','--locked','-vv'],1200)
        binary=guarded(W/(label+'.exe'));digest=executable_digest(P/'target/release/candidate-probe079',binary);binary.chmod(0o700)
        verify(R,E,native);frozen();guarded(W/(label+'-build.json')).write_text(json.dumps(dict(binary_sha256=digest,bytes=binary.stat().st_size,native_manifest=native,controller_sha256=sha(read(Path(__file__))),tools=tools),indent=2)+'\n')
    else:
        assert mode in ['corpus','bounded','unbounded'];label=sys.argv[2];assert label in ['baseline','candidate'];frozen()
        binary=guarded(W/(label+'.exe'));built=json.loads(read(W/(label+'-build.json')));assert executable_digest(binary)==built['binary_sha256']
        if mode=='corpus':
            command(W,'corpus-'+label,[str(binary),'corpus'],60)
            raw=read(W/('corpus-'+label+'.stdout.txt'));rows=[json.loads(line) for line in raw.splitlines()];assert len(rows)>=80
            if label=='candidate':assert raw==read(W/'corpus-baseline.stdout.txt')
            print(json.dumps(dict(cases=len(rows),label=label,exact_baseline_comparison=label=='candidate')))
        else:
            child=subprocess.Popen([str(binary),'bounded'],cwd=W,env=environment(),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            assert child.pid!=2217256
            started=time.monotonic();ready=b'';out=b'';error=b'';failure=None
            try:
                with selectors.DefaultSelector() as selector:
                    selector.register(child.stdout,selectors.EVENT_READ)
                    while not ready.endswith(b'\n'):
                        remaining=15-(time.monotonic()-started)
                        if remaining<=0 or not selector.select(remaining):raise TimeoutError('CandidateReadyDeadline')
                        block=os.read(child.stdout.fileno(),1)
                        if not block:raise ValueError('CandidateReadyEOF')
                        ready+=block
                        if len(ready)>4096:raise ValueError('CandidateReadyBound')
                value=json.loads(ready);assert value['pid']==child.pid
                limit=value['base_bytes']+value['payload_bytes']*3//2+1024**2;assert limit<512*1024**2
                if mode=='bounded':resource.prlimit(child.pid,resource.RLIMIT_AS,(limit,limit))
                resource.prlimit(child.pid,resource.RLIMIT_CORE,(0,0))
                out,error=child.communicate(b'\x01',timeout=max(.1,60-(time.monotonic()-started)))
            except BaseException as exception:
                failure=repr(exception)
                if child.poll() is None:child.kill()
                out,error=child.communicate(timeout=10)
            finally:
                if child.poll() is None:child.kill();child.wait(timeout=10)
            prefix=mode+'-'+label
            guarded(W/(prefix+'.stdout.txt')).write_bytes(ready+out);guarded(W/(prefix+'.stderr.txt')).write_bytes(error)
            expected=child.returncode==0 and json.loads(out).get('error')=={'code':'INVALID_CANDIDATE','message':'missing or unknown candidate content field'}
            allocation_abort=child.returncode==-signal.SIGABRT and b'memory allocation of ' in error and b' bytes failed' in error
            result=dict(label=label,mode=mode,child_exit_code=child.returncode,address_space_bytes=limit if mode=='bounded' and failure is None else None,ready=json.loads(ready) if ready else None,expected_error_returned=expected,allocation_abort=allocation_abort,supervision_failure=failure,whole_product_complete=False)
            guarded(W/(prefix+'.json')).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
            if failure is not None:raise ValueError('CandidateProbeSupervisionFailure:'+failure)
            if mode=='bounded' and label=='baseline':
                if not allocation_abort:raise ValueError('CandidateUnexpectedBaselineFailure')
                raise ValueError('CandidateHeaderCopiesOversizedContent')
            if not expected:raise ValueError('CandidateHeaderCopiesOversizedContent')
            if mode=='bounded':
                baseline=json.loads(read(W/'unbounded-baseline.stdout.txt').splitlines()[-1]);assert json.loads(out)==baseline
    print(json.dumps(dict(mode=mode,completed=True,whole_product_complete=False)))


if __name__=='__main__':main()
