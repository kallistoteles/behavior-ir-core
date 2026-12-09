"""Reproduce the assembled source and run the standalone checks on an isolated copy."""
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import shutil
import stat
import subprocess
import sys

repo=Path('/data/repos/behavior-ir-core-033')
feature=repo/'specs/038-core-production-readiness'
here=Path(__file__).absolute().parent
result=here/'static-formatted'
MIB=1024**2
LIMIT=48*MIB
protected={'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'}
def ref(raw):
    return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}

def source(row):
    rel=Path(row['path'])
    assert not rel.is_absolute() and '..' not in rel.parts and not protected.intersection(rel.parts)
    file=repo/rel
    assert file.is_file() and not file.is_symlink()
    raw=file.read_bytes()
    assert ref(raw)=={key:row[key] for key in ('bytes','sha256')}
    return raw

def lookup(exe):
    path=Path(shutil.which(exe)).resolve(strict=True)
    assert path.is_relative_to('/nix/store')
    return str(path)

def footprint():
    size=sum(file.lstat().st_blocks*512 for file in result.rglob('*') if file.is_file())
    assert size<=LIMIT
    return size

def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    for key,value in ((resource.RLIMIT_AS,1024*MIB),(resource.RLIMIT_CPU,45),
                      (resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,8*MIB)):
        resource.setrlimit(key,(value,value))
    available=os.statvfs(here)
    assert available.f_bavail*available.f_frsize>LIMIT+64*MIB
    result.mkdir(mode=0o700,exist_ok=True)
    app=result/'checkout'
    patchwork=result/'patchwork'
    transient=result/'transient'
    for folder in (app,patchwork,transient):
        folder.mkdir(mode=0o700,exist_ok=True)
    composition=json.loads((here/'composition.json').read_bytes())
    original=composition['native_source_manifest']
    catalog_path=feature/'evidence'/original['path']
    catalog_raw=catalog_path.read_bytes()
    assert ref(catalog_raw)=={key:original[key] for key in ('bytes','sha256')}
    catalog=json.loads(catalog_raw)
    assert len(catalog)==1631 and sum(row['bytes'] for row in catalog)<16*MIB
    changes={row['path']:row['candidate'] for row in composition['changed_files']}
    expected_paths={row['path'] for row in catalog}
    assert len(changes)==12 and len(expected_paths)==1631 and changes.keys()<=expected_paths
    for row in catalog:
        dst=app/row['path']
        dst.parent.mkdir(parents=True,exist_ok=True)
        original_bytes=source(row)
        if dst.exists():
            assert dst.read_bytes()==original_bytes
        else:
            dst.write_bytes(original_bytes)
        dst.chmod(stat.S_IMODE((repo/row['path']).stat().st_mode))
        if row['path'] in changes:
            second=patchwork/row['path']
            second.parent.mkdir(parents=True,exist_ok=True)
            if second.exists():
                assert second.read_bytes()==original_bytes
            else:
                second.write_bytes(original_bytes)
    manifest_path=result/'source-files.txt'
    manifest_path.write_text('\n'.join(sorted(expected_paths))+'\n')
    git,bash=(lookup(x) for x in ('git','bash'))
    rustfmt=json.loads((feature/'inputs/tools.json').read_bytes())['native']['rustfmt']
    fmt=rustfmt['path']
    assert sha256(Path(fmt).read_bytes()).hexdigest()==rustfmt['sha256']
    required = ('bash','python3','grep','sed','tr','sort','mktemp','cp','rm','dirname')
    paths=':'.join(dict.fromkeys(str(Path(lookup(exe)).parent) for exe in required))
    sandbox=json.loads(Path('/dev/shm/core038-transition139-handoff-retry/result.json').read_bytes())['bwrap']
    bwrap=sandbox['path']
    assert ref(Path(bwrap).read_bytes())=={key:sandbox[key] for key in ('bytes','sha256')}
    ns=[bwrap,'--unshare-all','--die-with-parent','--new-session','--clearenv','--dev','/dev',
        '--proc','/proc','--ro-bind','/nix/store','/nix/store',
        '--ro-bind',str(here),str(here),'--bind',str(app),str(app),
        '--bind',str(patchwork),str(patchwork),'--bind',str(transient),'/tmp',
        '--setenv','TMPDIR','/tmp','--setenv','PATH',paths,'--setenv','LC_ALL','C']
    receipt={'format':'core038.endpoint148-static.v1','commands':{},'files_verified':0,
             'native_execution_qualification':False,'temporary_cap_bytes':LIMIT}
    def execute(label,args,where=app,expected=(0,)):
        command=[*ns,'--chdir',str(where),'--',*args]
        run=subprocess.run(command,capture_output=True,timeout=40,stdin=subprocess.DEVNULL)
        stdout=result/(label+'.stdout')
        stderr=result/(label+'.stderr')
        stdout.write_bytes(run.stdout)
        stderr.write_bytes(run.stderr)
        receipt['commands'][label]={'exit_code':run.returncode,'argv':args,
                                    'stdout':ref(run.stdout),'stderr':ref(run.stderr)}
        print(label,run.returncode,run.stdout.decode().strip()[:300],flush=True)
        if run.returncode not in expected:
            print(run.stderr.decode()[-1500:],flush=True)
            raise RuntimeError(label)
        receipt['observed_allocated_bytes']=footprint()
    try:
        combined=str(here/'composed148.patch')
        earlier=str(here/'composed145.patch')
        reuse=str(here/'ordered-reuse.patch')
        execute('patch-direct',[git,'apply','--',combined])
        execute('patch-measured-base',[git,'apply','--',earlier],patchwork)
        execute('patch-ordered-reuse',[git,'apply','--',reuse],patchwork)
        execute('patch-format',[git,'apply','--',str(here/'format.patch')],patchwork)
        for row in catalog:
            rel=row['path']
            actual=ref((app/rel).read_bytes())
            assert actual==changes.get(rel,{key:row[key] for key in ('bytes','sha256')})
            if rel in changes:
                assert actual==ref((patchwork/rel).read_bytes())
        assert {str(p.relative_to(app)) for p in app.rglob('*') if p.is_file()}==expected_paths
        receipt['files_verified']=len(catalog)
        execute('patch-already-applied',[git,'apply','--check','--',combined],expected=(1,))
        execute('patch-check-reversed',[git,'apply','--reverse','--check','--',combined])
        execute('rustfmt',[fmt,'--check','--edition','2024','--config','skip_children=true',*sorted(changes)])
        execute('public-surface',[bash,'scripts/check-public-surface.sh'])
        execute('boundary-no-metadata',[bash,'scripts/check-boundary.sh','--no-metadata',
                                        '--files-from',str(manifest_path)])
        execute('workflows',[bash,'scripts/check-workflows.sh'])
        execute('terms',[bash,'scripts/check-terms.sh'])
        receipt['status']='source_assembly_verified'
    finally:
        (result/'result.json').write_text(json.dumps(receipt,indent=2)+'\n')

if __name__=='__main__':
    main()
