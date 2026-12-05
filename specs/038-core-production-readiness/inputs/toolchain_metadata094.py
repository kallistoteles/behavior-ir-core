"""Read-only metadata evaluation of an existing local Nixpkgs source tree."""
import hashlib,json,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');W=P/'toolchain094-metadata004'
NIX=Path('/nix/store/f82xir6jh4ad169dpcs8hf32pjzs7sgy-nix-2.34.8/bin/nix')
NIX_INSTANTIATE=NIX.parent/'nix-instantiate'
PKGS=Path('/nix/store/4yhpa404dvkpgjyrq1hn140z0iv9pm55-nixos-26.05.20260717.293d6ab/nixos')
NAMES=['toolchain_metadata094.py','native_command082.py','admission_batch082.py','admission_native081.py']
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from source_manifest import verify
from admission_batch082 import run_guarded
from native_command082 import capture
from retention_io068 import sync_retained
sha=lambda b:hashlib.sha256(b).hexdigest()
EXPRESSION='''let
 pkgs = import /nix/store/4yhpa404dvkpgjyrq1hn140z0iv9pm55-nixos-26.05.20260717.293d6ab/nixos { system = "x86_64-linux"; config.allowUnfree = false; overlays = []; };
 oc = pkgs.ocamlPackages;
 names = [ "ocaml" "dune_3" "findlib" "calendar" "domainslib" "logs" "menhir" "ocamlgraph" "ppx_deriving" "ppx_deriving_yojson" "ppx_deriving_hash" "ppxlib" "progress" "unionFind" "visitors" "yojson" "zarith" ];
 describe = p: { name = p.name or null; version = p.version or null; path = toString p; };
 describeRoot = name: if builtins.hasAttr name oc then let p = builtins.getAttr name oc; in {
   inherit name; found = true; package = describe p;
   build = builtins.map describe (p.buildInputs or []);
   propagated = builtins.map describe (p.propagatedBuildInputs or []);
   native = builtins.map describe (p.nativeBuildInputs or []);
 } else { inherit name; found = false; };
in { system = pkgs.stdenv.hostPlatform.system; packages = builtins.map describeRoot names; }
'''
def metadata_environment(work,temporary):
 # An explicit environment prevents inherited Nix settings or loader hooks from
 # becoming unrecorded evaluator inputs. HOME is deliberately not reassigned.
 return dict(PATH=str(NIX.parent),LANG='C.UTF-8',LC_ALL='C.UTF-8',TZ='UTC',
  PYTHONDONTWRITEBYTECODE='1',NIX_CONFIG='',NIX_PATH='',NIXPKGS_CONFIG='',
  NIX_REMOTE='local',NIX_USER_CONF_FILES='/dev/null',NIX_CONF_DIR=str(work/'nix-conf'),
  NIX_STATE_DIR=str(work/'nix-state'),NIX_LOG_DIR=str(work/'nix-log'),
  XDG_CACHE_HOME=str(work/'cache'),XDG_STATE_HOME=str(work/'state'),TMPDIR=str(temporary))

def tool_references(paths):
 refs={}
 for alias in paths:
  resolved=alias.resolve(strict=True);raw=read(resolved)
  refs[str(alias)]=dict(resolved=str(resolved),bytes=len(raw),sha256=sha(raw))
 return refs

def verify_tool_references(refs):
 if tool_references([Path(alias) for alias in refs])!=refs:
  raise ValueError('ToolchainInvocationChanged')

def main():
 mode=sys.argv[1]
 if mode=='prepare':
  assert not guarded(P/'active-tree.json').exists();guarded(W).mkdir(mode=0o700,exist_ok=False)
  for name in NAMES:guarded(W/name).write_bytes(read(F/'inputs'/name))
  guarded(W/'source-before.json').write_text(json.dumps({n:sha(read(W/n)) for n in NAMES})+'\n');sync_retained([W/n for n in NAMES]+[W/'source-before.json'],[W])
  a=select_allocation(F,'phase65');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
  u,f=observe(g);growth=dict(cache_growth=4*1024**2,temporary_growth=1024**2,evidence_growth=384*1024,data_growth=384*1024);admit(g.limits,u,f,**growth)
  for name in ['cache','state','nix-state','nix-log','nix-conf']:guarded(W/name).mkdir(mode=0o700)
  guarded(W/'metadata.nix').write_text(EXPRESSION)
  refs={str(path):dict(bytes=len(read(path)),sha256=sha(read(path))) for path in [NIX.resolve(strict=True),PKGS/'.git-revision',PKGS/'default.nix']}
  quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
  plan=dict(source_hashes={n:sha(read(W/n)) for n in NAMES},expression_sha256=sha(read(W/'metadata.nix')),nix_resolved=str(NIX.resolve(strict=True)),tool_sources=refs,tool_invocations=tool_references([NIX,NIX_INSTANTIATE]),environment=metadata_environment(W,P/'tmp'),native_baseline=quality['files_manifest'],preflight=dict(usage=u,free=f,projection=growth),scope='Existing local package-source metadata only. Explicit empty overlays and evaluator environment; both tool invocation aliases bound. No package realization, download, shared-store write, tool adoption, native theorem or production acceptance.',whole_product_complete=False)
  guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');guarded(F/'inputs/toolchain-metadata094-binding004.json').write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n');sync_retained([W/'plan.json',W/'metadata.nix'],[W]);print('Prepared bounded readonly Nix metadata evaluation.');return
 if mode!='run':raise ValueError('ToolchainMetadataMode')
 binding=json.loads(read(F/'inputs/toolchain-metadata094-binding004.json'));assert sha(read(W/'plan.json'))==binding['plan_sha256'];plan=json.loads(read(W/'plan.json'))
 def sources():
  assert sha(read(W/'plan.json'))==binding['plan_sha256'] and sha(read(W/'metadata.nix'))==plan['expression_sha256']
  for n,d in plan['source_hashes'].items():assert sha(read(W/n))==sha(read(F/'inputs'/n))==d
  assert str(NIX.resolve(strict=True))==plan['nix_resolved']
  verify_tool_references(plan['tool_invocations'])
  for path,ref in plan['tool_sources'].items():
   b=read(Path(path));assert (len(b),sha(b))==(ref['bytes'],ref['sha256'])
  verify(R,E,plan['native_baseline'])
 def action():
  env=metadata_environment(W,P/'tmp')
  argv=[str(NIX_INSTANTIATE),'--eval','--strict','--json','--readonly-mode','--option','gc-reserved-space','0','--option','allow-import-from-derivation','false','--option','substitute','false','--option','builders','','--max-jobs','0',str(W/'metadata.nix')]
  code,out,err=capture(W,'readonly-nix',argv,env,expected={0,1},timeout=180,max_bytes=1024**2,file_limit_bytes=1024**2)
  result=dict(scope=plan['scope'],exit_code=code,whole_product_complete=False)
  if code==0:
   data=json.loads(out);assert data['system']=='x86_64-linux' and len(data['packages'])==17;result.update(status='read_only_package_metadata_observed',packages=data['packages']);guarded(W/'metadata.json').write_text(json.dumps(data,indent=2)+'\n')
  else:result['status']='read_only_metadata_evaluation_rejected'
  guarded(W/'result.json').write_text(json.dumps(result,indent=2)+'\n');sync_retained([W/'result.json'],[W]);print(json.dumps(dict(status=result['status'],exit_code=code,whole_product_complete=False)))
 run_guarded(sources,action)
if __name__=='__main__':main()
