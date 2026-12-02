"""Share an identical checker from a qualified closed owned model project."""
import hashlib,json,os,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from endpoint_baseline import executable_digest
from phase_profile_logic import require_closed
group,case,run=sys.argv[1:4]
assert group == 'transition' and case.replace('-','').isalnum() and run.startswith('transition-model-') and run.replace('-','').isalnum()
sha=lambda raw:hashlib.sha256(raw).hexdigest()
canonical=guarded(P/'reference-model-checks/proof2/compiled/kernel-literal-replay')
candidate=guarded(P/'transition-model-checks'/case/'compiled/kernel-literal-replay')
assert candidate!=canonical
rows=[]
for path,name,codes in [(canonical,'reference-model-proof002',{0}),(candidate,run,{0,1})]:
 rr=read(guarded(E/name/'receipt.json'));aa=read(guarded(E/(name+'-source-after.json')))
 receipt,after=json.loads(rr),json.loads(aa);require_closed(receipt,after,codes) if path==canonical else None
 if path==candidate:
  assert receipt['exit_code']==-9 and receipt['stop_reason']=='CacheGrowthLimit'
  assert receipt['tree_empty'] and receipt['group_empty'] and receipt['leftovers_killed'] is True and after['source_unchanged']
 if path==candidate:
  assert case in receipt['argv']
  assert json.loads(read(guarded(P/'transition-model-checks'/case/'subject.json')))['mode']=='proof'
 st=path.lstat();assert stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid()
 assert st.st_size==119778536 and executable_digest(path)=='67cc9935885df98a1da699db3fa39f6a136c3e50289560e5f37d40b4e0bff733'
 rows.append({'path':str(path),'inode':st.st_ino,'device':st.st_dev,'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'nlink':st.st_nlink,'bytes':st.st_size,'allocated_bytes':st.st_blocks*512,'receipt_sha256':sha(rr),'source_after_sha256':sha(aa),'native_source_manifest':after['manifest']})
base,copy=rows;assert base['nlink']>=3 and copy['nlink']==1
assert all(base[k]==copy[k] for k in ['device','mode','uid','gid','bytes','native_source_manifest'])
plan=guarded(E/('cleanup140-'+group+'-'+case+'-plan.json'));result=guarded(E/('cleanup140-'+group+'-'+case+'-manifest.json'))
assert not plan.exists() and not result.exists()
plan.write_text(json.dumps({'format':'core038.closed-model-checker-sharing.v1','controller_sha256':sha(read(guarded(Path(__file__)))),'argv':sys.argv,'rows':rows,'scope':'Identical complete regular checker only, closed source-unchanged jobs, ledger before replacement. Every path/byte/mode/owner preserved. This explicitly qualified closed quota-failed run retains its failure; only the full checker with exact successful canonical bytes is shared. Partial products are excluded. The supervisor killed descendants at the cache stop; terminal tree/group closure and unchanged native source are required before sharing, and the original killed outcome remains failed.'},indent=2)+'\n')
assert canonical.lstat().st_ino==base['inode'] and candidate.lstat().st_ino==copy['inode']
temp=guarded(candidate.with_name('kernel-literal-replay.share140'));assert not temp.exists()
os.link(canonical,temp);os.replace(temp,candidate)
for path in [canonical,candidate]:
 st=path.lstat();assert st.st_ino==base['inode'] and st.st_nlink==base['nlink']+1
 assert (st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(base['uid'],base['gid'],base['mode'])
 assert executable_digest(path)=='67cc9935885df98a1da699db3fa39f6a136c3e50289560e5f37d40b4e0bff733'
out={'format':'core038.closed-model-checker-sharing-result.v1','plan_sha256':sha(read(plan)),'allocated_bytes_reclaimed':copy['allocated_bytes'],'all_paths_and_bytes_preserved':True}
result.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
