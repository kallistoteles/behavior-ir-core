"""Import only the admitted SDK into an owned private Nix store and check it."""
import hashlib,json,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');W=P/'toolchain095-bootstrap001';STORE=P/'ocaml095-private-store001';PARENT=P/'toolchain095-closure001'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from phase_profile_logic import require_closed
from source_manifest import verify
from admission_batch082 import run_guarded
from native_command082 import capture
from retention_io068 import sync_retained
from toolchain_metadata094 import NIX,metadata_environment,tool_references,verify_tool_references
from toolchain_closure095 import checked_closure,OFFICIAL_KEY
NAMES=['toolchain_bootstrap095.py','test_toolchain_bootstrap095.py','toolchain_closure095.py','toolchain_metadata094.py','native_command082.py','admission_batch082.py','admission_native081.py']
sha=lambda b:hashlib.sha256(b).hexdigest()
PROGRAM=b'let () = print_endline "core038-ocaml-bootstrap"\n'

def verify_installed(expected,actual,roots):
 left=checked_closure(expected,roots);right=checked_closure(actual,roots)
 if left!=right:raise ValueError('InstalledClosureChanged')
 for path in left['paths']:
  a,b=expected[path],actual[path]
  if (a['narHash'],a['narSize'],sorted(a['references']))!=(b['narHash'],b['narSize'],sorted(b['references'])):
   raise ValueError('InstalledClosureObjectChanged')
 return right

def main():
 mode=sys.argv[1]
 if mode=='prepare':
  assert not guarded(P/'active-tree.json').exists();guarded(W).mkdir(mode=0o700,exist_ok=False)
  for name in NAMES:guarded(W/name).write_bytes(read(F/'inputs'/name))
  guarded(W/'source-before.json').write_text(json.dumps({n:sha(read(W/n)) for n in NAMES})+'\n');sync_retained([W/n for n in NAMES]+[W/'source-before.json'],[W,W.parent])
  require_closed(json.loads(read(E/'toolchain095-closure001/receipt.json')),json.loads(read(E/'toolchain095-closure001-source-after.json')),{0})
  result_raw=read(PARENT/'result.json');result=json.loads(result_raw);assert result['status']=='closure_metadata_and_native_trust_observed' and result['trust_exit']==0
  metadata=read(PARENT/'metadata.json');assert sha(metadata)==result['metadata_sha256'];expected=json.loads(metadata);roots=result['summary']['root_paths'];summary=checked_closure(expected,roots);assert summary==result['summary']
  a=select_allocation(F,'phase66');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
  usage,free=observe(g);growth=dict(cache_growth=summary['nar_bytes']+16*1024**2,temporary_growth=8*1024**2,evidence_growth=384*1024,data_growth=384*1024);admit(g.limits,usage,free,**growth)
  assert not guarded(STORE).exists();guarded(STORE).mkdir(mode=0o700)
  for name in ['cache','state','nix-state','nix-log','nix-conf','source']:guarded(W/name).mkdir(mode=0o700)
  guarded(W/'source/Hello095.ml').write_bytes(PROGRAM)
  quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
  plan=dict(source_hashes={n:sha(read(W/n)) for n in NAMES},metadata_sha256=sha(metadata),parent_result_sha256=sha(result_raw),roots=roots,summary=summary,store=str(STORE),tool_invocations=tool_references([NIX]),environment=dict(metadata_environment(W,P/'tmp'),NIX_REMOTE=str(STORE)),official_key=OFFICIAL_KEY,program_sha256=sha(PROGRAM),native_baseline=quality['files_manifest'],preflight=dict(usage=usage,free=free,projection=growth),scope='Owned private SDK bootstrap only. Built-in Nix signature/content checking retained; exact admitted graph required. No shared-store writes, new Aeneas executable, native Core theorem, runtime speedup or product acceptance.',whole_orchestration_qualification='incomplete',whole_product_complete=False)
  guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');binding=guarded(F/'inputs/toolchain-bootstrap095-binding001.json');binding.write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n');sync_retained([W/'plan.json',W/'source/Hello095.ml',binding],[W/'source',W,W.parent,STORE,STORE.parent,binding.parent]);print(json.dumps(dict(prepared=True,paths=len(summary['paths']),nar_bytes=summary['nar_bytes'],cache_growth=growth['cache_growth'],whole_product_complete=False)));return
 if mode!='run':raise ValueError('ToolchainBootstrapMode')
 binding=json.loads(read(F/'inputs/toolchain-bootstrap095-binding001.json'));plan_raw=read(W/'plan.json');assert sha(plan_raw)==binding['plan_sha256'];plan=json.loads(plan_raw)
 def sources():
  assert sha(read(W/'plan.json'))==binding['plan_sha256'] and sha(read(PARENT/'metadata.json'))==plan['metadata_sha256'] and sha(read(PARENT/'result.json'))==plan['parent_result_sha256']
  for name,digest in plan['source_hashes'].items():assert sha(read(W/name))==sha(read(F/'inputs'/name))==digest
  assert plan['environment']==dict(metadata_environment(W,P/'tmp'),NIX_REMOTE=str(STORE)) and plan['store']==str(STORE) and plan['official_key']==OFFICIAL_KEY
  assert sha(read(W/'source/Hello095.ml'))==plan['program_sha256']==sha(PROGRAM)
  verify_tool_references(plan['tool_invocations']);verify(R,E,plan['native_baseline'])
 def action():
  env=dict(plan['environment']);prefix=[str(NIX),'--extra-experimental-features','nix-command','--store',plan['store'],'--option','gc-reserved-space','0','--option','builders','','--max-jobs','0','--option','substitute','false','--option','max-substitution-jobs','1','--option','http-connections','1','--option','trusted-public-keys',plan['official_key'],'--option','require-sigs','true']
  report=dict(status='bootstrap_started',scope=plan['scope'],whole_product_complete=False)
  def command(label,args,expected={0},timeout=180):
   return capture(W,label,prefix+args,env,expected=expected,timeout=timeout,max_bytes=1024**2,file_limit_bytes=64*1024**2)
  try:
   code,out,err=command('empty-private-store',['path-info','--all','--json','--json-format','1']);assert json.loads(out)=={}
   code,out,err=command('missing-sdk',['shell','--offline',*plan['roots'],'--command','ocamlc','-version'],expected={1,2,4,6,7});assert code!=0
   command('copy-sdk',['copy','--from','https://cache.nixos.org/','--to',plan['store'],*plan['roots']],timeout=600)
   code,out,err=command('installed-metadata',['path-info','--all','--json','--json-format','1']);actual=json.loads(out);verify_installed(json.loads(read(PARENT/'metadata.json')),actual,plan['roots']);guarded(W/'installed-metadata.json').write_text(json.dumps(actual,indent=2)+'\n')
   command('verify-sdk-contents',['store','verify','--recursive','--sigs-needed','1',*plan['roots']],timeout=300)
   def shell(label,args,timeout=180):return command(label,['shell','--offline',*plan['roots'],'--command',*args],timeout=timeout)
   code,out,err=shell('ocaml-version',['ocamlc','-version']);assert out==b'5.4.1\n'
   code,out,err=shell('dune-version',['dune','--version']);assert out==b'3.21.1\n'
   shell('findlib-config',['ocamlfind','printconf'])
   shell('compile-bytecode',['ocamlc','-o',str(W/'Hello095.byte'),str(W/'source/Hello095.ml')])
   code,out,err=shell('run-bytecode',['ocamlrun',str(W/'Hello095.byte')]);assert out==b'core038-ocaml-bootstrap\n'
   report.update(status='private_sdk_operational',paths=len(plan['summary']['paths']),nar_bytes=plan['summary']['nar_bytes'],installed_metadata_sha256=sha(read(W/'installed-metadata.json')),payload_contents_verified=True,missing_sdk_negative=True,ocaml_version='5.4.1',dune_version='3.21.1',bytecode_compile_and_run=True)
  except BaseException as failure:
   report.update(status='bootstrap_failed',error=type(failure).__name__+': '+str(failure));guarded(W/'result.json').write_text(json.dumps(report,indent=2)+'\n');sync_retained([W/'result.json'],[W]);raise
  guarded(W/'result.json').write_text(json.dumps(report,indent=2)+'\n');sync_retained([W/'result.json',W/'installed-metadata.json'],[W]);print(json.dumps(report))
 run_guarded(sources,action)

if __name__=='__main__':main()
