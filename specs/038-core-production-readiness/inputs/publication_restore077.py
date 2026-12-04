"""Restartable complete restoration of qualified publication reserves."""
import hashlib,json,os,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from retention_io068 import sync_retained

def restore_reserve(rows,stage):
 stage=guarded(stage);completed=[];errors=[]
 for index,row in enumerate(rows):
  try:
   path=guarded(Path(row['path']));copy=guarded(Path(row['copy']));raw=read(copy)
   assert (len(raw),hashlib.sha256(raw).hexdigest())==(row['bytes'],row['sha256'])
   assert row['uid']==os.getuid()
   temporary=guarded(Path(row['restore_stage']))
   assert temporary==path.with_name(path.name+'.publication076-restore')
   if path.exists():
    info=path.lstat();assert stat.S_ISREG(info.st_mode) and info.st_uid==row['uid'] and info.st_nlink==1
    assert read(path)==raw
   else:
    if temporary.exists():
     info=temporary.lstat();assert stat.S_ISREG(info.st_mode) and info.st_uid==row['uid'] and info.st_nlink==1 and stat.S_IMODE(info.st_mode)==0o600
     descriptor=os.open(temporary,os.O_WRONLY|os.O_TRUNC)
    else:descriptor=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(descriptor,'wb') as stream:
     stream.write(raw);stream.flush();os.fsync(stream.fileno())
    assert read(temporary)==raw and not path.exists()
    os.replace(temporary,path)
   os.chmod(path,row['mode']);os.chown(path,row['uid'],row['gid'])
   assert read(path)==raw
   os.utime(path,ns=(row['atime_ns'],row['mtime_ns']))
   sync_retained([path],[path.parent])
   info=path.lstat()
   assert (stat.S_IMODE(info.st_mode),info.st_uid,info.st_gid,info.st_atime_ns,info.st_mtime_ns)==(row['mode'],row['uid'],row['gid'],row['atime_ns'],row['mtime_ns'])
   completed.append(index)
  except Exception as error:errors.append(error)
  try:
   journal=guarded(stage/'restoration-journal.json');temporary_journal=guarded(stage/'restoration-journal.json.tmp')
   with temporary_journal.open('w') as stream:
    json.dump(dict(attempted=index+1,total=len(rows),completed=completed,failures=[str(e) for e in errors]),stream);stream.write('\n');stream.flush();os.fsync(stream.fileno())
   os.replace(temporary_journal,journal);sync_retained([journal],[stage])
  except Exception as error:errors.append(error)
 if errors:raise ExceptionGroup('Publication reserve restoration incomplete; retry from durable plan',errors)
 return len(completed)

if __name__=='__main__':
 import resource
 resource.setrlimit(resource.RLIMIT_CPU,(240,240));resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 stage=guarded(P/'diagnosis-index-reserve077001')
 plan=json.loads(read(stage/'plan.json'))
 assert plan['base']=='69477c371f01c26fb270249b267bf6403d982f2f'
 print(json.dumps(dict(restored=restore_reserve(plan['rows'],stage))))
