"""Losslessly gzip published source inventories belonging to closed successful runs."""
import gzip,hashlib,io,json,os,re,stat,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037')]
from runner import read,guarded
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def load(path):return json.loads(read(guarded(path)))
base='44f6bb3a3b62c5e1774a083283ddfdf45c070e81';current=load(E/'current-native-quality-015.json')['files_manifest']['path']
selected={};names=sorted(os.listdir(guarded(E)));assert len(names)<30000
for name in names:
 if not re.fullmatch('[A-Za-z0-9-]+-source-after[.]json',name):continue
 run=name.removesuffix('-source-after.json');rp=guarded(E/run/'receipt.json')
 if not rp.exists():continue
 a=load(E/name);r=load(rp)
 if not(r.get('exit_code')==0 and r.get('stop_reason')is None and r.get('tree_empty')is True and r.get('group_empty')is True and r.get('leftovers_killed')is False and a.get('source_unchanged')is True):continue
 ref=a.get('manifest',{});relative=Path(ref.get('path',''))
 if relative.is_absolute()or len(relative.parts)!=1 or not re.fullmatch('source-inputs-[0-9a-f]{64}[.]json',str(relative))or str(relative)==current:continue
 p=guarded(E/relative)
 if not p.exists():continue
 raw=read(p);assert (len(raw),sha(raw))==(ref['bytes'],ref['sha256'])
 selected[str(relative)]={'run':run,'receipt_sha256':sha(read(rp)),'source_after_sha256':sha(read(E/name))}
rows=[]
for name,closure in sorted(selected.items()):
 p=guarded(E/name);st=p.lstat();assert stat.S_ISREG(st.st_mode)and st.st_uid==os.getuid()
 raw=read(p);relative=str(p.relative_to(R));published=subprocess.check_output(['git','show',base+':'+relative],cwd=R);assert raw==published
 target=guarded(p.with_suffix(p.suffix+'.gz'));assert not target.exists()
 encoded=gzip.compress(raw,compresslevel=9,mtime=0)
 rows.append({'path':relative,'gzip_path':str(target.relative_to(R)),'bytes':len(raw),'sha256':sha(raw),'gzip_bytes':len(encoded),'gzip_sha256':sha(encoded),'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'inode':st.st_ino,'device':st.st_dev,**closure})
assert len(rows)==35
private=guarded(P/'cleanup-ledgers150');private.mkdir(mode=0o700,exist_ok=False)
plan={'format':'core038.closed-source-inventory-lossless-gzip.v1','controller_sha256':sha(read(guarded(Path(__file__)))),'published_source_commit':base,'rows':rows,'current_native_inventory_excluded':current,'restoration':'Before ANY historical raw-inventory consumer, decode complete standard gzip to the original path, preserve recorded mode/current owner, verify bytes/SHA. Exact original Git blobs remain at the recorded published commit. No native source, archive payload, original run outcome or current quality015 input changes.'}
writeahead=guarded(private/'plan.json');writeahead.write_text(json.dumps(plan,indent=2)+'\n')
for row in rows:
 p=guarded(R/row['path']);q=guarded(R/row['gzip_path']);st=p.lstat()
 assert (st.st_ino,st.st_dev,st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(row['inode'],row['device'],row['uid'],row['gid'],row['mode'])
 raw=read(p);assert sha(raw)==row['sha256'];encoded=gzip.compress(raw,compresslevel=9,mtime=0);assert sha(encoded)==row['gzip_sha256']
 q.write_bytes(encoded);os.chmod(q,row['mode'])
 with gzip.GzipFile(fileobj=io.BytesIO(read(q)))as stream:decoded=stream.read(32*1024**2+1)
 assert decoded==raw and q.stat().st_uid==row['uid'] and q.stat().st_gid==row['gid']
 p.unlink()
published=guarded(E/'cleanup150-plan.json');assert not published.exists();published.write_bytes(read(writeahead))
out={'format':'core038.closed-source-inventory-lossless-gzip-result.v1','files':len(rows),'bytes_reclaimed':sum(r['bytes']-r['gzip_bytes']for r in rows),'all_original_bytes_preserved':True,'current_native_inventory_unchanged':True}
guarded(E/'cleanup150-manifest.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
