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
from retention_io068 import sync_retained

os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
resource.setrlimit(resource.RLIMIT_AS,(8*1024**3,8*1024**3))
resource.setrlimit(resource.RLIMIT_CPU,(180,180))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
from run import select_profile,select_allocation

assert p.name=='w039' and not (p/'active-tree.json').exists()
allocation=select_allocation(f,'phase82')
allocation_check(allocation)
profile,profile_sha=select_profile(f,'core-work10g75-root6g-data3792-active')
gate=GateRunner37(profile_path=profile,expected_sha=profile_sha,allocation_path=allocation)
gate.control_paths=(f,)
usage,free=observe(gate)
forecast=dict(cache_growth=0,temporary_growth=10*1024**2,evidence_growth=128*1024,data_growth=128*1024)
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
source=p/'tmp/decimal-decoder124-guards'
source_record=json.loads((source/'result.json').read_bytes())
assert source_record['source_unchanged'] and not source_record['whole_product_complete']
for key in ['extract-guards','strict-guards']:
    cmd=source_record['commands'][key]
    assert cmd['exit_code']==0 and cmd['group_empty'] and cmd['stop_reason'] is None
bindings={Path(ref['path']).name: ref for ref in source_record['generated']}
assert checked_file(source/'decoder_guards.llbc',8*1024**2)==source_record['ir']
assert all(checked_file(Path(ref['path']),8*1024**2)==ref for ref in bindings.values())
mode=sys.argv[1]
assert mode in {'base','proof'}
label=sys.argv[2] if len(sys.argv)>2 else 'initial'
assert label.isalnum()
w=p/('tmp/decimal-guards124-'+mode+'-'+label)
w.mkdir(mode=0o700)
project=w/'project'
(project/'DecoderGuards').mkdir(mode=0o700,parents=True)
compiled=w/'compiled'
(compiled/'DecoderGuards').mkdir(mode=0o700,parents=True)
modules=['DecoderGuards/Types','DecoderGuards/Funs']
if mode=='proof':
    modules+=['DecimalGuards124','Audit124']
inputs={}
for m in modules:
    name=m+'.lean'
    short=Path(name).name
    if m in {'DecoderGuards/Types','DecoderGuards/Funs'}:
        data=(source/'generated'/short).read_bytes()
        assert hashlib.sha256(data).hexdigest()==bindings[short]['sha256']
    else:
        data=((original/'project' if m=='DecimalGuards124' else original)/short).read_bytes()
    (project/name).write_bytes(data)
    inputs[name]=hashlib.sha256(data).hexdigest()
    (project/name).chmod(0o400)
bounds=p/'tmp/decimal-decoder122-proof'
prior=json.loads((bounds/'result.json').read_bytes())
assert prior['commands']['kernel']['exit_code']==0 and prior['commands']['kernel-wrong']['exit_code']==1
assert prior['source_and_outputs_unchanged'] is True
imports=dict(prior['imported_modules'])
for build in prior['builds']:
    for name,ref in build['outputs'].items():
        path=bounds/'compiled'/name
        assert str(path)==ref['path']
        imports[str(path)]=ref
assert len(imports)==105
env=dict(os.environ,**plan['environment'])
env['LEAN_PATH']=os.pathsep.join([str(compiled),str(bounds/'compiled'),
    str(p/'tmp/decimal-payload119-replay/compiled'),str(p/'tmp/decimal-gate118-replay/compiled'),
    str(original.parent/'legacy115-bound/compiled'),str(original.parent/'proof-bound/compiled'),
    plan['environment']['LEAN_PATH']])
env['PATH']=str(sdk/'bin')
env['TMPDIR']=str(w)
def limits():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    for lim,num in [(resource.RLIMIT_AS,8*1024**3),(resource.RLIMIT_CPU,90),
                    (resource.RLIMIT_FSIZE,40*1024**2),(resource.RLIMIT_CORE,0)]:
        resource.setrlimit(lim,(num,num))
def inventory():
    rows={}
    for folder in (compiled,compiled/'DecoderGuards'):
        for path in folder.iterdir():
            if path.name in {'parameters.bin','compression_prover_key.bin'}:
                raise ValueError('Protected name in fresh local outputs')
            if path == compiled/'DecoderGuards':
                continue
            assert not path.is_symlink() and path.is_file()
            rows[str(path.relative_to(compiled))]=checked_file(path,8*1024**2)
    return rows

def sources():
    assert {name:sha(project/name) for name in inputs}==inputs
    assert all(checked_file(Path(ref['path']),8*1024**2)==ref for ref in bindings.values())
    assert checked_file(source/'decoder_guards.llbc',8*1024**2)==source_record['ir']
    assert {name:sha(bounds/'project'/name) for name in prior['sources']}==prior['sources']
    for path,ref in imports.items():
        assert checked_file(Path(path),8*1024**2)==ref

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
    assert len(compressed) <= 4 * 1024**2
    path = w / (label + '.jsonl.gz')
    with path.open('xb') as on_disk:
        on_disk.write(compressed)
        on_disk.flush()
        os.fsync(on_disk.fileno())
    assert gzip.decompress(path.read_bytes()) == raw
    return dict(raw_bytes=len(raw), raw_sha256=hashlib.sha256(raw).hexdigest(),
                gzip=checked_file(path), decoded_exact=True)

roots=[]
if mode=='proof':
    roots=json.loads((original/'roots.json').read_bytes())
builds=[]
record=dict(format='decimal124.selected-root-replay.v1',profile_sha256=profile_sha,roots=roots,
            prospective=dict(usage=usage,free=free,forecast=forecast),sources=inputs,
            original_ir=source_record['ir'],translation_receipt=checked_file(source/'result.json',65536),
            generated_inputs=bindings,builds=builds,commands=commands,imported_modules=imports,
            imported_122_sources=prior['sources'],whole_product_complete=False)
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
    if mode=='proof':
        assert (w/'compile-Audit124.stdout').read_text().count('depends on axioms:')==2
        assert 'sorryAx' not in (w/'compile-Audit124.stdout').read_text()
        sources()
        cmd = [str(sdk/'bin/leanexport'), 'Audit124', '--', *[root['declaration'] for root in roots]]
        fd = os.memfd_create('DecimalGuards124-export', os.MFD_CLOEXEC)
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
        wrong = os.memfd_create('DecimalGuards124-wrong', os.MFD_CLOEXEC)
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
    terminal=w/'result.json'
    terminal.write_text(json.dumps(record,indent=2)+'\n')
files=[terminal, *(project/name for name in inputs), *(compiled/name for name in current)]
for cmd in commands.values():
    for channel in ('stdout','stderr'):
        if channel in cmd:
            files.append(Path(cmd[channel]['path']))
for label in ('export_custody','wrong_proof'):
    if label in record:
        files.append(Path(record[label]['gzip']['path']))
sync_retained(files, [w.parent,w,project,project/'DecoderGuards',compiled,compiled/'DecoderGuards'])
