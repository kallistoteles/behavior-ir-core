"""Complete owned Rust source variants; no generated body is hand edited."""
import hashlib,json,os,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from source_manifest import verify
from retention_io068 import sync_retained
sha=lambda raw:hashlib.sha256(raw).hexdigest()
load=lambda path:json.loads(read(guarded(path)))
OWNER='crates/behavior-core/src/eval.rs'
BEFORE=b'''fn is_integer(t: &Type) -> bool {
    match t {
        Type::Int => true,
        Type::Nominal(n) => n.underlying == crate::semantic::types::Prim::Int,
        _ => false,
    }
}'''
AFTER=BEFORE.replace(b'Type::Int => true,',b'Type::Int => false,')
COMMENT=b'\n// Benign actual-source dispatch control; all function bodies unchanged.\n'
def expected_source(raw,path,case):
    if path!=OWNER:return raw
    assert raw.count(BEFORE)==1
    return raw.replace(BEFORE,AFTER,1) if case=='mutant' else raw+COMMENT
def verify_variant(case):
    assert case in ['benign','mutant']
    root=guarded(P/'dispatch071-source-variants'/(case+'001'));subject=load(root/'candidate-subject.json')
    quality=load(F/'evidence/current-native-quality-019.json');reference=quality['files_manifest'];verify(R,F/'evidence',reference)
    original=load(F/'evidence'/reference['path']);assert len(original)==len(subject['files'])==1631
    assert subject['case']==case and subject['original_manifest']==reference
    for row,before in zip(subject['files'],original,strict=True):
        path=Path(row['path']);assert row['path']==before['path'] and not path.is_absolute() and '..' not in path.parts
        assert not any(part in {'parameters.bin','compression_prover_key.bin','core.mir'} for part in path.parts)
        assert str(path)!='.specify/feature-before038.json'
        raw=read(R/path);assert (len(raw),sha(raw))==(before['bytes'],before['sha256'])
        candidate=read(root/path);assert candidate==expected_source(raw,str(path),case)
        assert (len(candidate),sha(candidate))==(row['bytes'],row['candidate_sha256'])
        assert row['original_sha256']==before['sha256'] and row['changed']==(candidate!=raw)
    assert [row['path'] for row in subject['files'] if row['changed']]==[OWNER]
    return root,subject
def verify_extraction(case):
    from phase_profile_logic import require_closed
    root,projection=verify_variant(case)
    name='dispatch071'+('mut' if case=='mutant' else 'benign')+'001'
    run='evaluation-dispatch071-'+case+'-extract001'
    producer=guarded(P/'typing-extractions'/name)
    require_closed(load(F/'evidence'/run/'receipt.json'),load(F/'evidence'/(run+'-source-after.json')),{0})
    subject,result=load(producer/'subject.json'),load(producer/'result.json')
    assert subject['source_mode']=='isolated_candidate_not_production' and subject['source_root']==str(root) and subject['projection']==projection
    assert result['charon_succeeded'] and result['aeneas_succeeded'] and result['projection_source_unchanged']
    control=load(F/'inputs/evaluation-dispatch-control-extraction071.json');base=load(F/'inputs/evaluation-dispatch-extraction071.json')
    restored={**control,'required_bodies':base['required_bodies'],'subject':base['subject']};assert restored==base and subject['config']==control
    raw=read(producer/'behavior_core.llbc');ir=json.loads(raw);assert not ir['has_errors']
    matches=[fn for fn in ir['translated']['fun_decls'] if fn and fn['item_meta']['is_local'] and fn['item_meta']['name'][-1].get('Ident',[None])[0]=='is_integer']
    assert len(matches)==1 and isinstance(matches[0]['body'],dict) and 'Structured' in matches[0]['body']
    source=read(root/OWNER);assert read(producer/'types.rs')==source
    assert matches[0]['item_meta']['source_text'] in source.decode()
    assert (AFTER if case=='mutant' else BEFORE).decode() in matches[0]['item_meta']['source_text']
    closure=dict(complete=True,llbc_sha256=sha(raw),owner_sha256=sha(source),methods=[dict(name='is_integer',complete_actual_body=True,matching_local_functions=1,functions=matches)],source_mode='isolated_candidate_not_production')
    return producer,subject,closure,control
def main():
    assert sys.argv[1:]==['prepare'] and not guarded(P/'active-tree.json').exists()
    quality=load(F/'evidence/current-native-quality-019.json');reference=quality['files_manifest'];verify(R,F/'evidence',reference)
    original=load(F/'evidence'/reference['path']);assert len(original)==1631 and sum(row['bytes'] for row in original)<16*1024**2
    for case in ['benign','mutant']:
        root=guarded(P/'dispatch071-source-variants'/(case+'001'));root.mkdir(parents=True,mode=0o700,exist_ok=False)
        rows=[];files=[];directories={root,root.parent}
        for before in original:
            path=Path(before['path']);assert not path.is_absolute() and '..' not in path.parts
            assert not any(part in {'parameters.bin','compression_prover_key.bin','core.mir'} for part in path.parts)
            assert str(path)!='.specify/feature-before038.json'
            raw=read(R/path);assert (len(raw),sha(raw))==(before['bytes'],before['sha256'])
            after=expected_source(raw,str(path),case);target=guarded(root/path);target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(after);target.chmod(stat.S_IMODE(guarded(R/path).stat().st_mode));files.append(target)
            parent=target.parent
            while parent.is_relative_to(root):directories.add(parent);parent=parent.parent
            rows.append(dict(path=str(path),original_sha256=before['sha256'],candidate_sha256=sha(after),bytes=len(after),changed=after!=raw))
        subject=dict(case=case,original_manifest=reference,files=rows,scope='Complete source-bound private candidate. One actual Rust dispatch return changes, or one comment is appended. Original production source and tools remain untouched.',whole_product_complete=False)
        guarded(root/'candidate-subject.json').write_text(json.dumps(subject,indent=2)+'\n');guarded(root/'controller.py').write_bytes(read(Path(__file__)))
        sync_retained(files+[root/'candidate-subject.json',root/'controller.py'],directories)
        verify_variant(case)
    plan=load(F/'inputs/evaluation-dispatch-extraction071.json');plan.pop('required_bodies')
    plan['subject']='Private actual-source controls; identical extraction roots/options and no added opacity/exclusion. Complete body/source closure is checked against the exact private owner after extraction.'
    target=guarded(F/'inputs/evaluation-dispatch-control-extraction071.json');assert not target.exists();target.write_text(json.dumps(plan,indent=2)+'\n')
    print(json.dumps(dict(variants=2,files_each=1631,only_changed_owner=OWNER,production_unchanged=True,whole_product_complete=False)))
if __name__=='__main__':main()
