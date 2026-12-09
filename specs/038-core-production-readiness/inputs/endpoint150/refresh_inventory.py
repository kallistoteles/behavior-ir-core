"""Rebind the retained inventory scanner to the verified clean candidate."""
from hashlib import sha256
import gzip
import json
import os
from pathlib import Path
import resource
import sys

repo=Path('/data/repos/behavior-ir-core-033')
feature=repo/'specs/038-core-production-readiness'
here=Path(__file__).absolute().parent
prior=Path('/dev/shm/core038-endpoint149-inputs')
candidate=prior/'native-apply-check'
static=Path('/dev/shm/core038-endpoint148-inputs/static-formatted/checkout')
work=here/'inventory-tree'
protected={'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'}
miB=1024**2
sys.dont_write_bytecode=True
sys.path.insert(0,str(feature/'inputs'))
import coverage_inventory as inventory

def check_ref(body, expected):
    assert isinstance(body,bytes)
    assert (len(body),sha256(body).hexdigest())==(expected['bytes'],expected['sha256'])

def file_bytes(path):
    assert not protected.intersection(path.parts)
    assert path.is_file() and not path.is_symlink()
    out=path.read_bytes()
    assert len(out)<=4*miB
    return out

def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    os.environ['TMPDIR']=str(here)
    for k,n in ((resource.RLIMIT_AS,1024*miB),(resource.RLIMIT_CPU,60),
                (resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,32*miB)):
        resource.setrlimit(k,(n,n))
    f=os.statvfs(here)
    assert f.f_bavail*f.f_frsize>64*miB
    cfg=json.loads(file_bytes(feature/'inputs/coverage-inputs.json'))
    old=inventory.read_catalog(feature/'coverage.json.gz')
    delta=json.loads(file_bytes(prior/'composed149-clean-source-delta.json'))
    base_list=file_bytes(feature/'evidence'/delta['native']['path'])
    check_ref(base_list,delta['native'])
    base_rows={row['path']:row for row in json.loads(base_list)}
    changed={row['path']:row['candidate'] for row in delta['candidate_changes']}
    verification=json.loads(file_bytes(prior/'verified-clean-tree.json'))
    assert verification['files_checked']==1682 and verification['code_changes']==len(changed)==13
    links=sorted({p for family in cfg['families'] for p in family['test_candidates']+family['contracts']})
    prefix=feature.relative_to(repo)
    generator=[str(prefix/'inputs'/name) for name in (
       'coverage-inputs.json','coverage_inventory.py','source-inventory/Cargo.toml',
       'source-inventory/Cargo.lock','source-inventory/src/main.rs')]
    targets=sorted(set(cfg['rust_sources'])|set(cfg['json_schemas'])|set(links)|set(generator))
    nonnative=[]
    for rel in targets:
        p=Path(rel)
        assert not p.is_absolute() and '..' not in p.parts
        if rel in changed:
            source=candidate/p
            data=file_bytes(source)
            check_ref(data,changed[rel])
        elif rel in base_rows:
            source=static/p
            data=file_bytes(source)
            check_ref(data,base_rows[rel])
        else:
            source=repo/p
            data=file_bytes(source)
            nonnative.append(dict(path=rel,bytes=len(data),sha256=sha256(data).hexdigest()))
        dst=work/p
        dst.parent.mkdir(parents=True,exist_ok=True)
        dst.write_bytes(data)
    expected_tool=old['generator']['source_inventory_binary_sha256']
    assert sha256(file_bytes(inventory.TOOL)).hexdigest()==expected_tool
    inventory.R=work
    inventory.F=work/prefix
    inventory.__file__=str(work/prefix/'inputs/coverage_inventory.py')
    new=inventory.collect()
    inventory.self_check(new)
    assert new['generator']['source_inventory_binary_sha256']==expected_tool
    assert len(new['catalogs'])==71 and len(new['schemas'])==19 and len(new['families'])==15
    assert set(new['planned_roots'])==set(old['planned_roots'])
    assert new['observations']==old['observations'] and len(new['observations'])==8
    assert new['accepted_module_formats']==['0.4','0.5','0.6','0.7','0.8']
    oldfiles={x['path']:x for x in old['source_files']}
    changed_rows=[x for x in new['source_files'] if oldfiles[x['path']]!=x]
    assert set(x['path'] for x in changed_rows)>=set(changed)
    proposed=json.dumps(new,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()+b'\n'
    assert len(proposed)<=32*miB
    (here/'coverage-candidate.json.gz').write_bytes(gzip.compress(proposed,compresslevel=6,mtime=0))
    summary={'format':'core038.endpoint150-source-inventory.v1','source_commit':verification['commit'],
       'source_tree':verification['tree'],'catalog_sha256':sha256(proposed).hexdigest(),
       'previous_catalog_config':old['summary'],'candidate_catalog_config':new['summary'],
       'refreshed_source_hashes':changed_rows,'admitted_formats':new['accepted_module_formats'],
       'correspondence_roots':sorted(new['planned_roots']),
       'observation_labels':[r['name'] for r in new['observations']],
       'other_inputs':nonnative,'source_inventory_binary_sha256':expected_tool,
       'original_omission_controls_passed':True,'compiled_or_executed_core':False,
       'complete_coverage_established':False}
    (here/'coverage-candidate-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({k:summary[k] for k in ('source_commit','candidate_catalog_config','admitted_formats','correspondence_roots')}))
    print('Refreshed source identities',len(changed_rows),'catalog bytes',len(proposed))

if __name__=='__main__':
    main()
