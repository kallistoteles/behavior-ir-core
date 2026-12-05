"""Bounded diagnostic of an immutable complete IR; not a new verification claim."""
import hashlib,io,json,os,resource,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
W=P/'iterator087-inspection002';SOURCE=P/'typing-extractions/admission086stream001'
NAMES=['iterator_dependency087.py','trait_refs087.py','ir_stream084.py','admission_native081.py','admission_batch082.py']
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from phase_profile_logic import require_closed
from source_manifest import verify
from admission_native081 import checked_file
from admission_batch082 import run_guarded
from ir_stream084 import checked_reference,decompress_ir
from trait_refs087 import trait_table,impl_refs,regular_calls,display_name
from retention_io068 import sync_retained
sha=lambda raw:hashlib.sha256(raw).hexdigest()

def label(name):
 return display_name(name)

def main():
 mode=sys.argv[1];binding=F/'inputs/iterator087-inspection-binding002.json'
 if mode=='prepare':
  assert not guarded(P/'active-tree.json').exists()
  allocation=select_allocation(F,'phase60');allocation_check(allocation)
  profile,digest=select_profile(F,'data-reserve3824');gate=GateRunner37(profile_path=profile,expected_sha=digest,allocation_path=allocation);gate.control_paths=(F,)
  usage,free=observe(gate);growth=dict(cache_growth=4*1024**2,temporary_growth=0,evidence_growth=384*1024,data_growth=384*1024);admit(gate.limits,usage,free,**growth)
  require_closed(json.loads(read(E/'admission086-stream001/receipt.json')),json.loads(read(E/'admission086-stream001-source-after.json')),{1})
  quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
  reference=json.loads(read(SOURCE/'artifact.json'));checked_reference(reference)
  assert reference['raw_sha256']=='4db13579903d94da24864249e1c801566029444ab48d2547f08feca6dbdef5d3'
  guarded(W).mkdir(mode=0o700,exist_ok=False)
  for name in NAMES:guarded(W/name).write_bytes(read(F/'inputs'/name))
  plan=dict(format='core038.iterator087-inspection-plan.v1',native_baseline=quality['files_manifest'],reference=reference,reference_sha256=sha(read(SOURCE/'artifact.json')),
   source_hashes={name:sha(read(W/name)) for name in NAMES},preflight=dict(usage=usage,free=free,projection=growth),scope='Read-only dependency diagnostic over complete fixed IR. Typed references only; unknown reference forms remain explicit. No modified IR, semantics, source theorem or production acceptance.',whole_product_complete=False)
  guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');guarded(binding).write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n')
  sync_retained([W/'plan.json',*[W/name for name in NAMES]],[W]);print('Iterator087 complete-IR diagnostic prepared.');return
 if mode!='run':raise ValueError('IteratorInspectionMode')
 expected=json.loads(read(binding))['plan_sha256'];assert sha(read(W/'plan.json'))==expected;plan=json.loads(read(W/'plan.json'))
 resource.setrlimit(resource.RLIMIT_AS,(4*1024**3,)*2);resource.setrlimit(resource.RLIMIT_CPU,(180,180));resource.setrlimit(resource.RLIMIT_FSIZE,(4*1024**2,)*2)
 def sources():
  assert sha(read(W/'plan.json'))==expected and sha(read(SOURCE/'artifact.json'))==plan['reference_sha256']
  for name,digest in plan['source_hashes'].items():assert sha(read(W/name))==sha(read(F/'inputs'/name))==digest
  assert checked_file(SOURCE/'behavior_core.llbc.gz',32*1024**2)==dict(path=str(SOURCE/'behavior_core.llbc.gz'),bytes=plan['reference']['compressed_bytes'],sha256=plan['reference']['compressed_sha256'])
  verify(R,E,plan['native_baseline'])
 def action():
  decoded=io.BytesIO()
  with guarded(SOURCE/'behavior_core.llbc.gz').open('rb') as encoded:decompress_ir(encoded,decoded,plan['reference'])
  raw=decoded.getvalue();ir=json.loads(raw);del raw;decoded.close();del decoded
  assert ir['has_errors'] is False;t=ir['translated'];options=t['options']
  assert str(options['preset']).lower()=='aeneas' and options['start_from']==['crate::admit::admit_wire'] and options['include']==options['opaque']==options['exclude']==[]
  table=trait_table(ir);functions={row['def_id']:row for row in t['fun_decls'] if row}
  find={i:row for i,row in functions.items() if row['item_meta']['name'][-1].get('Ident',[''])[0]=='find'}
  target_impls={p['Impl']['Trait'] for row in find.values() for p in row['item_meta']['name'] if 'Impl' in p and 'Trait' in p['Impl'] and label(row['item_meta']['name']).startswith('core::slice::iter::')}
  impls=[row for row in t['trait_impls'] if row and row['def_id'] in target_impls]
  traits=[row for row in t['trait_decls'] if row and label(row['item_meta']['name']).endswith('::iterator::Iterator')]
  direct,passing,unknown=[],[],[];counts=dict(local_functions=0,local_calls=0,typed_trait_values=len(table))
  for function in functions.values():
   if not function['item_meta']['is_local']:continue
   counts['local_functions']+=1
   for call in regular_calls(function['body']):
    counts['local_calls']+=1;kind=call.get('kind');callee=kind.get('Fun') if isinstance(kind,dict) else None
    name=label(function['item_meta']['name']);callee_name=label(functions[callee]['item_meta']['name']) if type(callee) is int and callee in functions else None
    refs=call.get('generics',{}).get('trait_refs',[]);found,unresolved=impl_refs(refs,table)
    item=dict(caller_id=function['def_id'],caller=name,callee_kind=kind,callee=callee_name,concrete_impl_refs=sorted(found))
    if callee in find:direct.append(item)
    if found & target_impls:passing.append(dict(item,matching_impls=sorted(found & target_impls),raw_trait_refs=refs))
    if unresolved:unknown.append(dict(item,unresolved=unresolved))
  result=dict(format='core038.iterator087-inspection-result.v1',reference=plan['reference'],find_declarations=[dict(id=i,name=label(row['item_meta']['name']),declaration={k:v for k,v in row.items() if k!='body'}) for i,row in find.items()],
   selected_slice_iterator_impl_ids=sorted(target_impls),selected_impl_declarations=impls,iterator_trait_declarations=traits,
   direct_local_find_calls=direct,local_calls_passing_selected_impls=passing,unresolved_local_trait_references=unknown,counts=counts,
   qualification='Selected explicit call/trait references only. Unknown/nonconcrete forms are retained; this is not complete transitive reachability, a causal counterfactual, a semantic proof or product acceptance.',whole_product_complete=False)
  output=(json.dumps(result,indent=2)+'\n').encode();assert len(output)<=4*1024**2
  guarded(W/'result.json').write_bytes(output);sync_retained([W/'result.json'],[W]);print(json.dumps(dict(find_declarations=len(find),slice_impls=sorted(target_impls),direct_calls=len(direct),passing_calls=len(passing),unresolved_calls=len(unknown),counts=counts,result_bytes=len(output))))
 run_guarded(sources,action)
if __name__=='__main__':main()
