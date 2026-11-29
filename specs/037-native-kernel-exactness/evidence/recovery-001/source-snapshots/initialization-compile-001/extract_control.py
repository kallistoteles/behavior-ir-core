"""Real pinned Rust extraction of the prospectively declared source controls."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
R=Path('/data/repos/behavior-ir-core-033');sys.path.insert(0,str(R/'experiments/kernel037'))
from runner import F,read,guarded
P=Path('/var/tmp/behavior-ir-core036-v2/w038')
def main():
 case=sys.argv[1];c=json.loads(read(F/'inputs/recovery-001/small-controls.json'))
 if case not in ['wrong-source','benign-source']:raise ValueError('Case')
 src=read(R/'experiments/kernel037/src/lib.rs')
 if hashlib.sha256(src).hexdigest()!=c['baseline_rust_sha256']:raise ValueError('Baseline')
 change=c['cases'][case]
 if case=='wrong-source':
  assert src.count(change['old'].encode())==1;src=src.replace(change['old'].encode(),change['new'].encode())
 else:src+=change['append'].encode()
 out=guarded(P/'controls'/case);out.mkdir(parents=True,exist_ok=False);(out/'kernel.rs').write_bytes(src);(out/'generated').mkdir()
 tools=json.loads(read(F/'inputs/tools.json'));env={**os.environ,**tools['analysis_environment'],'CARGO_HOME':str(P/'cargo-home'),'CARGO_TARGET_DIR':str(P/'target'),'CHARON_CACHE_DIR':str(P/'charon-cache'),'TMPDIR':str(P/'tmp')}
 for k in ['LD_PRELOAD','RUSTC_WRAPPER','RUSTC_WORKSPACE_WRAPPER']:env.pop(k,None)
 commands=[[tools['analysis']['charon']['path'],'rustc','--preset','aeneas','--sysroot','default','--dest-file',str(out/'kernel.llbc'),'--','--crate-type=lib','--edition=2024','--crate-name=core037_kernel',str(out/'kernel.rs')],[tools['analysis']['aeneas']['path'],'-backend','lean','-dest',str(out/'generated'),str(out/'kernel.llbc')]]
 rows=[]
 for n,cmd in enumerate(commands):
  with (out/f'command-{n}.stdout').open('xb') as stdout,(out/f'command-{n}.stderr').open('xb') as stderr:r=subprocess.run(cmd,env=env,stdout=stdout,stderr=stderr,timeout=180,check=False)
  rows.append({'argv':cmd,'exit_code':r.returncode})
  if r.returncode:raise ValueError('ActualExtractionFailed')
 (out/'result.json').write_text(json.dumps({'case':case,'source_sha256':hashlib.sha256(src).hexdigest(),'generated_sha256':hashlib.sha256(read(out/'generated/Kernel.lean')).hexdigest(),'commands':rows},sort_keys=True)+'\n')
 print(case,'actual extraction and translation complete')
if __name__=='__main__':main()
