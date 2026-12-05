"""Measure only changed Git metadata trees, without writing any shared objects."""
import collections,hashlib,json,os,resource,sys,zlib
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from publication092_retry import git,tree_rows,WORK

def selected_plan_path():
 return WORK/'plan.json'

def measure(plan):
 base=plan['base'];changes=collections.defaultdict(dict);known={''}
 for path in tree_rows(base):
  known.update('' if str(p)=='.' else str(p) for p in Path(path).parents)
 for row in plan['updates']:
  path=Path(row['path']);parent='' if str(path.parent)=='.' else str(path.parent)
  changes[parent][path.name]=None if row['mode']=='0' else (row['mode'],row['blob'])
 dirs={''}
 for path in plan['updates']:
  dirs.update('' if str(p)=='.' else str(p) for p in Path(path['path']).parents)
 nodes={}
 for directory in sorted(dirs,key=lambda d:(len(Path(d).parts),d),reverse=True):
  entries={}
  if directory in known:
   ref=base+(':'+directory if directory else '')
   for row in git(['ls-tree','-z',ref]).split(b'\0'):
    if not row:continue
    header,name=row.split(b'\t',1);mode,kind,oid=header.decode().split();entries[name.decode()]=(mode.lstrip('0'),oid)
  for name,value in changes[directory].items():
   if value is None:entries.pop(name,None)
   else:entries[name]=value
  body=b''
  for name,(mode,oid) in sorted(entries.items(),key=lambda item:item[0].encode()+(b'/' if item[1][0] in ['40000','040000'] else b'\0')):
   body+=mode.lstrip('0').encode()+b' '+name.encode()+b'\0'+bytes.fromhex(oid)
  oid=hashlib.sha1(b'tree '+str(len(body)).encode()+b'\0'+body).hexdigest();nodes[oid]=body
  assert git(['hash-object','-t','tree','--stdin'],body).decode().strip()==oid
  if directory:
   path=Path(directory);parent='' if str(path.parent)=='.' else str(path.parent)
   changes[parent][path.name]=('40000',oid) if entries else None
  else:root=oid
 checks=git(['cat-file','--batch-check'],('\n'.join(sorted(nodes))+'\n').encode()).decode().splitlines();missing=[]
 block=os.statvfs(F).f_frsize
 for row in checks:
  parts=row.split()
  if parts[1]=='missing':missing.append(parts[0])
  else:assert parts[1]=='tree' and int(parts[2])==len(nodes[parts[0]])
 objects=Path(git(['rev-parse','--git-path','objects']).decode().strip());objects=guarded(objects if objects.is_absolute() else R/objects)
 missing_directories={oid[:2] for oid in missing if not guarded(objects/oid[:2]).exists()}
 encoded=[len(zlib.compress(b'tree '+str(len(nodes[oid])).encode()+b'\0'+nodes[oid],1)) for oid in missing]
 return dict(root_tree=root,changed_tree_objects=len(missing),tree_payload_bytes=sum(len(nodes[o]) for o in missing),compressed_bytes=sum(encoded),filesystem_rounded_bytes=sum(((size+block-1)//block)*block for size in encoded),additional_commit_ref_allowance_bytes=131072+len(missing_directories)*block,new_object_directories=len(missing_directories),compression_level=1,shared_objects_written=False)

if __name__=='__main__':
 resource.setrlimit(resource.RLIMIT_CPU,(240,240));resource.setrlimit(resource.RLIMIT_AS,(8*1024**3,8*1024**3));resource.setrlimit(resource.RLIMIT_CORE,(0,0));os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 print(json.dumps(measure(json.loads(read(selected_plan_path())))))
