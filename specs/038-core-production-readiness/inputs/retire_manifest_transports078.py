"""Retire only redundant checkout transports with complete private and public originals."""
import gzip,hashlib,io,json,os,stat,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from run import select_allocation
from retention_io068 import sync_retained
sha=lambda raw:hashlib.sha256(raw).hexdigest()
assert not guarded(P/'active-tree.json').exists();allocation_check(select_allocation(F,'phase52'))
work=guarded(P/'closed-manifests078001');plan=json.loads(read(work/'plan.json'));rows=[]
for row in plan['files']:
 path=guarded(Path(row['gzip_path']));private=guarded(work/row['private_payload']);raw=read(path);s=path.lstat()
 assert stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1
 assert raw==read(private) and (len(raw),sha(raw))==(row['gzip_bytes'],row['gzip_sha256'])
 with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:decoded=stream.read(32*1024**2+1)
 assert (len(decoded),sha(decoded))==(row['bytes'],row['sha256'])
 published=subprocess.check_output(['/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git','show',plan['published_commit']+':'+str(Path(row['path']).relative_to(R))],cwd=R,timeout=30)
 assert published==decoded
 rows.append(dict(path=str(path),copy=str(private),bytes=len(raw),sha256=sha(raw),inode=s.st_ino,device=s.st_dev,mode=stat.S_IMODE(s.st_mode),uid=s.st_uid,gid=s.st_gid,mtime_ns=s.st_mtime_ns,atime_ns=s.st_atime_ns))
record=dict(files=rows,public_original_commit=plan['published_commit'],restoration='Restore each complete adjacent gzip from its retained private payload, or recreate it by gzip.compress(immutable published original,compresslevel=1,mtime=0) using pinned Python; verify encoded bytes/SHA/metadata. Then decompress the whole original input list and verify the original plan before any historical raw-only consumer.',whole_product_complete=False)
private_plan=guarded(work/'checkout-retirement.json');private_plan.write_text(json.dumps(record,indent=2)+'\n')
public=guarded(E/'closed-manifests078-checkout-plan.json');public.write_bytes(read(private_plan))
note=guarded(E/'MANIFEST-RESTORE-078.md');note.write_text('The closed quality019/020 Native input-list checkout copies and their adjacent gzip transports were retired after full private/public Git equality checks. Complete original input lists remain at immutable commit `'+plan['published_commit']+'`, under the exact paths in `closed-manifests078-plan.json.gz`. Complete gzip payloads and metadata remain privately mapped by `closed-manifests078-checkout-plan.json`. Restore the full raw files before historical consumers. Current quality021 and its input list remain present and unchanged.\n')
sync_retained([private_plan,public,note,Path(__file__),*[Path(r['copy']) for r in rows]],[work,E,F/'inputs'])
for row in rows:
 path=guarded(Path(row['path']));s=path.lstat()
 assert (s.st_dev,s.st_ino,s.st_nlink,stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid,s.st_mtime_ns,s.st_size)==(row['device'],row['inode'],1,row['mode'],row['uid'],row['gid'],row['mtime_ns'],row['bytes'])
 assert sha(read(path))==row['sha256'];path.unlink()
sync_retained([],[E]);print(json.dumps(dict(files=len(rows),data_bytes_reclaimed=sum(r['bytes'] for r in rows),whole_product_complete=False)))
