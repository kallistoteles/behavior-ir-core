"""Fresh build, root type/axiom checks and separate default-kernel controls."""
from pathlib import Path
import gzip
import hashlib
import json
import os
import resource
import signal
import subprocess
import sys

original=Path(__file__).absolute().parent
p=original.parents[4]
r=Path('/data/repos/behavior-ir-core-033')
f=r/'specs/038-core-production-readiness'
sys.path[:0]=[str(r/'experiments/transition-study036'),str(r/'experiments/kernel037'),str(f/'inputs')]
from kernel_export_v2 import validate_export
from kernel_literal_replay_v2 import wrong_root_proof
from admission_native081 import checked_file
from guarded_storage079 import observe,admit
from runner import GateRunner37,allocation_check
from run import select_profile,select_allocation

assert p.name=='w039' and not (p/'active-tree.json').exists()
allocation=select_allocation(f,'phase82')
allocation_check(allocation)
profile,profile_sha=select_profile(f,'core-work10g75-root6g-data3792-active')
gate=GateRunner37(profile_path=profile,expected_sha=profile_sha,allocation_path=allocation)
gate.control_paths=(f,)
usage,free=observe(gate)
forecast=dict(cache_growth=1024**2,temporary_growth=24*1024**2,evidence_growth=128*1024,data_growth=128*1024)
admit(gate.limits,usage,free,**forecast)

plan=json.loads((p/'native-stdlib105-admission003/plan.json').read_bytes())
sdk=Path(plan['sdk'])
expected_exporter=next(t for t in plan['checker_configuration']['tools'] if t['path']==str(sdk/'bin/leanexport'))
observed_exporter=checked_file(sdk/'bin/leanexport')
assert {k:observed_exporter[k] for k in ('path','sha256')}==expected_exporter
qualified=json.loads((p/'stdmap091-proof-reused001/replay-tool.json').read_bytes())
binary=Path(qualified['binary']['path'])
assert str(binary)==str(p/'stdmap091-proof-checked001/compiled/kernel-literal-replay')
assert checked_file(binary)==qualified['binary']
sha=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
prior=p/'tmp/decimal-coefficient117-replay'
w=p/'tmp/decimal-gate118-replay'
w.mkdir(mode=0o700)
project=w/'project'
(project/'DecimalCoefficient').mkdir(mode=0o700,parents=True)
compiled=w/'compiled'
(compiled/'DecimalCoefficient').mkdir(mode=0o700,parents=True)
modules=['DecimalCoefficient/Types','DecimalCoefficient/Funs','DecimalMagnitude117',
         'DecimalCoefficientStep117','DecimalCoefficientModel117','DecimalGateBridge118','Audit118']
inputs={}
for m in modules:
    name=m+'.lean'
    if m == 'Audit118':
        src = original / name
    elif m == 'DecimalGateBridge118':
        src = original / 'project' / name
    else:
        src = prior / 'project' / name
    data = src.read_bytes()
    (project / name).write_bytes(data)
    inputs[name] = hashlib.sha256(data).hexdigest()
    (project / name).chmod(0o400)
previous_replay=json.loads((prior/'result.json').read_bytes())
assert all(inputs[name]==previous_replay['sources'][name] for name in inputs
           if name not in {'DecimalGateBridge118.lean','Audit118.lean'})
tr=json.loads((original.parent/'precise117b/translation/result.json').read_bytes())
assert tr['commands']['aeneas-105']['exit_code']==0
for m in ['Types.lean','Funs.lean']:
    assert inputs['DecimalCoefficient/'+m]==tr['generated_files'][m]
imports={}
for version in ['proof-bound','legacy115-bound']:
    q=original.parent/version
    previous=json.loads((q/'result.json').read_bytes())
    for build in previous['builds']:
        for name,ref in build['outputs'].items():
            path=q/'compiled'/name
            assert str(path)==ref['path']
            imports[str(path)]=ref
assert len(imports)==50
env=dict(os.environ,**plan['environment'])
env['LEAN_PATH']=os.pathsep.join([str(compiled),str(original.parent/'legacy115-bound/compiled'),
                                  str(original.parent/'proof-bound/compiled'),plan['environment']['LEAN_PATH']])
env['PATH']=str(sdk/'bin')
env['TMPDIR']=str(w)
def limits():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    for lim,num in [(resource.RLIMIT_AS,8*1024**3),(resource.RLIMIT_CPU,90),
                    (resource.RLIMIT_FSIZE,40*1024**2),(resource.RLIMIT_CORE,0)]:
        resource.setrlimit(lim,(num,num))
def inventory():
    rows={}
    for folder in (compiled,compiled/'DecimalCoefficient'):
        for path in folder.iterdir():
            if path.name in {'parameters.bin','compression_prover_key.bin'}:
                raise ValueError('Protected name in fresh local outputs')
            if path==compiled/'DecimalCoefficient':
                continue
            assert not path.is_symlink() and path.is_file()
            rows[str(path.relative_to(compiled))]=checked_file(path,8*1024**2)
    return rows
def sources():
    assert {name:sha(project/name) for name in inputs}==inputs
    for target,ref in imports.items():
        assert checked_file(Path(target),8*1024**2)==ref

commands={}
def process(argv, stdout, stderr, pass_fds=(), timeout=100):
    proc = subprocess.Popen(
        argv, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, cwd=project,
        env=env, preexec_fn=limits, start_new_session=True, pass_fds=pass_fds,
    )
    try:
        try:
            code = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            code = proc.wait()
    finally:
        try:
            os.killpg(proc.pid, 0)
        except ProcessLookupError:
            pass
        else:
            os.killpg(proc.pid, signal.SIGKILL)
            raise RuntimeError(f'Unclosed process group {proc.pid}')
    return code

def run(label, argv, pass_fds=()):
    out = w / (label + '.stdout')
    err = w / (label + '.stderr')
    with out.open('xb') as stdout, err.open('xb') as stderr:
        code = process(argv, stdout, stderr, pass_fds=pass_fds)
    print(label, code, out.stat().st_size, flush=True)
    if code:
        print(out.read_text()[-2500:], err.read_text()[-2000:], flush=True)
    commands[label] = dict(argv=argv, exit_code=code, stdout=checked_file(out),
                           stderr=checked_file(err), group_empty=True)
    return code, out

def retain(label, raw):
    compressed = gzip.compress(raw, mtime=0)
    assert len(compressed) <= 8 * 1024**2
    path = w / (label + '.jsonl.gz')
    with path.open('xb') as on_disk:
        on_disk.write(compressed)
        on_disk.flush()
        os.fsync(on_disk.fileno())
    assert gzip.decompress(path.read_bytes()) == raw
    return dict(raw_bytes=len(raw), raw_sha256=hashlib.sha256(raw).hexdigest(),
                gzip=checked_file(path), decoded_exact=True)

roots=[
    dict(id='parse_legacy_gate', declaration='DecimalGateBridge118.parse_legacy_gate',
         expected_type='∀ (bytes : List Aeneas.Std.U8), (DecimalCoefficientModel117.parseModel bytes).isSome = true ↔ DecimalLegacy115.legacyGate bytes'),
    dict(id='text_source_gate', declaration='DecimalGateBridge118.text_source_gate',
         expected_type='∀ (text : Aeneas.Std.Str) (cs : List Char), text.val = DecimalScalar115.encoding cs → ∃ r, decimal_coefficient.parse_coefficient text = Aeneas.Std.Result.ok r ∧ (r.isSome = true ↔ DecimalSourceRules115.sourceGate cs)'),
]
builds=[]
record=dict(format='decimal118.selected-root-replay.v1',profile_sha256=profile_sha,roots=roots,
            prospective=dict(usage=usage,free=free,forecast=forecast),sources=inputs,
            imported_modules=imports,builds=builds,commands=commands,whole_product_complete=False)
current=inventory()
assert not current
try:
    lean=sdk/'bin/lean'
    assert sha(lean)==plan['lean']['sha256']
    for module in modules:
        sources()
        assert inventory()==current
        label='compile-'+module.replace('/','-')
        args=[str(lean),'-DwarningAsError=true','-j1','-s131072','-M4096','-R',str(project),'-o',
              str(compiled/(module+'.olean')),str(project/(module+'.lean'))]
        code,_=run(label,args)
        assert code==0
        updated=inventory()
        assert all(updated[n]==v for n,v in current.items())
        added={n for n in updated if n not in current}
        valid={module+suffix for suffix in ['.olean','.olean.private','.olean.server',
                                            '.olean.hash','.olean.private.hash','.olean.server.hash','.ir','.ir.sig']}
        assert module+'.olean' in added and added<=valid
        builds.append(dict(module=module,outputs={n:updated[n] for n in sorted(added)}))
        current=updated
    assert (w/'compile-Audit118.stdout').read_text().count('depends on axioms:')==2
    assert 'sorryAx' not in (w/'compile-Audit118.stdout').read_text()
    sources()
    cmd = [str(sdk/'bin/leanexport'), 'Audit118', '--', *[root['declaration'] for root in roots]]
    fd = os.memfd_create('DecimalGate118-export', os.MFD_CLOEXEC)
    with os.fdopen(fd, 'w+b') as export:
        err = w / 'export.stderr'
        with err.open('xb') as stderr:
            code = process(cmd, export, stderr)
        commands['export'] = dict(argv=cmd, exit_code=code, stderr=checked_file(err), group_empty=True)
        assert code == 0 and not err.stat().st_size and inventory() == current
        export.seek(0)
        raw = export.read(40*1024**2 + 1)
        assert 0 < len(raw) <= 40*1024**2
        policy = validate_export(raw, roots)
        record['export_policy'] = policy
        record['export_custody'] = retain('export', raw)
        export.seek(0)
        code, out = run('kernel', [str(binary), f'/proc/self/fd/{fd}'], (fd,))
        assert code == 0 and 'fresh default kernel accepts' in out.read_text()
    bad = wrong_root_proof(raw, policy, roots)
    validate_export(bad, roots)
    wrong = os.memfd_create('DecimalGate118-wrong', os.MFD_CLOEXEC)
    with os.fdopen(wrong, 'w+b') as negative:
        negative.write(bad)
        negative.flush()
        negative.seek(0)
        record['wrong_proof'] = retain('wrong-root', bad)
        code, out = run('kernel-wrong', [str(binary), f'/proc/self/fd/{wrong}'], (wrong,))
        assert code == 1 and 'fresh default kernel rejects' in out.read_text() and 'mismatch' in out.read_text()

finally:
    sources()
    assert inventory()==current
    record['source_and_outputs_unchanged']=True
    (w/'result.json').write_text(json.dumps(record,indent=2)+'\n')
