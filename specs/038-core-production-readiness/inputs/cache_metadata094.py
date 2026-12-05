"""Bounded official binary-cache metadata intake; no package payload is downloaded."""
import hashlib,json,os,re,sys,urllib.request,urllib.error
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');W=P/'toolchain094-cache-metadata002';PARENT=P/'toolchain094-metadata004'
NAMES=['cache_metadata094.py','admission_batch082.py','admission_native081.py']
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from phase_profile_logic import require_closed
from source_manifest import verify
from retention_io068 import sync_retained
from admission_batch082 import run_guarded
sha=lambda b:hashlib.sha256(b).hexdigest()

class RejectRedirects(urllib.request.HTTPRedirectHandler):
 def http_error_302(self,request,response,code,message,headers):
  response.close()
  raise ValueError('CacheMetadataRedirect')
 http_error_301=http_error_302
 http_error_303=http_error_302
 http_error_307=http_error_302
 http_error_308=http_error_302

def main():
 mode=sys.argv[1]
 if mode=='prepare':
  assert not guarded(P/'active-tree.json').exists();guarded(W).mkdir(mode=0o700,exist_ok=False)
  for name in NAMES:guarded(W/name).write_bytes(read(F/'inputs'/name))
  guarded(W/'source-before.json').write_text(json.dumps({n:sha(read(W/n)) for n in NAMES})+'\n');sync_retained([W/n for n in NAMES]+[W/'source-before.json'],[W])
  a=select_allocation(F,'phase65');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
  usage,free=observe(g);growth=dict(cache_growth=2*1024**2,temporary_growth=0,evidence_growth=384*1024,data_growth=384*1024);admit(g.limits,usage,free,**growth)
  require_closed(json.loads(read(E/'toolchain094-metadata004/receipt.json')),json.loads(read(E/'toolchain094-metadata004-source-after.json')),{0})
  metadata=read(PARENT/'metadata.json');packages={row['name']:row['package'] for row in json.loads(metadata)['packages'] if row['found']};selected=[]
  for name in ['ocaml','dune_3','findlib']:
   row=packages[name];base=Path(row['path']).name;hashpart=base.split('-',1)[0];assert re.fullmatch('[0-9abcdfghijklmnpqrsvwxyz]{32}',hashpart)
   selected.append(dict(name=name,store_path=row['path'],url='https://cache.nixos.org/'+hashpart+'.narinfo'))
  quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
  plan=dict(source_hashes={n:sha(read(W/n)) for n in NAMES},metadata_sha256=sha(metadata),requests=selected,max_file_bytes=16384,max_total_bytes=49152,native_baseline=quality['files_manifest'],preflight=dict(usage=usage,free=free,projection=growth),scope='Official HTTPS cache metadata observations only. No package download, authenticated closure acceptance, store realization, compiler attestation or tool adoption.',whole_product_complete=False)
  guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');guarded(F/'inputs/cache-metadata094-binding002.json').write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n');sync_retained([W/'plan.json'],[W]);print('Prepared bounded cache-metadata intake.');return
 if mode!='run':raise ValueError('CacheMetadataMode')
 binding=json.loads(read(F/'inputs/cache-metadata094-binding002.json'));assert sha(read(W/'plan.json'))==binding['plan_sha256'];plan=json.loads(read(W/'plan.json'))
 def sources():
  assert sha(read(W/'plan.json'))==binding['plan_sha256'] and sha(read(PARENT/'metadata.json'))==plan['metadata_sha256']
  for n,d in plan['source_hashes'].items():assert sha(read(W/n))==sha(read(F/'inputs'/n))==d
  verify(R,E,plan['native_baseline'])
 def action():
  rows=[];total=0
  opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),RejectRedirects())
  for item in plan['requests']:
   url=item['url']
   try:
    with opener.open(url,timeout=20) as response:
     if response.status!=200 or response.geturl()!=url:raise ValueError('CacheMetadataRedirectOrStatus')
     raw=response.read(plan['max_file_bytes']+1);status=response.status
   except urllib.error.HTTPError as error:
    with error:
     if error.geturl()!=url or 300<=error.code<400:raise ValueError('CacheMetadataErrorOriginOrRedirect')
     raw=error.read(plan['max_file_bytes']+1);status=error.code
   total+=len(raw)
   if len(raw)>plan['max_file_bytes'] or total>plan['max_total_bytes']:raise ValueError('CacheMetadataBound')
   name=item['name']+'.narinfo';guarded(W/name).write_bytes(raw);rows.append(dict(item,status=status,path=name,bytes=len(raw),sha256=sha(raw)))
  result=dict(status='cache_metadata_observed',rows=rows,total_bytes=total,scope=plan['scope'],whole_product_complete=False);guarded(W/'result.json').write_text(json.dumps(result,indent=2)+'\n');sync_retained([W/'result.json',*[W/r['path'] for r in rows]],[W]);print(json.dumps(result))
 run_guarded(sources,action)
if __name__=='__main__':main()
