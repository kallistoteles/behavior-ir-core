"""Real pinned Rust extraction of the prospectively declared source controls."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
R=Path('/data/repos/behavior-ir-core-033');sys.path.insert(0,str(R/'experiments/kernel037'))
from runner import F,read,guarded
P=Path('/var/tmp/behavior-ir-core036-v2/w038')
def main():
 case=sys.argv[1];c=json.loads(read(F/'inputs/recovery-001/small-controls.json'))
 core=json.loads(read(F/'inputs/recovery-001/core-controls.json'))
 if case not in ['wrong-source','benign-source'] and case not in core['cases']:raise ValueError('Case')
 src=read(R/'experiments/kernel037/src/lib.rs')
 if hashlib.sha256(src).hexdigest()!=c['baseline_rust_sha256']:raise ValueError('Baseline')
 change=c['cases'][case] if case in ['wrong-source','benign-source'] else core['cases'][case]
 if 'old' in change:
  assert src.count(change['old'].encode())==1;src=src.replace(change['old'].encode(),change['new'].encode())
 else:src+=change['append'].encode()
 out=guarded(P/'controls'/case);out.mkdir(parents=True,exist_ok=False);(out/'kernel.rs').write_bytes(src);(out/'generated').mkdir()
 tools=json.loads(read(F/'inputs/tools.json'));env={**os.environ,**tools['analysis_environment'],'CARGO_HOME':str(P/'cargo-home'),'CARGO_TARGET_DIR':str(P/'target'),'CHARON_CACHE_DIR':str(P/'charon-cache'),'TMPDIR':str(P/'tmp')}
 for k in ['LD_PRELOAD','RUSTC_WRAPPER','RUSTC_WORKSPACE_WRAPPER']:env.pop(k,None)
 commands=[[tools['analysis']['charon']['path'],'rustc','--preset','aeneas','--sysroot','default','--dest-file',str(out/'kernel.llbc'),'--','--crate-type=lib','--edition=2024','--crate-name=core037_kernel',str(out/'kernel.rs')],[tools['analysis']['aeneas']['path'],'-backend','lean','-dest',str(out/'generated'),str(out/'kernel.llbc')]]
 # Exercise exactly these source bytes with the stable compiler and the actual integration tests.
 crate=out/'native';(crate/'src').mkdir(parents=True);(crate/'tests').mkdir()
 for rel in ['Cargo.toml','Cargo.lock','tests/contract.rs']:
  dest=crate/rel;dest.write_bytes(read(R/'experiments/kernel037'/rel))
 (crate/'src/lib.rs').write_bytes(src)
 native_env={**env,'RUSTC':tools['native']['rustc']['path'],'PATH':str(Path(tools['native']['rustc']['path']).parent)+':'+env['PATH'],'CARGO_TARGET_DIR':str(P/'control-target')}
 native_cmd=[tools['native']['cargo']['path'],'test','--locked','--offline','--manifest-path',str(crate/'Cargo.toml'),'--message-format=json','--','--test-threads=1']
 with (out/'native.stdout').open('xb') as stdout,(out/'native.stderr').open('xb') as stderr:native=subprocess.run(native_cmd,env=native_env,stdout=stdout,stderr=stderr,timeout=180)
 expected_native=0 if case in ['benign-source','benign-core'] else 101
 log=read(out/'native.stdout').decode()
 if native.returncode!=expected_native or 'running 13 tests' not in log or ('test result: ok. 13 passed' if expected_native==0 else 'test result: FAILED.') not in log:raise ValueError('NativeControlUnexpected')
 executable=None
 for line in log.splitlines():
  if line.startswith('{'):
   row=json.loads(line)
   if row.get('reason')=='compiler-artifact' and row.get('target',{}).get('name')=='contract':executable=row.get('executable')
 if executable is None:raise ValueError('NativeExecutableMissing')
 executable=guarded(executable);binary=read(executable);binary_sha=hashlib.sha256(binary).hexdigest();(out/'native-contract-test').write_bytes(binary)
 rows=[{'argv':native_cmd,'exit_code':native.returncode,'test_binary_sha256':binary_sha,'semantic_test_outcome_matched':True}]
 for n,cmd in enumerate(commands):
  with (out/f'command-{n}.stdout').open('xb') as stdout,(out/f'command-{n}.stderr').open('xb') as stderr:r=subprocess.run(cmd,env=env,stdout=stdout,stderr=stderr,timeout=180,check=False)
  rows.append({'argv':cmd,'exit_code':r.returncode})
  if r.returncode:raise ValueError('ActualExtractionFailed')
 (out/'result.json').write_text(json.dumps({'case':case,'source_sha256':hashlib.sha256(src).hexdigest(),'generated_sha256':hashlib.sha256(read(out/'generated/Kernel.lean')).hexdigest(),'commands':rows},sort_keys=True)+'\n')
 print(case,'actual extraction and translation complete')
if __name__=='__main__':main()
