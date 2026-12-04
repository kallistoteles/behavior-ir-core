"""Frozen timing-only private source copy; production inputs are never modified."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tomllib

R=Path(__file__).absolute().parents[3]
F=R/'specs/038-core-production-readiness'
E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from run import select_allocation
from source_manifest import verify
from phase_profile_logic import check_inverse_frame,expected_variant_inputs,require_closed
from endpoint_baseline import command,executable_digest
from borrowed_candidate076 import checked,work as original_project,freeze_model_sources,models_root as original_models_root
from guarded_inventory076 import walk_regular_files

W=P/'isolated-profile078002'
N=W/'native'
PROJECT=W/'project'
ROOT=P/'tmp/isolated-profile078001'
sha=lambda raw:hashlib.sha256(raw).hexdigest()
load=lambda path:json.loads(read(path))


def frozen():
    value=load(W/'subject.json')
    verify(R,E,value['native_manifest'])
    for row in value['private_native_inputs']:
        raw=read(N/row['path'])
        assert (len(raw),sha(raw))==(row['bytes'],row['sha256']),row['path']
    for row in value['project_inputs']:
        raw=read(PROJECT/row['path'])
        assert (len(raw),sha(raw))==(row['bytes'],row['sha256']),row['path']
    for row in value['private_model_inputs']:
        raw=read(W/'models'/row['path'])
        assert (len(raw),sha(raw))==(row['bytes'],row['sha256']),row['path']
    assert freeze_model_sources()==value['model_sources']
    assert value['controller_sha256']==sha(read(Path(__file__)))
    return value


def close(name):
    raw=read(E/name/'receipt.json');after=read(E/(name+'-source-after.json'))
    require_closed(json.loads(raw),json.loads(after),{0})
    return dict(run=name,receipt_sha256=sha(raw),source_after_sha256=sha(after))


def main(mode):
    assert mode in ['prepare','build','run','compare']
    allocation_check(select_allocation(F,'phase52'))
    quality=load(E/'current-native-quality-021.json')
    verify(R,E,quality['files_manifest'])
    tools=load(F/'inputs/tools.json')['native']
    if mode=='prepare':
        original=checked()
        W.mkdir(mode=0o700);N.mkdir(mode=0o700);PROJECT.mkdir(mode=0o700)
        guarded(PROJECT/'src').mkdir(mode=0o700)
        guarded(W/'controller.py').write_bytes(read(Path(__file__)))
        inputs=load(E/quality['files_manifest']['path'])
        assert len(inputs)==1631
        for row in inputs:
            path=Path(row['path'])
            assert not path.is_absolute() and '..' not in path.parts
            assert not {'parameters.bin','compression_prover_key.bin','core.mir'}&set(path.parts)
            raw=read(R/path);assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
            dest=guarded(N/path);dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('xb') as stream:stream.write(raw)
        originals={};values={};patches=[]
        core='crates/behavior-core/src/'
        store='crates/behavior-store/src/'
        def entry(relative,marker,label,context=False,tag='""'):
            if relative not in values: originals[relative]=read(N/relative);values[relative]=originals[relative]
            data=values[relative];assert data.count(marker.encode())==1,(relative,marker)
            start=data.index(marker.encode());end=data.index(b'{\n',start)+2;before=data[start:end]
            prefix='crate::canonical' if relative.startswith(core) else 'behavior_core::canonical'
            call=f'{prefix}::core078_context("{label}")' if context else f'{prefix}::core078_span("{label}", {tag})'
            after=before+f'        let _core078_timing = {call};\n'.encode()
            assert data.count(before)==1
            values[relative]=data.replace(before,after,1)
            patches.append(dict(path=relative,before=before.decode(),after=after.decode()))
        for relative,marker,label,tag in [
            (core+'canonical.rs','pub fn to_canonical_string(','core.canonical_encode','""'),
            (core+'canonical.rs','pub fn tagged_hash(','core.tagged_hash','tag'),
            (core+'canonical.rs','pub fn decode_closed<','core.decode_closed','""'),
            (core+'canonical.rs','pub fn decode_strict(','core.decode_strict','""'),
            (core+'invocation.rs','    pub fn to_json_string(','core.invocation_encode','""'),
            (core+'invocation.rs','    pub fn from_replay_retained(','core.retained_replay','""'),
            (core+'invocation/replay.rs','fn reproduce_invocation_replay_with(','core.reproduce_invocation','""'),
            (core+'record.rs','fn reproduce_decoded_record(','core.reproduce_decision','""'),
            (core+'record.rs','fn validate_common_record(','core.validate_common_record','""'),
            (core+'eval/prepared.rs','    fn evaluate_decoded(','core.prepared_evaluate','""'),
            (store+'store.rs','    fn commit_impl(','store.commit','""'),
            (store+'store.rs','    fn rederive_for(','store.rederive','""'),
            (store+'store.rs','    fn versions_for(','store.versions','""'),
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
        for marker,label in [('    pub fn prepare(','prepare'),('    pub fn commit_with_recovery(','commit'),('    pub fn deliver<W: Write>(','delivery')]:
            entry(store+'store/session.rs',marker,label,context=True)
        suffix=b'\n'+read(F/'inputs/phase_profile_probe.rs').replace(b'Core038',b'Core078').replace(b'core038',b'core078').replace(b'CORE038_TRACE',b'CORE078_TRACE')
        values[core+'canonical.rs']+=suffix
        check_inverse_frame(originals,values,patches,core+'canonical.rs',suffix)
        changes=[]
        for relative,raw in values.items():
            before=guarded(W/'originals'/relative);before.parent.mkdir(parents=True,exist_ok=True)
            before.write_bytes(originals[relative]);guarded(N/relative).write_bytes(raw)
            changes.append(dict(path=relative,before=dict(bytes=len(originals[relative]),sha256=sha(originals[relative])),after=dict(bytes=len(raw),sha256=sha(raw))))
        frame=dict(files=changes,patches=patches,inverse_exact=True,suffix_sha256=sha(suffix))
        guarded(W/'frame.json').write_text(json.dumps(frame,indent=2)+'\n')
        for name in ['main.rs','ld8.rs','capture.rs','observation.rs']:
            guarded(PROJECT/'src'/name).write_bytes(read(original_project/'src'/name))
        path=guarded(PROJECT/'src/capture.rs');text=read(path).decode()
        needle='        let captured=CommitCall{expected_last_record:e.into(),versions:v.to_vec(),removals:r.to_vec(),ref_changes:f.to_vec(),record:t.clone(),new_head:h.clone()};'
        assert text.count(needle)==1
        replacement='        let captured={let _span=behavior_core::canonical::core078_span("harness.capture_clone", "");CommitCall{expected_last_record:e.into(),versions:v.to_vec(),removals:r.to_vec(),ref_changes:f.to_vec(),record:t.clone(),new_head:h.clone()}};'
        path.write_text(text.replace(needle,replacement))
        private_models=guarded(W/'models')
        private_models.mkdir(mode=0o700)
        private_model_inputs=[]
        model_transport=[]
        for row in original['unchanged_external_model_sources']:
            source=R/row['path'];relative=source.relative_to(original_models_root)
            raw=read(source);assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
            destination=guarded(private_models/relative);destination.parent.mkdir(parents=True,exist_ok=True)
            if str(relative)=='Cargo.toml':
                text=raw.decode()
                before='members = ["crates/behavior-models", "crates/behavior-py"]'
                assert text.count(before)==1
                text=text.replace(before,'members = ["crates/behavior-models"]')
                before='behavior-engine = { git = "https://github.com/kallistoteles/behavior-ir-core", rev = "63a8c164523275e06ac1d7dc5330db4a899c9d99" }'
                assert text.count(before)==1
                text=text.replace(before,'behavior-engine = { path = '+json.dumps(str(N/'crates/behavior-engine'))+' }')
                changed=text.encode();model_transport.append(dict(path=str(relative),before_sha256=sha(raw),after_sha256=sha(changed),scope='Only workspace member selection and explicit private engine dependency transport. Historical Core release metadata remains byte-identical; no certification promoted. Original workspace package version0.15.0 retained.'))
                raw=changed
            destination.write_bytes(raw)
            private_model_inputs.append(dict(path=str(relative),bytes=len(raw),sha256=sha(raw)))
        manifest=read(original_project/'Cargo.toml').decode().replace('name="borrowed-replay076"','name="isolated-profile078"')
        manifest=manifest.replace(str(R/'crates'),str(N/'crates')).replace(str(original_models_root),str(private_models))
        manifest=manifest.replace('[dependencies]\n','[dependencies]\nbehavior-core={path='+json.dumps(str(N/'crates/behavior-core'))+'}\n',1)
        guarded(PROJECT/'Cargo.toml').write_text(manifest)
        guarded(PROJECT/'Cargo.lock').write_bytes(read(original_project/'Cargo.lock'))
        command(PROJECT,'metadata',[tools['cargo']['path'],'metadata','--offline','--format-version','1'],60)
        identity=lambda row:tuple(row.get(k) for k in ['name','version','source','checksum'])
        allowed={identity(row) for row in tomllib.loads(read(original_project/'Cargo.lock').decode())['package']}
        actual={identity(row) for row in tomllib.loads(read(PROJECT/'Cargo.lock').decode())['package'] if row['name'] not in ['isolated-profile078','behavior-models']}
        assert actual<=allowed
        project_inputs=[]
        for path in ['Cargo.toml','Cargo.lock','src/main.rs','src/ld8.rs','src/capture.rs','src/observation.rs']:
            raw=read(PROJECT/path);project_inputs.append(dict(path=path,bytes=len(raw),sha256=sha(raw)))
        value=dict(format='core038.isolated-profile078.v1',native_manifest=quality['files_manifest'],
                   private_native_inputs=expected_variant_inputs(inputs,changes),project_inputs=project_inputs,
                   model_sources=original['unchanged_external_model_sources'],private_model_inputs=private_model_inputs,model_transport=model_transport,frame_sha256=sha(read(W/'frame.json')),
                   controller_sha256=sha(read(Path(__file__))),native_production_mutations=0,
                   prospective_growth=dict(cache_bytes=150*1024**2,temporary_bytes=12*1024**2,evidence_bytes=256*1024),
                   scope='Timing-only private source variant. Full inverse checked; all unchanged Native inputs copied exactly. Inclusive spans overlap. Not source correspondence or product latency acceptance.',whole_product_complete=False)
        guarded(W/'subject.json').write_text(json.dumps(value,indent=2)+'\n')
        frozen()
    elif mode=='build':
        value=frozen()
        command(PROJECT,'build',[tools['cargo']['path'],'build','--release','--offline','--locked','-vv'],1600)
        binary=guarded(PROJECT/'profile.exe')
        checksum=executable_digest(P/'target/release/isolated-profile078',binary);binary.chmod(0o700)
        log=read(PROJECT/'build.stderr.txt').decode();assert 'overflow-checks=on' in log and 'opt-level=3' in log
        assert sha(read(W/'frame.json'))==value['frame_sha256'];frozen()
        guarded(W/'build-result.json').write_text(json.dumps(dict(binary_sha256=checksum,bytes=binary.stat().st_size,subject_sha256=sha(read(W/'subject.json')),whole_product_complete=False),indent=2)+'\n')
    elif mode=='run':
        value=frozen();built=load(W/'build-result.json')
        assert built['subject_sha256']==sha(read(W/'subject.json'))
        assert executable_digest(PROJECT/'profile.exe')==built['binary_sha256']
        close('latency078-profile-build001')
        assert not guarded(ROOT).exists()
        command(PROJECT,'profile',[str(PROJECT/'profile.exe'),'run',str(ROOT),'256','8','0','2'],120)
        result=load(ROOT/'result.json');assert result['full_original_eight_observations']
        lines=[line.removeprefix('CORE078_TRACE ') for line in read(PROJECT/'profile.stderr.txt').decode().splitlines() if line.startswith('CORE078_TRACE ')]
        assert len(lines)==1
        timings=json.loads(lines[0]);assert next(row for row in timings if row['stage']=='commit' and row['area']=='total')['calls']==2
        frozen()
        guarded(W/'result.json').write_text(json.dumps(dict(format=value['format'],timings=timings,native_result=result,binary_sha256=built['binary_sha256'],whole_product_complete=False),indent=2)+'\n')
        print(json.dumps([row for row in timings if row['stage'] in ['prepare','commit','delivery']]))
    else:
        closures=[close(n) for n in ['latency078-profile-prepare002','latency078-profile-build001','latency078-profile-run001']]
        value=frozen()
        baseline=P/'tmp/feedback077-baseline256'
        def files(root):return {str(p.relative_to(root)):p for p in walk_regular_files(root)}
        a=files(baseline);b=files(ROOT);assert set(a)==set(b)
        compared=[]
        for name in sorted(a):
            if name=='result.json':continue
            raw=read(a[name]);assert raw==read(b[name]),name
            compared.append(dict(path=name,bytes=len(raw),sha256=sha(raw)))
        output=dict(format=value['format'],source=value['native_manifest'],binary_sha256=load(W/'build-result.json')['binary_sha256'],
                    result=load(W/'result.json'),files=compared,closures=closures,full_original_products_exact=True,
                    inverse_frame_sha256=value['frame_sha256'],production_native_inputs_unchanged=True,
                    scope=value['scope'],whole_product_complete=False)
        guarded(E/'actual-timing-078.json').write_text(json.dumps(output,indent=2)+'\n')
        print(json.dumps(dict(compared_files=len(compared),full_original_products_exact=True,whole_product_complete=False)))
    print(json.dumps(dict(mode=mode,completed=True,whole_product_complete=False)))


if __name__=='__main__':main(sys.argv[1])
