"""Read-only full-IR diagnosis of Iterator method binders; no proof acceptance."""
import hashlib,io,json,os,resource,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
from ir_stream084 import decompress_ir
from retention_io068 import sync_retained

def main():
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 for kind,bound in [(resource.RLIMIT_AS,4*1024**3),(resource.RLIMIT_CPU,120),(resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,512*1024)]:resource.setrlimit(kind,(bound,bound))
 require_closed(json.loads(read(E/'admission090-stream001/receipt.json')),json.loads(read(E/'admission090-stream001-source-after.json')),{1})
 W=guarded(P/'iterator090-diagnostic001');W.mkdir(mode=0o700,exist_ok=False)
 source=read(Path(__file__));guarded(W/'controller.py').write_bytes(source)
 root=P/'typing-extractions/admission090stream001';reference=json.loads(read(root/'artifact.json'))
 output=io.BytesIO()
 with guarded(root/'behavior_core.llbc.gz').open('rb') as encoded:decompress_ir(encoded,output,reference)
 raw=output.getvalue();ir=json.loads(raw);del raw;output.close();del output
 assert ir['has_errors'] is False
 t=ir['translated'];matches=[]
 for trait in t['trait_decls']:
  if trait is None:continue
  name=trait['item_meta']['name']
  if name==[{'Ident':['core',0]},{'Ident':['iter',0]},{'Ident':['traits',0]},{'Ident':['iterator',0]},{'Ident':['Iterator',0]}]:matches.append(trait)
 assert len(matches)==1,[(v['def_id'],v['item_meta']['name']) for v in t['trait_decls'] if v and 'Iterator' in str(v['item_meta']['name'])]
 trait=matches[0]
 result=dict(format='core038.iterator090-diagnostic.v1',artifact=reference,trait=trait,trait_keys=list(trait),whole_product_complete=False,source_correspondence='unestablished')
 data=(json.dumps(result,indent=2)+'\n').encode();assert len(data)<=512*1024
 guarded(W/'result.json').write_bytes(data);sync_retained([W/'controller.py',W/'result.json'],[W])
 print(json.dumps(dict(trait_keys=list(trait),trait_id=trait['def_id'],result_bytes=len(data),result_sha256=hashlib.sha256(data).hexdigest(),methods=trait.get('methods'),method_keys=[k for k in trait if 'method' in k])))
if __name__=='__main__':main()
