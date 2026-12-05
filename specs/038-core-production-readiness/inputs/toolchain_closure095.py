"""Bounded official-cache closure metadata and native Nix trust checking only."""
import base64,hashlib,json,re,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');W=P/'toolchain095-closure001';PARENT=P/'toolchain094-metadata004'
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
NAMES=['toolchain_closure095.py','test_toolchain_closure095.py','toolchain_metadata094.py','native_command082.py','admission_batch082.py','admission_native081.py']
OFFICIAL_KEY='cache.nixos.org-1:6NCHdD59X431o0gWypbMrAURkbJ16ZPMQFGspcDShjY='
sha=lambda b:hashlib.sha256(b).hexdigest()
STORE_PATH=re.compile(r'/nix/store/[0-9abcdfghijklmnpqrsvwxyz]{32}-[A-Za-z0-9+._?=-]+')

def checked_closure(data,roots):
 if (not isinstance(data,dict) or not 0<len(data)<=64
     or not isinstance(roots,list) or not roots or any(not isinstance(p,str) for p in roots)
     or len(set(roots))!=len(roots)):
  raise ValueError('ClosureMetadataShape')
 total=0
 for path,row in data.items():
  if not isinstance(path,str) or STORE_PATH.fullmatch(path) is None or not isinstance(row,dict):raise ValueError('ClosureMetadataPath')
  size=row.get('narSize');refs=row.get('references');digest=row.get('narHash')
  if type(size) is not int or not 0<size<=512*1024**2:raise ValueError('ClosureMetadataSize')
  if not isinstance(refs,list) or any(not isinstance(ref,str) or STORE_PATH.fullmatch(ref) is None for ref in refs) or len(set(refs))!=len(refs):raise ValueError('ClosureMetadataReferences')
  if not isinstance(digest,str) or not digest.startswith('sha256-'):raise ValueError('ClosureMetadataHash')
  try:decoded=base64.b64decode(digest[7:],validate=True)
  except (ValueError,TypeError) as error:raise ValueError('ClosureMetadataHash') from error
  if len(decoded)!=32 or base64.b64encode(decoded).decode()!=digest[7:]:raise ValueError('ClosureMetadataHash')
  total+=size
 if total>1024**3:raise ValueError('ClosureMetadataTotal')
 reached=set();pending=list(roots)
 while pending:
  path=pending.pop()
  if path not in data:raise ValueError('ClosureMetadataMissingPath')
  if path not in reached:reached.add(path);pending.extend(data[path]['references'])
 if reached!=set(data):raise ValueError('ClosureMetadataUnreachable')
 return dict(paths=sorted(data),root_paths=sorted(roots),nar_bytes=total)

def main():
 mode=sys.argv[1]
 if mode=='prepare':
  assert not guarded(P/'active-tree.json').exists();guarded(W).mkdir(mode=0o700,exist_ok=False)
  for name in NAMES:guarded(W/name).write_bytes(read(F/'inputs'/name))
  guarded(W/'source-before.json').write_text(json.dumps({n:sha(read(W/n)) for n in NAMES})+'\n');sync_retained([W/n for n in NAMES]+[W/'source-before.json'],[W,W.parent])
  a=select_allocation(F,'phase66');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
  usage,free=observe(g);growth=dict(cache_growth=16*1024**2,temporary_growth=1024**2,evidence_growth=384*1024,data_growth=384*1024);admit(g.limits,usage,free,**growth)
  require_closed(json.loads(read(E/'toolchain094-metadata004/receipt.json')),json.loads(read(E/'toolchain094-metadata004-source-after.json')),{0})
  metadata=read(PARENT/'metadata.json');packages={row['name']:row['package'] for row in json.loads(metadata)['packages'] if row['found']};roots=[packages[name]['path'] for name in ['ocaml','dune_3','findlib']]
  assert all(STORE_PATH.fullmatch(path) for path in roots)
  for name in ['cache','state','nix-state','nix-log','nix-conf']:guarded(W/name).mkdir(mode=0o700)
  quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
  plan=dict(source_hashes={n:sha(read(W/n)) for n in NAMES},metadata_sha256=sha(metadata),roots=roots,tool_invocations=tool_references([NIX]),environment=dict(metadata_environment(W,P/'tmp'),NIX_REMOTE='https://cache.nixos.org/'),official_key=OFFICIAL_KEY,native_baseline=quality['files_manifest'],preflight=dict(usage=usage,free=free,projection=growth),scope='Official remote Nix closure metadata and native --no-contents trust check. No package payload download, installation, actual private-store execution, rebuilt Aeneas, Core theorem or product acceptance.',whole_orchestration_qualification='incomplete',whole_product_complete=False)
  guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');binding=guarded(F/'inputs/toolchain-closure095-binding001.json');binding.write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n');sync_retained([W/'plan.json',binding],[W,W.parent,binding.parent]);print('Prepared bounded official closure metadata/trust query.');return
 if mode!='run':raise ValueError('ClosureMetadataMode')
 binding=json.loads(read(F/'inputs/toolchain-closure095-binding001.json'));plan_raw=read(W/'plan.json');assert sha(plan_raw)==binding['plan_sha256'];plan=json.loads(plan_raw)
 def sources():
  assert sha(read(W/'plan.json'))==binding['plan_sha256'] and sha(read(PARENT/'metadata.json'))==plan['metadata_sha256']
  for name,digest in plan['source_hashes'].items():assert sha(read(W/name))==sha(read(F/'inputs'/name))==digest
  verify_tool_references(plan['tool_invocations']);assert plan['official_key']==OFFICIAL_KEY
  assert plan['environment']==dict(metadata_environment(W,P/'tmp'),NIX_REMOTE='https://cache.nixos.org/')
  verify(R,E,plan['native_baseline'])
 def action():
  env=dict(plan['environment'])
  prefix=[str(NIX),'--extra-experimental-features','nix-command','--option','gc-reserved-space','0','--option','allow-import-from-derivation','false','--option','substitute','false','--option','substituters','','--option','builders','','--max-jobs','0','--option','http-connections','1','--option','trusted-public-keys',plan['official_key'],'--option','require-sigs','true']
  code,out,err=capture(W,'closure-metadata',prefix+['path-info','--store','https://cache.nixos.org/','--recursive','--json','--json-format','1',*plan['roots']],env,expected=set(range(8)),timeout=180,max_bytes=1024**2,file_limit_bytes=4*1024**2)
  result=dict(status='closure_metadata_rejected',metadata_exit=code,scope=plan['scope'],whole_product_complete=False)
  if code==0:
   data=json.loads(out);summary=checked_closure(data,plan['roots']);guarded(W/'metadata.json').write_text(json.dumps(data,indent=2)+'\n')
   trust_code,trust_out,trust_err=capture(W,'closure-trust',prefix+['store','verify','--store','https://cache.nixos.org/','--recursive','--no-contents','--sigs-needed','1',*plan['roots']],env,expected=set(range(8)),timeout=180,max_bytes=1024**2,file_limit_bytes=4*1024**2)
   result.update(status='closure_metadata_and_native_trust_observed' if trust_code==0 else 'closure_trust_rejected',summary=summary,trust_exit=trust_code,metadata_sha256=sha(read(W/'metadata.json')),payload_contents_verified=False)
  guarded(W/'result.json').write_text(json.dumps(result,indent=2)+'\n');sync_retained([W/'result.json'],[W]);print(json.dumps(result))
 run_guarded(sources,action)

if __name__=='__main__':main()
