"""Run three fixture consumers on the exact hosted checkout, with scratch writes isolated."""
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import shutil
import subprocess

HERE=Path(__file__).absolute().parent
REPO=Path('/data/repos/behavior-ir-core-033')
CANDIDATE=Path('/dev/shm/core038-endpoint148-inputs/static-formatted/checkout')
WORK=HERE/'local-fixture-check'
CHECKOUT=WORK/'checkout'
TMP=WORK/'tmp'
LIMIT=48*1024**2
BLOCKED={'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'}
def ref(body):
    return {'size':len(body),'sha256':sha256(body).hexdigest()}

def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    limit=1024**3
    for kind,n in ((resource.RLIMIT_AS,limit),(resource.RLIMIT_CPU,90),
                   (resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,8*1024**2)):
        resource.setrlimit(kind,(n,n))
    storage=os.statvfs(HERE)
    assert storage.f_bavail*storage.f_frsize>LIMIT+64*1024**2
    for p in (WORK,CHECKOUT,TMP):
        p.mkdir(mode=0o700)
    bound=json.loads((HERE/'remote-native.json').read_bytes())
    fixtures=json.loads((HERE/'test-fixtures.json').read_bytes())
    inputs=[]
    for row in bound['entries']:
        base=REPO if row['path'] in bound['extra_ci_inputs'] else CANDIDATE
        inputs.append((base,row['path'],row['mode'],row['candidate']))
    for row in fixtures:
        inputs.append((REPO,row['path'],row['mode'],{'size':row['bytes'],'sha256':row['sha256']}))
    assert len(inputs)==1682
    for base,rel,mode,expected in inputs:
        p=Path(rel)
        assert not p.is_absolute() and '..' not in p.parts and not BLOCKED.intersection(p.parts)
        source=base/p
        assert source.is_file() and not source.is_symlink()
        body=source.read_bytes()
        assert ref(body)=={k:expected[k] for k in ('size','sha256')}
        dest=CHECKOUT/p
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(body)
        dest.chmod(0o755 if mode=='100755' else 0o644)
    typed=json.loads(Path('/dev/shm/core038-transition139-handoff-retry/result.json').read_bytes())
    bwrap=typed['bwrap']['path']
    assert sha256(Path(bwrap).read_bytes()).hexdigest()==typed['bwrap']['sha256']
    tools={name:str(Path(shutil.which(name)).resolve()) for name in
           ['git','bash','env','mkdir','cp','rm','dirname','chmod','readlink','mktemp']}
    assert all(v.startswith('/nix/store/') for v in tools.values())
    python='/nix/store/15120b86w96z11g40jksih7vmr49pqzb-python3-3.13.15-env/bin/python3'
    path=':'.join(dict.fromkeys([str(Path(python).parent),*[str(Path(v).parent) for v in tools.values()]]))
    sandbox=[bwrap,'--unshare-all','--die-with-parent','--new-session','--clearenv','--dev','/dev',
             '--proc','/proc','--ro-bind','/nix/store','/nix/store',
             '--ro-bind',tools['env'],'/usr/bin/env','--ro-bind',tools['bash'],'/bin/bash',
             '--ro-bind',tools['bash'],'/bin/sh','--bind',str(CHECKOUT),str(CHECKOUT),
             '--bind',str(TMP),'/tmp','--chdir',str(CHECKOUT),
             '--setenv','TMPDIR','/tmp','--setenv','HOME','/tmp','--setenv','PATH',path,
             '--setenv','PYTHONDONTWRITEBYTECODE','1','--setenv','GIT_CONFIG_NOSYSTEM','1','--',
            ]
    checks=[
        ('git-init',[tools['git'],'init','-q']),
        ('git-index',[tools['git'],'add','--all']),
        ('core029',[python,'-B','-m','unittest','discover','-s',
                    'specs/029-incremental-global-validation/benchmarks','-p','test_*.py']),
        ('core031',[tools['bash'],'scripts/tests/test_core031_research.sh']),
        ('state-determinism-harness',[tools['bash'],'scripts/tests/test_resulting_state_determinism.sh']),
    ]
    outputs=[]
    for name,args in checks:
        p=subprocess.run(sandbox+args,stdin=subprocess.DEVNULL,capture_output=True,timeout=60)
        (WORK/(name+'.stdout')).write_bytes(p.stdout)
        (WORK/(name+'.stderr')).write_bytes(p.stderr)
        outputs.append(dict(name=name,rc=p.returncode,stdout=ref(p.stdout),stderr=ref(p.stderr)))
        print(name,p.returncode,p.stdout[-220:].decode(errors='replace'),p.stderr[-700:].decode(errors='replace'),flush=True)
        assert sum(p.lstat().st_blocks*512 for p in WORK.rglob('*') if p.is_file())<LIMIT
    for base,rel,mode,expected in inputs:
        assert ref((CHECKOUT/rel).read_bytes())=={k:expected[k] for k in ('size','sha256')}
    (WORK/'result.json').write_text(json.dumps({'format':'core038.endpoint149-fixture-consumers.v1',
        'outputs':outputs,'files_verified':len(inputs),'native_execution':False},indent=2)+'\n')

if __name__=='__main__':
    main()
