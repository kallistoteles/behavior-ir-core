"""Complete embedded model inputs and validate timing products against public originals."""
import hashlib,json,os,re,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from run import select_allocation
from endpoint_baseline import command,executable_digest
from phase_profile_logic import require_closed
from borrowed_candidate076 import models_root,freeze_model_sources
from guarded_inventory076 import walk_regular_files
import profile_isolated078 as original
from check_feedback077 import load_package,validate as validate_baseline
W=original.W;PROJECT=original.PROJECT;ROOT=original.ROOT
sha=lambda raw:hashlib.sha256(raw).hexdigest();load=lambda p:json.loads(read(p))


def close(name,codes={0}):
    raw=read(E/name/'receipt.json');after=read(E/(name+'-source-after.json'))
    require_closed(json.loads(raw),json.loads(after),codes)
    return dict(run=name,receipt_sha256=sha(raw),source_after_sha256=sha(after))


def frozen():
    original.frozen();value=load(W/'embedded-subject.json')
    assert value['controller_sha256']==sha(read(Path(__file__)))
    assert value['original_subject_sha256']==sha(read(W/'subject.json'))
    for row in value['extra_model_inputs']:
        for path in [models_root/row['path'],W/'models'/row['path']]:
            data=read(path);assert (len(data),sha(data))==(row['bytes'],row['sha256'])
    return value


def compare_inventory(expected,actual):
    if len(expected)!=22 or set(actual)!=set(expected):raise ValueError('CompleteProductInventory')
    if any(actual[name]!=raw for name,raw in expected.items()):raise ValueError('CompleteProductBytes')


def main(mode):
    allocation_check(select_allocation(F,'phase52'))
    tools=load(F/'inputs/tools.json')['native'];original.frozen()
    if mode=='prepare':
        failure=close('latency078-profile-build001',{1})
        original.close('latency078-profile-prepare002')
        failed=guarded(W/'failed-build001');failed.mkdir(mode=0o700)
        for name in ['build.command.json','build.stdout.txt','build.stderr.txt']:
            guarded(failed/name).write_bytes(read(PROJECT/name))
        rows=freeze_model_sources();included={};known={row['path'] for row in rows}
        for row in rows:
            if not row['path'].endswith('.rs'):continue
            source=R/row['path']
            for name in re.findall(r'include_(?:str|bytes)!\(\s*"([^"]+)"',read(source).decode()):
                path=Path(os.path.normpath(source.parent/name))
                assert models_root in path.parents
                assert not {'parameters.bin','compression_prover_key.bin','core.mir'}&set(path.parts)
                if str(path.relative_to(R)) not in known:included[str(path.relative_to(models_root))]=path
        assert len(included)==15
        git='/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git'
        tree=subprocess.check_output([git,'ls-tree','-r','-z','8c0849fb82343ddf5a4dd99b5070ee985f8ebff0','--',*included],cwd=models_root,timeout=30)
        expected={}
        for line in tree.split(b'\0'):
            if line:
                header,name=line.split(b'\t',1);expected[name.decode()]=header.split()[2].decode()
        extra=[]
        for relative,path in sorted(included.items()):
            data=read(path);assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==expected[relative]
            dest=guarded(W/'models'/relative);dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('xb') as stream:stream.write(data)
            extra.append(dict(path=relative,bytes=len(data),sha256=sha(data),git_blob=expected[relative]))
        value=dict(format='core038.embedded-model-inputs078.v1',extra_model_inputs=extra,
                   original_subject_sha256=sha(read(W/'subject.json')),controller_sha256=sha(read(Path(__file__))),
                   failed_build=failure,scope='Adds every additional literal include_str/include_bytes target found across the frozen105 Rust/source inputs, including test-only inputs. All15 match immutable model Git8c0849f bytes. Does not close whole-source P1-P8 or independent release validation.',whole_product_complete=False)
        guarded(W/'embedded-controller.py').write_bytes(read(Path(__file__)))
        guarded(W/'embedded-subject.json').write_text(json.dumps(value,indent=2)+'\n');frozen()
    elif mode=='build':
        frozen();command(PROJECT,'build002',[tools['cargo']['path'],'build','--release','--offline','--locked','-vv'],1600)
        binary=guarded(PROJECT/'profile.exe');checksum=executable_digest(P/'target/release/isolated-profile078',binary);binary.chmod(0o700)
        log=read(PROJECT/'build002.stderr.txt').decode();assert 'overflow-checks=on' in log and 'opt-level=3' in log
        frozen();guarded(W/'build-result.json').write_text(json.dumps(dict(binary_sha256=checksum,bytes=binary.stat().st_size,subject_sha256=sha(read(W/'subject.json')),embedded_subject_sha256=sha(read(W/'embedded-subject.json')),whole_product_complete=False),indent=2)+'\n')
    elif mode=='run':
        frozen();close('latency078-profile-build002');built=load(W/'build-result.json')
        assert built['subject_sha256']==sha(read(W/'subject.json')) and built['embedded_subject_sha256']==sha(read(W/'embedded-subject.json'))
        assert executable_digest(PROJECT/'profile.exe')==built['binary_sha256']
        assert not guarded(ROOT).exists()
        command(PROJECT,'profile',[str(PROJECT/'profile.exe'),'run',str(ROOT),'256','8','0','2'],120)
        result=load(ROOT/'result.json');assert result['full_original_eight_observations']
        lines=[line.removeprefix('CORE078_TRACE ') for line in read(PROJECT/'profile.stderr.txt').decode().splitlines() if line.startswith('CORE078_TRACE ')]
        assert len(lines)==1
        timings=json.loads(lines[0]);assert next(row for row in timings if row['stage']=='commit' and row['area']=='total')['calls']==2
        frozen();guarded(W/'result.json').write_text(json.dumps(dict(timings=timings,native_result=result,binary_sha256=built['binary_sha256'],whole_product_complete=False),indent=2)+'\n')
        print(json.dumps([row for row in timings if row['stage'] in ['prepare','commit','delivery']]))
    elif mode=='finish':
        frozen();closures=[close(n) for n in ['latency078-profile-prepare002','latency078-embedded-prepare001','latency078-profile-build002','latency078-profile-run001']]
        built=load(W/'build-result.json');assert executable_digest(PROJECT/'profile.exe')==built['binary_sha256']
        command(PROJECT,'restart',[str(PROJECT/'profile.exe'),'restart',str(ROOT)],120)
        restart=load(ROOT/'restart-result.json');assert restart['exact_original_response'] is True and restart['no_append'] is True
        public,index=load_package(E/'commit-diagnosis-077');assert validate_baseline(public)['cross_trace_files']==22
        prefix='roots/baseline256/'
        expected={name.removeprefix(prefix):raw for name,raw in public.items() if name.startswith(prefix) and Path(name).name not in ['result.json','restart-result.json']}
        actual={str(path.relative_to(ROOT)):read(path) for path in walk_regular_files(ROOT) if path.name not in ['result.json','restart-result.json']}
        compare_inventory(expected,actual)
        for wrong in [dict(list(actual.items())[1:]),{**actual,next(iter(actual)):b'changed'}]:
            try:compare_inventory(expected,wrong)
            except ValueError:pass
            else:raise AssertionError('InventoryControlAccepted')
        assert restart['history']==load(ROOT/'result.json')['final_history']
        frozen();result=dict(format='core038.complete-timing078.v1',result=load(W/'result.json'),restart=restart,
            source=original.frozen()['native_manifest'],source_frame_sha256=sha(read(W/'frame.json')),
            embedded_subject=load(W/'embedded-subject.json'),baseline_archive_sha256=index['archive_sha256'],closures=closures,
            files=[dict(path=name,bytes=len(raw),sha256=sha(raw)) for name,raw in sorted(actual.items())],
            full_original_products_exact=True,missing_and_changed_product_controls_rejected=True,production_native_inputs_unchanged=True,
            scope='Two cold diagnostic operations. Inclusive spans overlap and include scheduling/I/O; do not sum overlapping spans or call these CPU-only costs or product quantiles. Private model Cargo transport/version context differs from original baseline; all22 frozen complete non-timing products match. No source-correspondence, release or SLO acceptance.',whole_product_complete=False)
        guarded(E/'actual-timing-078.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(exact_files=22,restarts=1,whole_product_complete=False)))
    else:raise ValueError('ProfileMode')
    print(json.dumps(dict(mode=mode,completed=True,whole_product_complete=False)))


if __name__=='__main__':main(sys.argv[1])
