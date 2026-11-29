"""Thin production allocation adapter over the unchanged reviewed supervisor."""
import hashlib,json,os,sys
from pathlib import Path
sys.dont_write_bytecode=True
R=Path(__file__).absolute().parents[3]
sys.path.insert(0,str(R/'experiments/kernel037'))
from runner import GateRunner37,read,guarded,guard_owned_path
F=R/'specs/038-core-production-readiness'; P=Path('/var/tmp/behavior-ir-core036-v2/w039')
SHA='3109b739031b7ca3b14f98104d5d1a3f1e8b1e005d2602ebf38312e7b15f82ad'
def main():
 name=sys.argv[1]
 if not name.replace('-','').isalnum():raise ValueError('RunName')
 tools=json.loads(read(F/'inputs/tools.json')); native=tools['native']
 for item in native.values():
  path=guard_owned_path(Path(item['path']));resolved=guarded(path.resolve())
  if resolved.stat().st_size>512*1024**2:raise ValueError('ToolBinaryLimit')
  h=hashlib.sha256()
  with resolved.open('rb') as f:
   for block in iter(lambda:f.read(65536),b''):h.update(block)
  if h.hexdigest()!=item['sha256']:raise ValueError('NativeToolIdentity')
 env=dict(tools['analysis_environment'])
 env.pop('LD_LIBRARY_PATH',None);env.pop('CHARON_CACHE_DIR',None);env.pop('CHARON_TOOLCHAIN_IS_IN_PATH',None)
 schema='/nix/store/15120b86w96z11g40jksih7vmr49pqzb-python3-3.13.15-env/bin'
 base=env['PATH'].split(':')[2:]
 env.update(PATH=':'.join([schema,str(Path(native['rustc']['path']).parent),str(Path(native['cargo']['path']).parent),'/nix/store/r18v8s4xdj0qz2xxrm9fxij5xfi9galp-coreutils-full-9.11/bin']+base+os.environ.get('PATH','').split(':')),RUSTC=native['rustc']['path'],CARGO_HOME=str(P/'cargo-home'),CARGO_TARGET_DIR=str(P/'target'),TMPDIR=str(P/'tmp'),PYTHONDONTWRITEBYTECODE='1',RUST_TEST_THREADS='1',BEHAVIOR_BIN=str(P/'target/debug/behavior'),BEHAVIOR_COMMAND_DEMO_BIN=str(P/'target/consumer/debug/command-demo'),LC_ALL='C.UTF-8')
 runner=GateRunner37(profile_path=F/'inputs/profile.json',expected_sha=SHA,allocation_path=F/'inputs/allocation.json')
 runner.control_paths=(F/'inputs',R/'scripts/check-boundary.sh',R/'scripts/tests/test_check_boundary.sh',R/'crates/behavior-cli/src/lib.rs',R/'crates/behavior-cli/tests/cli_delivery.rs')
 result=runner.run(sys.argv[2:],F/'evidence'/name,env=env,wall_seconds=1800,child_kind='extended',file_limit_bytes=1024**3,incremental_storage=False)
 print(json.dumps({k:result.get(k) for k in ('exit_code','stop_reason','tree_empty','group_empty','wall_ns','outcome')},sort_keys=True))
if __name__=='__main__':main()
