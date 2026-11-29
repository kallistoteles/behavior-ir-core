"""Serial continuation driver over the existing unchanged V2 process monitor."""
import hashlib,json,os,sys
from pathlib import Path
sys.dont_write_bytecode=True
from runner import R,F,read,guarded,GateRunner37
P=Path('/var/tmp/behavior-ir-core036-v2/w038')
I=F/'inputs/recovery-001'; A=F/'evidence/recovery-001'
def main():
 name,mode=sys.argv[1:3]
 if not name.replace('-','').isalnum():raise ValueError('Name')
 tools=json.loads(read(F/'inputs/tools.json'));install=json.loads(read(I/'install.json'))
 base=P/'steps'/name;base.mkdir(parents=True,exist_ok=False)
 rows=[]
 for p in sorted((R/'experiments/kernel037').rglob('*')):
  guarded(p)
  if not p.is_file() or '__pycache__' in p.parts:continue
  b=read(p);rel=p.relative_to(R/'experiments/kernel037');dst=base/'source'/rel;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b)
  rows.append({'path':str(rel),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
 index=A/(name+'-source.json');index.write_text(json.dumps({'format':'core037.recovery-source.v1','root':str(base/'source'),'files':rows},sort_keys=True)+'\n');b=read(index)
 ref={'root_id':'repository','path':str(index.relative_to(R)),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
 env={**os.environ,**tools['analysis_environment'],**tools['lean_environment'],'TMPDIR':str(P/'tmp'),'PYTHONDONTWRITEBYTECODE':'1','CARGO_HOME':str(P/'cargo-home'),'CARGO_TARGET_DIR':str(P/'target')}
 for key in ['LD_PRELOAD','RUSTC_WRAPPER','RUSTC_WORKSPACE_WRAPPER']:env.pop(key,None)
 sdk=Path(tools['sdk']) if mode=='red' else P/'sdk/lean-4.36.0-rc2-linux'
 if mode=='install':argv=[tools['native']['python']['path'],'-B',str(base/'source/recover_sdk.py')]
 elif mode in ['red','lean']:
  from nonpos_lean_probe_v2 import dependency_library_paths
  project=P/'project';compiled=P/'compiled';project.mkdir(exist_ok=True);compiled.mkdir(exist_ok=True)
  module='Kernel' if mode=='red' else sys.argv[3]
  if module=='Kernel':(project/'Kernel.lean').write_bytes(read(F/'evidence/extraction-final/Kernel.lean'))
  if mode!='red':
   env['LD_LIBRARY_PATH']=str(sdk/'lib/lean')+':'+str(sdk/'lib')+':'+tools['lean_environment']['LD_LIBRARY_PATH']
  env['LEAN_SYSROOT']=str(sdk);env['LEAN_PATH']=os.pathsep.join(map(str,[compiled,Path(tools['backend'])/'.lake/build/lib/lean',*dependency_library_paths(Path(tools['backend']))]))
  out=compiled/(module+'.olean');out.parent.mkdir(parents=True,exist_ok=True)
  argv=[str(sdk/'bin/lean'),'-j1','-s131072','-M4096','-R',str(project),'-o',str(out),str(project/(module+'.lean'))]
  os.chdir(tools['backend'])
 elif mode=='cache':argv=[tools['native']['python']['path'],'-B',str(base/'source/prepare_native_cache.py')]
 elif mode=='quality':argv=[tools['native']['python']['path'],'-B',str(base/'source/native_quality.py')]
 elif mode=='extract-control':argv=[tools['native']['python']['path'],'-B',str(base/'source/extract_control.py'),*sys.argv[3:]]
 elif mode=='proof':argv=[tools['native']['python']['path'],'-B',str(base/'source/check_recovery_proof.py'),*sys.argv[3:]]
 else:raise ValueError('Mode')
 runner=GateRunner37(profile_path=I/'profile.json',expected_sha=install['profile_sha256'],allocation_path=I/'allocation.json',repair=not (A/'small-proof-accepted.json').exists())
 result=runner.run(argv,A/name,env=env,wall_seconds=900,lean=mode in ['lean','red','proof'],file_limit_bytes=1024**3,stack_mib=128,incremental_storage=(mode != "proof"))
 print(json.dumps({k:result.get(k) for k in ['record_id','exit_code','stop_reason','tree_empty','wall_ns']}))
if __name__=='__main__':main()
