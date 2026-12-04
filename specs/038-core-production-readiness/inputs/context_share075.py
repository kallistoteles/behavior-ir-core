"""Share identical immutable published monitor copies, preserving every raw path and byte."""
import gzip,hashlib,io,json,os,resource,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from publication073 import git
from phase_profile_logic import require_closed
from retention_io068 import sync_retained
resource.setrlimit(resource.RLIMIT_CPU,(60,60));resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
assert not guarded(P/'active-tree.json').exists()
load=lambda p:json.loads(read(guarded(p)))
require_closed(load(E/'canonical-052/receipt.json'),load(E/'canonical-052-source-after.json'),{0})
base='4917d55b450437ab7e0d99ee743eb690f2933f31';assert git(['rev-parse','HEAD']).decode().strip()==base
sha=lambda b:hashlib.sha256(b).hexdigest()
expected='356ff1cdd38f15bf88c1dbc53ab30f5433ba562a8c635f6bf5a18483141aaeab'
anchor_raw=read(E/'canonical-052/source-context/recorder.py');assert len(anchor_raw)==50350 and sha(anchor_raw)==expected
blob=hashlib.sha1(b'blob '+str(len(anchor_raw)).encode()+b'\0'+anchor_raw).hexdigest()
prefix=str(E.relative_to(R))+'/'
def retained_json(path):
 path=guarded(path)
 if path.exists():return read(path)
 encoded=guarded(path.with_suffix(path.suffix+'.gz'))
 if not encoded.exists():return None
 with gzip.GzipFile(fileobj=io.BytesIO(read(encoded))) as stream:raw=stream.read(32*1024**2+1)
 assert len(raw)<=32*1024**2
 return raw
rows=[];identity=None
for entry in git(['ls-tree','-r','-z',base,'--',str(E.relative_to(R))]).split(b'\0'):
 if not entry:continue
 header,name=entry.split(b'\t',1);name=name.decode();parts=Path(name).parts
 if any(n in ['parameters.bin','compression_prover_key.bin','cleanup126-rlibs'] for n in parts) or '3c84244afc5e1a4f' in name:continue
 if not name.startswith(prefix) or Path(name).parts[-2:]!=('source-context','recorder.py') or header.split()[2].decode()!=blob:continue
 path=guarded(R/name)
 if not path.exists():continue
 s=path.lstat()
 if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or s.st_uid!=os.getuid() or s.st_size!=len(anchor_raw):continue
 rel=Path(name).relative_to(E.relative_to(R));run=rel.parts[0]
 recraw=retained_json(E/run/'receipt.json');afterraw=retained_json(E/(run+'-source-after.json'))
 if recraw is None or afterraw is None:continue
 rec=json.loads(recraw);after=json.loads(afterraw)
 if not (rec.get('tree_empty') is True and rec.get('group_empty') is True and rec.get('leftovers_killed') is False and after.get('source_unchanged') is True):continue
 current=(stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid)
 if identity is not None and current!=identity:continue
 assert read(path)==anchor_raw;identity=current
 rows.append(dict(path=str(rel),bytes=s.st_size,sha256=expected,mode=current[0],uid=s.st_uid,gid=s.st_gid,inode=s.st_ino,device=s.st_dev,mtime_ns=s.st_mtime_ns,atime_ns=s.st_atime_ns,closed_receipt_sha256=sha(recraw),source_after_sha256=sha(afterraw),original_exit_code=rec.get('exit_code'),original_stop_reason=rec.get('stop_reason')))
 if len(rows)==256:break
assert len(rows)>=64 and len({(r['device'],r['inode']) for r in rows})==len(rows)
stage=guarded(P/'closed-context-sharing075001');stage.mkdir(mode=0o700,exist_ok=False)
anchor=guarded(E/rows[0]['path'])
plan=dict(format='core038.closed-context-sharing075.v1',source_commit=base,rows=rows,anchor=rows[0]['path'],sha256=expected,controller_sha256=sha(read(Path(__file__))),restoration='All raw paths, bytes, modes and owners remain. Only closed immutable published monitor source copies share one inode. Before independent mutation or timestamp-sensitive historical consumers, make independent complete copies and restore each recorded timestamp. No actual source/tool, receipt, proof, status or authority is changed.',validation_acceptance=False)
plan_path=stage/'plan.json';plan_path.write_text(json.dumps(plan,indent=2)+'\n');(stage/'controller.py').write_bytes(read(Path(__file__)))
sync_retained([anchor,plan_path,stage/'controller.py'],[anchor.parent,stage,stage.parent])
for row in rows[1:]:
 path=guarded(E/row['path']);s=path.lstat();assert (s.st_ino,s.st_dev,s.st_nlink)==(row['inode'],row['device'],1) and read(path)==anchor_raw
 temporary=guarded(path.parent/'.context-share075.tmp');assert not temporary.exists()
 os.link(anchor,temporary);sync_retained([],[path.parent]);os.replace(temporary,path);sync_retained([],[path.parent])
anchor_info=anchor.lstat()
for row in rows:
 path=guarded(E/row['path']);s=path.lstat()
 assert (s.st_ino,s.st_dev,s.st_nlink,s.st_size)==(anchor_info.st_ino,anchor_info.st_dev,len(rows),len(anchor_raw))
 assert (stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid)==identity and read(path)==anchor_raw
result=dict(format='core038.closed-context-sharing075-result.v1',raw_paths_preserved=len(rows),unique_bytes_reclaimed=(len(rows)-1)*len(anchor_raw),sha256=expected,all_raw_paths_bytes_modes_owners_preserved=True,validation_acceptance=False,whole_product_complete=False)
public_plan=E/'closed-context-sharing075-plan.json';public_plan.write_bytes(read(plan_path));out=E/'closed-context-sharing075-result.json';out.write_text(json.dumps(result,indent=2)+'\n');sync_retained([public_plan,out],[E])
print(json.dumps(result))
