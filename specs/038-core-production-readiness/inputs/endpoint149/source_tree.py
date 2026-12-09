"""Bind only the inputs needed for the hosted Core CI checkout."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1,sha256
import json
from pathlib import Path
import stat
from urllib.request import urlopen

repo=Path('/data/repos/behavior-ir-core-033')
feature=repo/'specs/038-core-production-readiness'
here=Path(__file__).absolute().parent
static=Path('/dev/shm/core038-endpoint148-inputs/static-formatted/checkout')
source_receipt=Path('/dev/shm/core038-endpoint148-inputs/composition.json')
head='aa893835b52fc8ad7715c655a6caf11452d833ad'
tree_id='48f7419add16045395e17b57b526966bcf7b8744'
api='https://api.github.com/repos/kallistoteles/behavior-ir-core/git/trees/'
protected={'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'}
resource={
  'workflow':'core-ci',
  'runner':'ubuntu-24.04',
  'jobs':['gates','consumer'],
  'attempts_planned':1,
  'native_host_resources_unchanged':True,
  'historical_artifact_payload_access':False,
}
extras=['.gitignore','.gitattributes','LICENSE','GLOSSARY.md','PRINCIPLES.md','flake.nix','flake.lock']

def fetch(sha, recursive=False):
    with urlopen(api+sha+('?recursive=1' if recursive else ''),timeout=15) as stream:
        raw=stream.read(8*1024**2+1)
    assert len(raw)<=8*1024**2
    data=json.loads(raw)
    assert data['sha']==sha and data['truncated'] is False
    return data['tree']

def ref(body):
    return {'size':len(body),'sha256':sha256(body).hexdigest(),
            'git_blob_sha':sha1(f'blob {len(body)}\0'.encode()+body).hexdigest()}

def admit_path(rel):
    p=Path(rel)
    assert rel and not p.is_absolute() and '..' not in p.parts
    assert not protected.intersection(p.parts)
    return p

def main():
    report=json.loads(source_receipt.read_bytes())
    changed={row['path']:row['candidate'] for row in report['changed_files']}
    m=report['native_source_manifest']
    raw=(feature/'evidence'/m['path']).read_bytes()
    assert len(raw)==m['bytes'] and sha256(raw).hexdigest()==m['sha256']
    manifest=json.loads(raw)
    assert len(changed)==12 and len(manifest)==1631
    root=fetch(tree_id)
    wanted={x['path'].split('/')[0] for x in manifest if '/' in x['path']}
    relevant={r['path']:r['sha'] for r in root if r['type']=='tree' and r['path'] in wanted}
    assert set(relevant)==wanted
    def rows(item):
        prefix,sha=item
        return [{**row,'path':prefix+'/'+row['path']} for row in fetch(sha,recursive=True)
                if not protected.intersection(Path(row['path']).parts)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        subtrees=list(pool.map(rows,sorted(relevant.items())))
    remote={r['path']:r for r in root if r['path'] in extras or r['path'] in wanted}
    for r in root:
        if '/' not in r['path'] and r['type']=='blob' and not protected.intersection(Path(r['path']).parts):
            remote[r['path']]=r
    for subtree in subtrees:
        remote.update((row['path'],row) for row in subtree if row['type']=='blob')
    entries=[]
    differences=[]
    for row in manifest:
        rel=row['path']
        p=admit_path(rel)
        source=repo/p
        assert source.is_file() and not source.is_symlink()
        original=ref(source.read_bytes())
        assert (original['size'],original['sha256'])==(row['bytes'],row['sha256'])
        selected=ref((static/p).read_bytes())
        expected=changed.get(rel,row)
        assert (selected['size'],selected['sha256'])==(expected['bytes'],expected['sha256'])
        actual=remote.get(rel)
        if actual and actual['sha']==original['git_blob_sha']:
            mode=actual['mode']
        else:
            local_mode=stat.S_IMODE(source.stat().st_mode)
            mode='100755' if local_mode & stat.S_IXUSR else '100644'
            differences.append({'path':rel,'git_blob_sha':original['git_blob_sha'],
                                'current_branch_sha':actual['sha'] if actual else None})
        assert mode in ('100644','100755')
        entries.append({'path':rel,'mode':mode,'native':original,'candidate':selected})
    for rel in extras:
        path=repo/admit_path(rel)
        assert path.is_file() and not path.is_symlink()
        d=ref(path.read_bytes())
        assert d['git_blob_sha']==remote[rel]['sha'] and remote[rel]['mode']=='100644',rel
        entries.append({'path':rel,'mode':'100644','native':d,'candidate':d})
    assert len(entries)==1638 and len({x['path'] for x in entries})==len(entries)
    assert set(x['path'] for x in entries if x['path'].startswith('.github/workflows/'))=={
        '.github/workflows/core-ci.yml','.github/workflows/core-release.yml'}
    result={
       'format':'core038.endpoint149-hosted-source-tree.v1','research_parent':head,
       'research_tree':tree_id,'native_source_manifest':m,'extra_ci_inputs':extras,
       'entries':sorted(entries,key=lambda r:r['path']),
       'changes':sorted(changed),'resource_scope':resource,
       'research_branch_source_differences':differences,
    }
    (here/'remote-native.json').write_text(json.dumps(result,indent=2)+'\n')
    print({'expected':len(entries),'changes':len(changed),'remote_source_differences':len(differences)})
    print('different source names', [r['path'] for r in differences[:30]])

if __name__=='__main__':
    main()
