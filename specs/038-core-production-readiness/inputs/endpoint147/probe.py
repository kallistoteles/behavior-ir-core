"""Link and run the paired GovernanceCandidate comparison after scoped admission."""
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import time

MIB = 1024**2
repo = Path('/data/repos/behavior-ir-core-033')
feature = repo / 'specs/038-core-production-readiness'
evidence = feature / 'evidence'
inputs = Path(__file__).absolute().parent
profile = Path('/dev/shm/core038-endpoint145-inputs/profile.json')
build = Path('/dev/shm/core038-endpoint147-build')
work = Path('/dev/shm/core038-endpoint147-probe')
prior = Path('/dev/shm/core038-endpoint145-build')
sys.path[:0] = [str(repo/'experiments/kernel037'), str(feature/'inputs'),
               '/dev/shm/core038-replay144-inputs']
from runner import read, guarded, GateRunner37, allocation_check
from run import select_profile, select_allocation
from guarded_storage079 import footprints, observe, admit
from admission_native081 import checked_file
from source_manifest import verify
from retain import active_ram

def load(path):
    return json.loads(read(guarded(path)))

scope = load(profile)
allocation = select_allocation(feature, scope['allocation'])
base_profile, digest = select_profile(feature, scope['base_profile'])
assert digest == scope['preserved_base_sha256']
gate = GateRunner37(profile_path=base_profile, expected_sha=digest, allocation_path=allocation)
os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
for kind, maximum in [(resource.RLIMIT_AS, scope['address_space_bytes']),
                      (resource.RLIMIT_CPU, 180), (resource.RLIMIT_CORE, 0),
                      (resource.RLIMIT_FSIZE, 16*MIB)]:
    resource.setrlimit(kind, (maximum, maximum))

subject = load(build/'result.json')
assert subject['status']=='passed'
assert all(c['exit_code']==0 and c['group_empty'] and c['stop_reason'] is None
           for c in subject['commands'].values())
assert checked_file(profile,MIB)==subject['diagnostic_profile']
baseline = load(prior/'result.json')
assert baseline['status']=='passed'
assert subject['source_manifest']==baseline['source_manifest']
native = verify(repo, evidence, subject['source_manifest'])
assert len(native)==1631
tools = load(feature/'inputs/tools.json')['native']
cpu = tools['rustc']['path']
cc = tools['cc']['path']
assert cpu==subject['compiler']['path'] and cc==subject['linker']['path']
artifacts = {k:subject['artifacts'][k] for k in ('behavior_core','behavior_verify')}
ref_json, = (r for p,r in baseline['bindings'].items() if
             Path(p).name.startswith('libserde_json-') and p.endswith('.rlib'))
artifacts['serde_json'] = ref_json
for artifact in artifacts.values():
    assert checked_file(Path(artifact['path']),32*MIB)==artifact

known = active_ram()
for name in ('core038-replay144','core038-replay144-retry','core038-replay144-probe',
             'core038-endpoint145-inputs','core038-endpoint145-build','core038-endpoint145-matrix',
             'core038-endpoint145-control','core038-endpoint145-publication','core038-endpoint146-inputs',
             'core038-endpoint146-baseline','core038-endpoint146-build','core038-endpoint146-instrumented',
             'core038-endpoint147-inputs','core038-endpoint147-build',
             'core038-endpoint147-baseline','core038-endpoint147-candidate'):
    path=guarded(Path('/dev/shm')/name)
    if path.exists():
        known[name]=path
usage, free = observe(gate)
maximum = 16*MIB
charged = {**usage, 'temporary':usage['temporary']+sum(footprints(known).values())}
admit({**gate.limits,'root_admission_bytes':scope['root_free_floor_bytes'],
       'temporary_bytes':gate.limits['temporary_bytes']+scope['temporary_increase_bytes']},
      charged,free,temporary_growth=maximum)

fixture_evidence = load(inputs/'fixtures.json')
fixture_list = []
for name in ('finish-support.json','activate-support.json','migration-candidate.json'):
    actual = checked_file(inputs/'fixtures'/name, MIB)
    expected = fixture_evidence[name]
    assert (actual['bytes'],actual['sha256'])==(expected['bytes'],expected['sha256'])
    fixture_list.append(actual)
work.mkdir(mode=0o700)
typed = load(Path('/dev/shm/core038-transition139-handoff-retry/result.json'))
bwrap = typed['bwrap']
assert checked_file(Path(bwrap['path']),2*MIB)==bwrap
deps = Path(ref_json['path']).parent
mounts = {Path(r['path']).parent for r in artifacts.values()} | {inputs}
sandbox = [bwrap['path'],'--unshare-all','--die-with-parent','--new-session','--clearenv',
           '--dev','/dev','--proc','/proc','--ro-bind','/nix/store','/nix/store']
for directory in sorted(mounts):
    sandbox += ['--ro-bind',str(directory),str(directory)]
sandbox += ['--bind',str(work),str(work),'--chdir',str(work),
            '--setenv','TMPDIR',str(work),'--setenv','TZ','UTC','--']
source=checked_file(inputs/'compare.rs',MIB)
program=work/'compare'
command = [cpu,'--edition=2024','--crate-name','compare147',source['path'],
           '-C','opt-level=3','-C','overflow-checks=on','-C','strip=debuginfo',
           '-Clinker='+cc,'-o',str(program)]
for directory in sorted(mounts - {inputs}):
    command += ['-Ldependency='+str(directory)]
for name, artifact in artifacts.items():
    command += ['--extern',f'{name}={artifact["path"]}']

receipt = {
    'format':'core038.endpoint147-probe.v1', 'scope':'isolated paired Verify component',
    'allocation':checked_file(allocation,MIB), 'profile':checked_file(profile,MIB),
    'build':checked_file(build/'result.json',MIB), 'program_source':source,
    'artifacts':artifacts, 'fixtures':fixture_list, 'commands':{},
    'canonical_qualification':False,
}
(work/'prospective.json').write_text(json.dumps(receipt,indent=2)+'\n')

def execute(label, arguments):
    args=sandbox+arguments
    paths=[work/(label+suffix) for suffix in ('.stdout','.stderr')]
    started=time.monotonic()
    stop=None
    with paths[0].open('xb') as stdout, paths[1].open('xb') as stderr:
        proc=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,start_new_session=True)
        while proc.poll() is None:
            try:
                allocation_check(allocation)
                if footprints({'probe':work})['probe']>maximum-2*MIB or time.monotonic()-started>150:
                    raise ValueError('ProbeBudget')
                for path, floor in ((Path('/'),scope['root_free_floor_bytes']),
                                    (repo,gate.limits['data_stop_bytes']),(work,64*MIB)):
                    fs=os.statvfs(path)
                    if fs.f_bavail*fs.f_frsize<floor:
                        raise ValueError('PhysicalFreeFloor')
                available=next(line for line in Path('/proc/meminfo').read_text().splitlines()
                               if line.startswith('MemAvailable:'))
                if int(available.split()[1])*1024<gate.limits['host_available_stop_bytes']:
                    raise ValueError('HostMemoryFloor')
            except BaseException as error:
                stop=f'{type(error).__name__}:{error}'
                try:
                    os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError:
                    pass
                break
            time.sleep(.2)
        code=proc.wait(timeout=5)
    try:
        os.killpg(proc.pid,0)
    except ProcessLookupError:
        empty=True
    else:
        empty=False
        os.killpg(proc.pid,signal.SIGKILL)
    receipt['commands'][label]=dict(argv=args,exit_code=code,group_empty=empty,stop_reason=stop,
                                     stdout=checked_file(paths[0],MIB),stderr=checked_file(paths[1],MIB))
    assert code==0 and empty and stop is None
    return paths[0]

receipt['status']='incomplete'
try:
    execute('compile', command)
    receipt['binary']=checked_file(program,16*MIB)
    output=load(execute('compare',[str(program),str(inputs/'fixtures')]))
    assert len(output['controls'])==15
    assert len(output['finish'])==len(output['activate'])==7
    receipt.update(status='passed',comparison=output)
finally:
    assert verify(repo,evidence,subject['source_manifest'])==native
    for artifact in [*artifacts.values(),*fixture_list,source,receipt['build']]:
        assert checked_file(Path(artifact['path']),32*MIB)==artifact
    with (work/'result.json').open('x') as out:
        json.dump(receipt,out,indent=2)
        out.flush()
        os.fsync(out.fileno())
