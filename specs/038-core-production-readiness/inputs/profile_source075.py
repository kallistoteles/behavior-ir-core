"""Exact reversible timing-only source frame; never a production implementation."""
import hashlib,json,os,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from run import select_allocation
from source_manifest import verify
from phase_profile_logic import require_closed,check_inverse_frame,expected_variant_inputs
sha=lambda b:hashlib.sha256(b).hexdigest()
load=lambda p:json.loads(read(p))
work=guarded(P/'profile-source075001');quality=load(E/'current-native-quality-019.json')

def closed(name,codes):
    value=load(E/name/'receipt.json');after=load(E/(name+'-source-after.json'));require_closed(value,after,codes);return value,after

def replace(path,data,mode):
    path=guarded(path);temp=guarded(path.with_name(path.name+'.core075-timing-tmp'))
    with temp.open('xb') as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
    temp.chmod(mode);os.replace(temp,path)

assert not guarded(P/'active-tree.json').exists();allocation_check(select_allocation(F,'phase47'))
mode=sys.argv[1];assert mode in ['freeze','apply','restore']
if mode=='freeze':
    closed('allocation-phase47-green001',{0});closed('latency075-baseline-red001',{1});closed('latency075-population-control001',{0});verify(R,E,quality['files_manifest'])
    originals={};values={};patches=[]
    def entry(relative,marker,label,context=False,tag='""'):
        if relative not in values:originals[relative]=read(R/relative);values[relative]=originals[relative]
        data=values[relative];needle=marker.encode();assert data.count(needle)==1,(relative,marker)
        start=data.index(needle);end=data.index(b'{\n',start)+2;before=data[start:end]
        prefix='crate::canonical' if relative.startswith('crates/behavior-core/') else 'behavior_core::canonical'
        statement=f'        let _core075_timing = {prefix}::core075_context("{label}");' if context else f'        let _core075_timing = {prefix}::core075_span("{label}", {tag});'
        after=before+statement.encode()+b'\n';assert data.count(before)==1
        values[relative]=data.replace(before,after,1);patches.append(dict(path=relative,before=before.decode(),after=after.decode()))
    core='crates/behavior-core/src/';store='crates/behavior-store/src/'
    for relative,marker,label,tag in [
        (core+'canonical.rs','pub fn to_canonical_string(','core.canonical_encode','""'),
        (core+'canonical.rs','pub fn tagged_hash(','core.tagged_hash','tag'),
        (core+'canonical.rs','pub fn decode_closed<','core.decode_closed','""'),
        (core+'canonical.rs','pub fn decode_strict(','core.decode_strict','""'),
        (core+'invocation.rs','    pub fn to_json_string(','core.invocation_encode','""'),
        (core+'invocation.rs','    pub fn from_replay_retained(','core.retained_replay','""'),
        (store+'store.rs','    fn commit_impl(','store.commit','""'),
        (store+'store.rs','    fn rederive_for(','store.rederive','""'),
        (store+'store.rs','    fn validate_snapshot_full(','store.full_validation','""'),
        (store+'store.rs','    fn retained_record_hash(','store.record_hash','""'),
        (store+'recovery.rs','    fn capture_with(','store.provenance_capture','""'),
        (store+'documents.rs','pub fn hash_of<','store.document_hash','tag'),
        (store+'documents/candidate_memo.rs','pub(super) fn normalize(','store.candidate_normalize','""'),
        (store+'documents/candidate_memo.rs','fn compute(','store.candidate_compute','""'),
        (store+'documents/candidate_memo.rs','fn eligible(','store.candidate_budget','""'),
        (store+'journal.rs','    fn publish_document<','journal.publish','""'),
        (store+'journal.rs','    fn read_document<','journal.read','""'),
        (store+'journal.rs','    fn refresh(','journal.refresh','""')]:entry(relative,marker,label,tag=tag)
    for marker,label in [('    pub fn prepare(','prepare'),('    pub fn commit_with_recovery(','commit'),('    pub fn deliver<W: Write>(','delivery')]:entry(store+'store/session.rs',marker,label,context=True)
    suffix=b'\n'+read(F/'inputs/phase_profile_probe.rs').replace(b'Core038',b'Core075').replace(b'core038',b'core075').replace(b'CORE038_TRACE',b'CORE075_TRACE')
    values[core+'canonical.rs']+=suffix
    check_inverse_frame(originals,values,patches,core+'canonical.rs',suffix)
    work.mkdir(mode=0o700,exist_ok=False);guarded(work/'controller.py').write_bytes(read(Path(__file__)))
    rows=[]
    for i,relative in enumerate(sorted(values)):
        info=guarded(R/relative).lstat();assert stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid() and info.st_nlink==1
        before=f'{i}-before.rs';after=f'{i}-after.rs';guarded(work/before).write_bytes(originals[relative]);guarded(work/after).write_bytes(values[relative])
        rows.append(dict(path=relative,mode=stat.S_IMODE(info.st_mode),before=dict(path=before,bytes=len(originals[relative]),sha256=sha(originals[relative])),after=dict(path=after,bytes=len(values[relative]),sha256=sha(values[relative]))))
    manifest=dict(format='core038.timing-source-frame075.v1',files=rows,patches=patches,inverse_exact=True,original_native_manifest=quality['files_manifest'],controller_sha256=sha(read(Path(__file__))),scope='Temporary timing-only compilation. No source proof or product latency acceptance. Restore every exact original before running the frozen diagnostic executable.',whole_product_complete=False)
    guarded(work/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
elif mode=='apply':
    verify(R,E,quality['files_manifest']);manifest=load(work/'manifest.json');assert manifest['controller_sha256']==sha(read(Path(__file__)))
    for row in manifest['files']:
        raw=read(R/row['path']);assert (len(raw),sha(raw))==(row['before']['bytes'],row['before']['sha256'])
    for row in manifest['files']:
        data=read(work/row['after']['path']);assert sha(data)==row['after']['sha256'];replace(R/row['path'],data,row['mode'])
    guarded(E/'timing-source-frame-075.json').write_bytes(read(work/'manifest.json'))
else:
    name=sys.argv[2];closed(name,{0,1,101});manifest=load(work/'manifest.json');subject=load(E/(name+'-subject.json'));actual=verify(R,E,subject['files_manifest'])
    original=load(E/quality['files_manifest']['path']);expected=expected_variant_inputs(original,[dict(path=row['path'],after=row['after']) for row in manifest['files']]);assert actual==expected
    for row in manifest['files']:
        raw=read(R/row['path']);assert (len(raw),sha(raw))==(row['after']['bytes'],row['after']['sha256'])
    for row in manifest['files']:replace(R/row['path'],read(work/row['before']['path']),row['mode'])
    verify(R,E,quality['files_manifest']);guarded(E/'timing-source-restoration-075.json').write_text(json.dumps(dict(after_run=name,all1631_native_inputs_restored=True,temporary_timing_hooks_absent_from_production=True,compiled_variant_remains_distinct=True,whole_product_complete=False),indent=2)+'\n')
print(json.dumps(dict(mode=mode,inverse_exact=True,files=len(manifest['files']),whole_product_complete=False)))
