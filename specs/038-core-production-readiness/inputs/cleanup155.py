"""Preserve one closed partial checker as standard gzip before reclaiming its raw path."""
import gzip,hashlib,json,os,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from endpoint_baseline import executable_digest
sha=lambda raw:hashlib.sha256(raw).hexdigest()
run='migration-model-wrong-root001';receipt=read(E/run/'receipt.json');after=read(E/(run+'-source-after.json'));r,a=json.loads(receipt),json.loads(after)
assert r['exit_code']==-9 and r['stop_reason']=='CacheGrowthLimit' and r['tree_empty']is True and r['group_empty']is True and r['leftovers_killed']is False and a['source_unchanged']is True
path=guarded(P/'migration-model-checks/wrong-root/compiled/kernel-literal-replay');st=path.lstat()
assert stat.S_ISREG(st.st_mode)and st.st_uid==os.getuid()and st.st_nlink==1 and st.st_size==82989429 and st.st_size<128*1024**2
digest=executable_digest(path)
out=guarded(P/'cleanup155-preserved');out.mkdir(mode=0o700,exist_ok=False);target=guarded(out/'partial-kernel-literal-replay.gz')
plan=guarded(E/'cleanup155-plan.json');assert not plan.exists()
row={'path':str(path),'gzip_path':str(target),'bytes':st.st_size,'sha256':digest,'inode':st.st_ino,'device':st.st_dev,'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'allocated_bytes':st.st_blocks*512}
plan.write_text(json.dumps({'format':'core038.closed-partial-checker-preservation.v1','controller_sha256':sha(read(guarded(Path(__file__)))),'row':row,'receipt_sha256':sha(receipt),'source_after_sha256':sha(after),'binary_stream_limit_bytes':128*1024**2,'compressed_file_limit_bytes':32*1024**2,'scope':'One exact known closed partial compiler output, using existing executable hashing/streaming rather than ordinary source reads. Source/proof I/O and all job resource caps are unchanged. Complete partial bytes remain at the recorded gzip path; original CacheGrowthLimit remains failure, and sharing rejection by cleanup154 is correct. Compiled products are not proof acceptance.','restoration':'Before a historical raw-path consumer, stream standard gzip to the original path, bounded by recorded binary bytes, preserve mode/current owner, verify complete bytes/SHA. This is a partial non-executable build product and must never be treated as a completed checker.'},indent=2)+'\n')
h=hashlib.sha256();size=0
with path.open('rb')as source,target.open('xb')as output:
 with gzip.GzipFile(filename='',mode='wb',fileobj=output,compresslevel=9,mtime=0)as stream:
  for block in iter(lambda:source.read(65536),b''):
   size+=len(block);assert size<=128*1024**2;h.update(block);stream.write(block)
assert (size,h.hexdigest())==(row['bytes'],row['sha256']) and target.stat().st_size<=32*1024**2
h=hashlib.sha256();size=0
with gzip.GzipFile(filename=str(target),mode='rb')as stream:
 for block in iter(lambda:stream.read(65536),b''):
  size+=len(block);assert size<=128*1024**2;h.update(block)
assert (size,h.hexdigest())==(row['bytes'],row['sha256']) and executable_digest(path)==digest and path.lstat().st_ino==row['inode']
compressed=read(target);path.unlink()
result={'format':'core038.closed-partial-checker-preservation-result.v1','plan_sha256':sha(read(plan)),'gzip_bytes':len(compressed),'gzip_sha256':sha(compressed),'raw_allocated_bytes_reclaimed':row['allocated_bytes'],'all_original_bytes_preserved':True,'failed_status_unchanged':True}
guarded(E/'cleanup155-manifest.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
