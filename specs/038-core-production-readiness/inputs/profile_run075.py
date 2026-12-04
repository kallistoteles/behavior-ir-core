"""Compile a frozen timing variant, restore production, then compare complete outputs."""
import hashlib,json,os,sys,tomllib
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from source_manifest import verify
from phase_profile_logic import require_closed,expected_variant_inputs
from complete_endpoint074 import checked,work as old_project,freeze_model_sources
from endpoint_baseline import command,executable_digest
sha=lambda b:hashlib.sha256(b).hexdigest();load=lambda p:json.loads(read(p))
work=guarded(P/'profile-run075001');project=guarded(work/'project');quality=load(E/'current-native-quality-019.json')

def closed(name,codes={0}):
    raw=read(E/name/'receipt.json');after=read(E/(name+'-source-after.json'));require_closed(json.loads(raw),json.loads(after),codes);return load(E/(name+'-subject.json'))

def check_project():
    subject=load(work/'subject.json')
    for row in subject['project_sources']:
        raw=read(project/row['path']);assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
    assert freeze_model_sources()==subject['original_model_sources']
    return subject

mode=sys.argv[1];assert mode in ['prepare','build','run','compare']
tools=load(F/'inputs/tools.json')['native']
if mode=='prepare':
    original=checked();work.mkdir(mode=0o700,exist_ok=False);project.mkdir(mode=0o700);guarded(project/'src').mkdir(mode=0o700)
    guarded(work/'controller.py').write_bytes(read(Path(__file__)))
    for name in ['main.rs','ld8.rs','capture.rs','observation.rs']:guarded(project/'src'/name).write_bytes(read(old_project/'src'/name))
    path=guarded(project/'src/capture.rs');text=read(path).decode();needle='        let captured=CommitCall{expected_last_record:e.into(),versions:v.to_vec(),removals:r.to_vec(),ref_changes:f.to_vec(),record:t.clone(),new_head:h.clone()};'
    assert text.count(needle)==1
    replacement='        let captured={let _span=behavior_core::canonical::core075_span("harness.capture_clone", "");CommitCall{expected_last_record:e.into(),versions:v.to_vec(),removals:r.to_vec(),ref_changes:f.to_vec(),record:t.clone(),new_head:h.clone()}};'
    path.write_text(text.replace(needle,replacement))
    manifest=read(old_project/'Cargo.toml').decode().replace('name="complete-endpoint074"','name="latency-profile075"')
    at='[dependencies]\n';assert manifest.count(at)==1;manifest=manifest.replace(at,at+'behavior-core={path='+json.dumps(str(R/'crates/behavior-core'))+'}\n')
    guarded(project/'Cargo.toml').write_text(manifest);guarded(project/'Cargo.lock').write_bytes(read(old_project/'Cargo.lock'))
    command(project,'metadata',[tools['cargo']['path'],'metadata','--offline','--format-version','1'],60)
    identity=lambda p:tuple(p.get(k) for k in ['name','version','source','checksum'])
    allowed={identity(p) for p in tomllib.loads(read(old_project/'Cargo.lock').decode())['package']}
    actual={identity(p) for p in tomllib.loads(read(project/'Cargo.lock').decode())['package'] if p['name']!='latency-profile075'};assert actual<=allowed
    sources=[]
    for name in ['Cargo.toml','Cargo.lock','src/main.rs','src/ld8.rs','src/capture.rs','src/observation.rs']:
        raw=read(project/name);sources.append(dict(path=name,bytes=len(raw),sha256=sha(raw)))
    subject=dict(format='core038.timing-project075.v1',project_sources=sources,original_model_sources=original['unchanged_external_model_sources'],original_native_source_manifest=quality['files_manifest'],source_frame_sha256=sha(read(P/'profile-source075001/manifest.json')),
        source_mutations='Only the frozen exact inverse frame and private argument-copy timer. No production semantics change. Production originals must be restored before this compiled variant executes.',
        prospective_growth=dict(cache_bytes=150*1024**2,temporary_bytes=40*1024**2,evidence_bytes=2*1024**2),whole_product_complete=False)
    guarded(work/'subject.json').write_text(json.dumps(subject,indent=2)+'\n')
elif mode=='build':
    subject=check_project();frame=load(P/'profile-source075001/manifest.json');assert sha(read(P/'profile-source075001/manifest.json'))==subject['source_frame_sha256']
    for row in frame['files']:
        raw=read(R/row['path']);assert (len(raw),sha(raw))==(row['after']['bytes'],row['after']['sha256'])
    label=sys.argv[2];assert label.isalnum() and not guarded(project/(label+'.command.json')).exists()
    command(project,label,[tools['cargo']['path'],'build','--release','--offline','--locked','-vv'],1600)
    binary=guarded(project/'profile.exe');checksum=executable_digest(P/'target/release/latency-profile075',binary);binary.chmod(0o700)
    log=read(project/(label+'.stderr.txt')).decode();assert 'opt-level=3' in log and 'overflow-checks=on' in log
    check_project();guarded(project/'build-result.json').write_text(json.dumps(dict(binary_sha256=checksum,bytes=binary.stat().st_size,project_subject_sha256=sha(read(work/'subject.json')),compiled_variant_source_frame_sha256=subject['source_frame_sha256'],whole_product_complete=False),indent=2)+'\n')
elif mode=='run':
    subject=check_project();verify(R,E,quality['files_manifest']);assert load(E/'timing-source-restoration-075.json')['all1631_native_inputs_restored']
    built=load(project/'build-result.json');assert built['project_subject_sha256']==sha(read(work/'subject.json'));assert executable_digest(project/'profile.exe')==built['binary_sha256']
    compiled=closed('latency075-profile-build001');frame=load(P/'profile-source075001/manifest.json')
    expected=expected_variant_inputs(load(E/quality['files_manifest']['path']),[dict(path=row['path'],after=row['after']) for row in frame['files']]);assert load(E/compiled['files_manifest']['path'])==expected
    root=guarded(P/'tmp/latency-profile075001');assert not root.exists()
    command(project,'profile',[str(project/'profile.exe'),'run',str(root),'256','8','0','2'],120)
    value=load(root/'result.json');assert value['full_original_eight_observations']
    lines=[line.removeprefix('CORE075_TRACE ') for line in read(project/'profile.stderr.txt').decode().splitlines() if line.startswith('CORE075_TRACE ')];assert len(lines)==1
    timings=json.loads(lines[0]);assert next(row for row in timings if row['stage']=='commit' and row['area']=='total')['calls']==2
    result=dict(format='core038.actual-timing075.v1',timings=timings,native_result=value,binary_sha256=built['binary_sha256'],compiled_native_source_manifest=compiled['files_manifest'],runtime_native_source_manifest=quality['files_manifest'],
        scope='Two-operation temporary diagnostic variant. Inclusive intervals overlap. Counts and durations may not be summed indiscriminately or treated as product quantiles. Every actual/reference full original is preserved. No new mathematical or production acceptance.',whole_product_complete=False)
    guarded(work/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps([row for row in timings if row['stage'] in ['prepare','commit','delivery']]))
else:
    closed('latency075-profile-run001');closed('latency075-baseline-red001',{1});verify(R,E,quality['files_manifest'])
    def files(root):
        values={}
        for current,dirs,names in os.walk(guarded(root)):
            assert not any(n in ['parameters.bin','compression_prover_key.bin'] for n in dirs+names)
            for name in names:
                path=guarded(Path(current)/name);values[str(path.relative_to(root))]=path
        return values
    old=P/'tmp/latency-probe075-baseline001';new=P/'tmp/latency-profile075001';a=files(old);b=files(new);assert set(a)==set(b)
    compared=[]
    for name in sorted(a):
        if name=='result.json':continue
        raw=read(a[name]);assert raw==read(b[name]),name;compared.append(dict(path=name,bytes=len(raw),sha256=sha(raw)))
    guarded(E/'actual-timing-075.json').write_text(json.dumps(dict(format='core038.actual-timing-comparison075.v1',all_non_timing_products_exact=True,files=compared,result=load(work/'result.json'),production_sources_restored=True,whole_product_complete=False),indent=2)+'\n')
    print(json.dumps(dict(compared_files=len(compared),all_exact=True,whole_product_complete=False)))
print(json.dumps(dict(mode=mode,completed=True,whole_product_complete=False)))
