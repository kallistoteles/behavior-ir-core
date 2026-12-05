"""Inventory the actual full admission graph's unmapped externals; never proof acceptance."""
import fcntl,hashlib,json,os,re,resource,stat,subprocess,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
W=P/'typing-extractions/foreign091001';ORIGIN=P/'typing-extractions/admission090stream001'
NAMES=['foreign_inventory091.py','ir_seekable084.py','ir_stream084.py','native_command082.py','admission_native081.py','admission_batch082.py']
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from phase_profile_logic import require_closed
from source_manifest import verify
from admission_native081 import checked_tool,checked_file
from admission_batch082 import run_guarded
from native_command082 import capture
from ir_seekable084 import seekable_ir,named_input
from retention_io068 import sync_retained
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
 mode=sys.argv[1]
 if mode=='prepare':
  assert not guarded(P/'active-tree.json').exists()
  guarded(W).mkdir(mode=0o700,parents=True,exist_ok=False)
  # Capture exact executed sources before allocation/observation/crate/tool setup.
  for n in NAMES:guarded(W/n).write_bytes(read(F/'inputs'/n))
  guarded(W/'source-before.json').write_text(json.dumps({n:sha(read(W/n)) for n in NAMES})+'\n')
  sync_retained([W/n for n in NAMES]+[W/'source-before.json'],[W])
  a=select_allocation(F,'phase62');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
  u,f=observe(g);growth=dict(cache_growth=16*1024**2,temporary_growth=0,evidence_growth=384*1024,data_growth=384*1024);admit(g.limits,u,f,**growth)
  require_closed(json.loads(read(E/'admission090-stream001/receipt.json')),json.loads(read(E/'admission090-stream001-source-after.json')),{1})
  quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
  reference=read(ORIGIN/'artifact.json');guarded(W/'artifact-reference.json').write_bytes(reference)
  original_plan=read(ORIGIN/'plan.json');guarded(W/'origin-plan.json').write_bytes(original_plan)
  tools=json.loads(read(F/'inputs/tools.json'))
  command=[tools['analysis']['aeneas']['path'],'-backend','lean','-warnings-as-errors','-emit-json','-strict-joins','-split-files','-gen-lib-entry','-print-unknown-externals','-dest',str(W/'generated'),str(W/'behavior_core.llbc')]
  plan=dict(format='core038.foreign-inventory091-plan.v1',native_baseline=quality['files_manifest'],source_hashes={n:sha(read(W/n)) for n in NAMES},origin_plan_sha256=sha(original_plan),reference_sha256=sha(reference),aeneas=command,tools=tools['analysis'],preflight=dict(usage=u,free=f,projection=growth),scope='Read-only unedited full090 IR and pinned builtin matcher; may include declarations retained for metadata rather than executable calls. Printing does not implement/refine an external or certify Core.',whole_product_complete=False)
  guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');guarded(F/'inputs/foreign-inventory091-binding001.json').write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n');sync_retained([W/'plan.json',W/'artifact-reference.json',W/'origin-plan.json'],[W]);print('Prepared full foreign inventory.');return
 binding=json.loads(read(F/'inputs/foreign-inventory091-binding001.json'));assert sha(read(W/'plan.json'))==binding['plan_sha256'];plan=json.loads(read(W/'plan.json'))
 if mode=='aeneas-exec':
  fd=int(sys.argv[2]);reference=json.loads(read(W/'artifact-reference.json'));assert stat.S_ISREG(os.fstat(fd).st_mode) and os.fstat(fd).st_size==reference['raw_bytes']
  seals=fcntl.F_SEAL_WRITE|fcntl.F_SEAL_GROW|fcntl.F_SEAL_SHRINK;assert fcntl.fcntl(fd,fcntl.F_GET_SEALS)&seals==seals
  assert os.readlink(W/'behavior_core.llbc')=='/proc/self/fd/'+str(fd)
  resource.setrlimit(resource.RLIMIT_AS,(4*1024**3,)*2);os.execv(plan['aeneas'][0],plan['aeneas'])
 if mode!='run':raise ValueError('ForeignInventoryMode')
 tools=json.loads(read(F/'inputs/tools.json'));checked_tool(plan['tools']['aeneas']);env={**os.environ,**tools['analysis_environment']}
 reference=json.loads(read(W/'artifact-reference.json'));before=checked_file(ORIGIN/'behavior_core.llbc.gz',32*1024**2)
 def sources():
  assert sha(read(W/'plan.json'))==binding['plan_sha256']
  for n,d in plan['source_hashes'].items():assert sha(read(W/n))==sha(read(F/'inputs'/n))==d
  assert sha(read(W/'artifact-reference.json'))==plan['reference_sha256'] and read(W/'artifact-reference.json')==read(ORIGIN/'artifact.json')
  assert sha(read(W/'origin-plan.json'))==plan['origin_plan_sha256'] and read(W/'origin-plan.json')==read(ORIGIN/'plan.json')
  assert checked_file(ORIGIN/'behavior_core.llbc.gz',32*1024**2)==before
  verify(R,E,plan['native_baseline'])
 def action():
  guarded(W/'generated').mkdir(mode=0o700)
  with seekable_ir(ORIGIN/'behavior_core.llbc.gz',reference) as fd,named_input(W,fd):
   def spawn(*args,**kwargs):return subprocess.run(*args,pass_fds=(fd,),**kwargs)
   status,out,err=capture(W,'aeneas',[sys.executable,'-B',str(F/'inputs/foreign_inventory091.py'),'aeneas-exec',str(fd)],env,expected={0,1,2},timeout=600,spawn=spawn,file_limit_bytes=32*1024**2)
  clean=re.sub(rb'\x1b\[[0-9;?]*[A-Za-z]',b'',out).decode()
  matches=re.findall(r'^(?:\[Info\s*\]\s+)?(Type decl|Fun decl|Global decl|Trait decl|Trait impl) \(pattern: \[(.*)\]\]\):$',clean,re.M)
  entries=[dict(kind=k,pattern=p) for k,p in matches];counts={kind:sum(r['kind']==kind for r in entries) for kind in ['Type decl','Fun decl','Global decl','Trait decl','Trait impl']}
  result=dict(format='core038.foreign-inventory091-result.v1',aeneas_exit_code=status,entries=entries,counts=counts,stdout_bytes=len(out),stdout_sha256=sha(out),stderr_bytes=len(err),stderr_sha256=sha(err),origin_ir=reference,print_completed_before_prepasses=bool(entries) and b'Applied prepasses' in err,generated_names=sorted(x.name for x in guarded(W/'generated').iterdir()),source_correspondence='unestablished',scope=plan['scope'],whole_product_complete=False)
  guarded(W/'result.json').write_text(json.dumps(result,indent=2)+'\n');sync_retained([W/'result.json'],[W]);print(json.dumps(dict(aeneas_exit_code=status,counts=counts,stdout_bytes=len(out),scope=plan['scope'])))
  if status!=0:raise SystemExit(1)
 run_guarded(sources,action)
if __name__=='__main__':main()
