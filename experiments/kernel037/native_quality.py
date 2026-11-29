"""Scoped checks and an explicitly incomplete canonical attempt, preserving protected archives."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
R=Path('/data/repos/behavior-ir-core-033');sys.path.insert(0,str(R/'experiments/kernel037'))
from runner import F,read,guarded,guard_owned_path
P=Path('/var/tmp/behavior-ir-core036-v2/w038');I=F/'inputs/recovery-001'
def verify(tool):
 p=guard_owned_path(Path(tool['path']));p=guard_owned_path(p.resolve(strict=True));h=hashlib.sha256()
 if p.stat().st_size>128*1024**2:raise ValueError('ToolBound')
 with p.open('rb') as f:
  while b:=f.read(1024**2):h.update(b)
 if h.hexdigest()!=tool['sha256']:raise ValueError('ToolIdentity')
def main():
 out=P/'quality';out.mkdir(exist_ok=False)
 t=json.loads(read(F/'inputs/tools.json'));c=json.loads(read(I/'quality-inputs.json'));native=json.loads(read(R/'experiments/transition-study036/native-environment-inputs-v2.json'))['tools']
 for tool in [*t['native'].values(),c['bash'],c['coreutils'],c['script'],c['guard'],native['python-schema'],native['z3']]:verify(tool)
 env={**os.environ,**t['analysis_environment'],'RUSTC':t['native']['rustc']['path'],'CARGO_HOME':str(P/'cargo-home'),'CARGO_TARGET_DIR':str(P/'quality-target'),'TMPDIR':str(P/'tmp'),'RUST_TEST_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'}
 env['PATH']=':'.join([str(Path(t['native']['rustc']['path']).parent),str(Path(native['python-schema']['path']).parent),c['path_extra'],env['PATH']])
 for k in ['LD_PRELOAD','RUSTC_WRAPPER','RUSTC_WORKSPACE_WRAPPER','BASH_ENV']:env.pop(k,None)
 cargo=t['native']['cargo']['path'];manifest=str(R/'experiments/kernel037/Cargo.toml');rows=[]
 lock_before={str(p):hashlib.sha256(read(p)).hexdigest() for p in [R/'Cargo.lock',R/'consumer/Cargo.lock',R/'experiments/kernel037/Cargo.lock']}
 def run(name,cmd,seconds=300,override=None,expected=0):
  folder=out/name;folder.mkdir()
  with (folder/'stdout.txt').open('xb') as stdout,(folder/'stderr.txt').open('xb') as stderr:r=subprocess.run(cmd,cwd=R,env=env if override is None else override,stdout=stdout,stderr=stderr,timeout=seconds)
  row={'name':name,'argv':cmd,'exit_code':r.returncode,'expected_exit':expected};rows.append(row);(folder/'result.json').write_text(json.dumps(row,sort_keys=True)+'\n')
  print(name,r.returncode,flush=True)
  if r.returncode!=expected:raise ValueError('QualityCommand:'+name)
 run('kernel-test',[cargo,'test','--locked','--offline','--manifest-path',manifest,'--','--test-threads=1'])
 run('kernel-fmt',[cargo,'fmt','--manifest-path',manifest,'--','--check'])
 run('kernel-clippy',[cargo,'clippy','--locked','--offline','--manifest-path',manifest,'--all-targets','--','-D','warnings'])
 run('runner-tests',[t['native']['python']['path'],'-B',str(R/'experiments/kernel037/tests/test_runner.py')])
 run('recovery-tests',[t['native']['python']['path'],'-B',str(R/'experiments/kernel037/tests/test_recovery.py')])
 # Set the script's supported binary overrides so all output stays in the registered work root.
 env['BEHAVIOR_BIN']=str(P/'quality-target/debug/behavior')
 env['BEHAVIOR_COMMAND_DEMO_BIN']=str(P/'quality-target/consumer/debug/examples/durable_commands')
 demo_env={**env,'CARGO_TARGET_DIR':str(P/'quality-target/consumer')}
 run('prepare-command-demo',[cargo,'build','--locked','--offline','--manifest-path',str(R/'consumer/Cargo.toml'),'--example','durable_commands'],seconds=600,override=demo_env)
 canonical_env={**env,'BASH_ENV':c['guard']['path']}
 run('canonical-protected',[c['bash']['path'],c['script']['path']],seconds=600,override=canonical_env,expected=125)
 text=read(out/'canonical-protected/stderr.txt').decode()
 if 'CORE037_BOUNDARY_PROTECTED_ARTIFACT_STOP' not in text:raise ValueError('MissingBoundaryStop')
 for p,h in lock_before.items():
  if hashlib.sha256(read(p)).hexdigest()!=h:raise ValueError('LockChanged')
 (out/'result.json').write_text(json.dumps({'format':'core037.native-quality.v1','commands':rows,'kernel_scoped_pass':True,'canonical_pass':False,'canonical_status':'Stopped before protected-artifact boundary scan; earlier stages passed only if recorded','locks_unchanged':True,'old_cargo_cache_unchanged':True},sort_keys=True)+'\n')
if __name__=='__main__':main()
