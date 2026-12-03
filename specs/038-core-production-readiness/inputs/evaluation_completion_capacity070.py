"""Relocate fourteen closed068/069 control archives without discarding bytes."""
import hashlib,json,os,resource,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3]; F=R/'specs/038-core-production-readiness'; P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
from retention_io068 import sync_retained
resource.setrlimit(resource.RLIMIT_CPU,(60,60)); resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2))
assert not guarded(P/'active-tree.json').exists()
stage=guarded(P/'completion-capacity070001'); stage.mkdir(mode=0o700,exist_ok=False)
guarded(stage/'controller.py').write_bytes(read(Path(__file__)))
rows=[]
names=['normalization069'+name+'-storage069.json' for name in ['booleantype001','sometype001','sometype002','conversionimage001','conversionimage002','weakroot001','axiomroot002']]
names += ['operator068'+name+'-storage068.json' for name in ['enumtarget001','derivedorder001','tielast001','reversesum001','axiomroot001','negate001','weakroot001']]
sha=lambda raw:hashlib.sha256(raw).hexdigest()
for name in names:
    ledger=F/'evidence'/name; raw=read(ledger); d=json.loads(raw)
    require_closed(json.loads(read(F/'evidence'/d['run']/'receipt.json')),json.loads(read(F/'evidence'/(d['run']+'-source-after.json'))),{1})
    source=guarded(d['compiled_archive']); target=guarded(stage/(d['work']+'.tar.gz')); info=source.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid() and info.st_nlink==1
    body=read(source); assert (len(body),sha(body))==(d['compiled_archive_bytes'],d['compiled_archive_sha256'])
    rows.append(dict(source=str(source),target=str(target),bytes=len(body),sha256=sha(body),inode=info.st_ino,device=info.st_dev,mode=stat.S_IMODE(info.st_mode),uid=info.st_uid,gid=info.st_gid,mtime_ns=info.st_mtime_ns,atime_ns=info.st_atime_ns,ledger=str(ledger),ledger_sha256=sha(raw)))
plan=dict(format='core038.completion-capacity070.v1',rows=rows,restoration='Rename exact complete archive bytes back to source paths before historical raw-path consumers; verify bytes/SHA/metadata against immutable original storage ledgers. Original proof failures remain failures.',validation_acceptance=False)
guarded(stage/'plan.json').write_text(json.dumps(plan,indent=2)+'\n'); sync_retained([stage/'controller.py',stage/'plan.json'],[stage,stage.parent])
for row in rows:
    source,target=guarded(row['source']),guarded(row['target']); assert not target.exists()
    assert source.lstat().st_ino==row['inode'] and sha(read(source))==row['sha256']
    source.rename(target); sync_retained([target],[target.parent,source.parent])
    assert target.lstat().st_ino==row['inode'] and sha(read(target))==row['sha256']
result=dict(plan=plan,temporary_reclaimed_bytes=sum(row['bytes'] for row in rows),cache_delta_bytes=0,all_original_bytes_preserved=True)
guarded(stage/'result.json').write_text(json.dumps(result,indent=2)+'\n'); sync_retained([stage/'result.json'],[stage])
guarded(F/'evidence/completion-capacity070001.json').write_bytes(read(stage/'result.json'))
print(json.dumps({key:result[key] for key in ['temporary_reclaimed_bytes','cache_delta_bytes','all_original_bytes_preserved']}))
