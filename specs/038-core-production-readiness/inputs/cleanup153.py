"""Share an identical checker from a qualified closed owned model project."""
import hashlib,json,os,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from endpoint_baseline import executable_digest
from phase_profile_logic import require_closed
group,case,run=sys.argv[1:4]
groups={'migration':('migration-model-checks','migration-model-'),'single-migration':('single-migration-model-checks','single-migration-model-'),'native-primitive':('native-primitive-proofs','native-primitive-')}
assert group in groups and case.replace('-','').isalnum() and run.startswith(groups[group][1]) and run.replace('-','').isalnum()
root_group=groups[group][0]
sha=lambda raw:hashlib.sha256(raw).hexdigest()
canonical=guarded(P/'reference-model-checks/proof2/compiled/kernel-literal-replay')
candidate=guarded(P/root_group/case/'compiled/kernel-literal-replay')
assert candidate!=canonical
rows=[]
for path,name,codes in [(canonical,'reference-model-proof002',{0}),(candidate,run,{0,1})]:
 rr=read(guarded(E/name/'receipt.json'));aa=read(guarded(E/(name+'-source-after.json')))
 receipt,after=json.loads(rr),json.loads(aa)
 if group=='native-primitive'and path==candidate and receipt.get('stop_reason')=='CacheGrowthLimit':
  assert receipt['exit_code']==-9 and receipt['tree_empty']is True and receipt['group_empty']is True and after['source_unchanged']is True
 else:require_closed(receipt,after,codes)
 if path==candidate:
  assert case in receipt['argv']
  assert json.loads(read(guarded(P/root_group/case/'subject.json')))['mode']=='proof'
 st=path.lstat();assert stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid()
 assert st.st_size==119778536 and executable_digest(path)=='67cc9935885df98a1da699db3fa39f6a136c3e50289560e5f37d40b4e0bff733'
 rows.append({'path':str(path),'inode':st.st_ino,'device':st.st_dev,'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'nlink':st.st_nlink,'bytes':st.st_size,'allocated_bytes':st.st_blocks*512,'receipt_sha256':sha(rr),'source_after_sha256':sha(aa),'native_source_manifest':after['manifest']})
base,copy=rows;assert base['nlink']>=3 and copy['nlink']==1
assert all(base[k]==copy[k] for k in ['device','mode','uid','gid','bytes'])
if group!='native-primitive':
 assert base['native_source_manifest']==copy['native_source_manifest']
else:
 # The universal checker contains no application Rust source or proof data.
 # Different application manifests cannot authorize proof reuse; sharing is
 # restricted to complete executable bytes after separately closed jobs.
 with canonical.open('rb') as left,candidate.open('rb') as right:
  while True:
   a,b=left.read(65536),right.read(65536)
   assert a==b
   if not a:break
 for proof_root in [P/'reference-model-checks/proof2',P/root_group/case]:
  check_path=guarded(proof_root/'check/result.json')
  if not check_path.exists():
   assert proof_root==P/root_group/case
   failed=json.loads(read(guarded(E/run/'receipt.json')))
   assert failed['stop_reason']=='CacheGrowthLimit'
   continue
  checked=json.loads(read(check_path))
  assert checked['literal_replay_control']['c_source_sha256']=='e9423cc0555a07574e0ca1a6158092a744edc0bf55523e0df366e520788c69fd'
  assert checked['literal_replay_control']['source_sha256']=='3aa6ed5683f48571ca105c8dd91abc23fbc75a9ef0b1d2af2ea08fa21f27035e'

plan=guarded(E/('cleanup153-'+group+'-'+case+'-plan.json'));result=guarded(E/('cleanup153-'+group+'-'+case+'-manifest.json'))
assert not plan.exists() and not result.exists()
plan.write_text(json.dumps({'format':'core038.closed-model-checker-sharing.v1','controller_sha256':sha(read(guarded(Path(__file__)))),'argv':sys.argv,'rows':rows,'scope':'Identical complete regular checker only, closed source-unchanged jobs, ledger before replacement. Every path/byte/mode/owner preserved. Incomplete executable bytes excluded. A closed quota-failed job may share only the complete byte-identical universal executable; its original failure remains and no proof acceptance follows.'},indent=2)+'\n')
assert canonical.lstat().st_ino==base['inode'] and candidate.lstat().st_ino==copy['inode']
temp=guarded(candidate.with_name('kernel-literal-replay.share153'));assert not temp.exists()
os.link(canonical,temp);os.replace(temp,candidate)
for path in [canonical,candidate]:
 st=path.lstat();assert st.st_ino==base['inode'] and st.st_nlink==base['nlink']+1
 assert (st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(base['uid'],base['gid'],base['mode'])
 assert executable_digest(path)=='67cc9935885df98a1da699db3fa39f6a136c3e50289560e5f37d40b4e0bff733'
out={'format':'core038.closed-model-checker-sharing-result.v1','plan_sha256':sha(read(plan)),'allocated_bytes_reclaimed':copy['allocated_bytes'],'all_paths_and_bytes_preserved':True}
result.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
