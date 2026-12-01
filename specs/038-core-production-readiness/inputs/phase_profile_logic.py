"""Pure source-frame, restoration and persistence-trace checks for the diagnosis."""
import hashlib,re
from decimal import Decimal
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
def require_closed(receipt,after,codes):
 if (type(receipt.get('exit_code')) is not int or receipt['exit_code'] not in codes
     or receipt.get('stop_reason') is not None or receipt.get('tree_empty') is not True
     or receipt.get('group_empty') is not True or receipt.get('leftovers_killed') is not False
     or after.get('source_unchanged') is not True):raise ValueError('PhaseProfileUnclosed')
def check_inverse_frame(originals,values,patches,suffix_path,suffix):
 if set(originals)!=set(values) or not suffix or not values[suffix_path].endswith(suffix):raise ValueError('PhaseProfileFrameSuffix')
 inverse=dict(values);inverse[suffix_path]=inverse[suffix_path][:-len(suffix)]
 for patch in reversed(patches):
  before=patch['before'].encode();after=patch['after'].encode();path=patch['path']
  if path not in inverse or inverse[path].count(after)!=1:raise ValueError('PhaseProfileFrameAmbiguity')
  inverse[path]=inverse[path].replace(after,before,1)
 if inverse!=originals:raise ValueError('PhaseProfileOutsideFrameChange')
def expected_variant_inputs(original,files):
 changes={v['path']:v for v in files};paths={v['path'] for v in original}
 if len(paths)!=len(original) or len(changes)!=len(files) or not set(changes)<=paths:raise ValueError('PhaseProfileUnexpectedInput')
 return [{'path':v['path'],'bytes':changes[v['path']]['after']['bytes'],'sha256':changes[v['path']]['after']['sha256']} if v['path'] in changes else dict(v) for v in sorted(original,key=lambda v:v['path'])]
def restore_payload(row,current,mode,before):
 if (mode!=row['mode'] or len(current)!=row['after']['bytes'] or sha(current)!=row['after']['sha256']
     or len(before)!=row['before']['bytes'] or sha(before)!=row['before']['sha256']):raise ValueError('PhaseProfileUnexpectedRestoreSource')
 return before
def ordered_payload_index(values):
 return [{'path':name,'bytes':len(data),'sha256':sha(data)} for name,data in sorted(values.items())]
def parse_io_trace(text,root,history):
 root=Path(root)
 if not root.is_absolute() or '..' in root.parts:raise ValueError('PhaseTraceRoot')
 def role(path):
  p=Path(path)
  if p.parent==root/'journal':
   if re.fullmatch(r'operation-operation-000[01]\.json',p.name):return 'commit_support'
   m=re.fullmatch(r'journal-(\d{20})\.json',p.name)
   if m and int(m[1]) in [history+1,history+2]:return 'commit_transition'
  if p.parent==root/'responses' and re.fullmatch(r'response-000[01]\.json',p.name):return 'delivery'
  return 'other'
 pending_temp={};pending_dir={};syncs=[];renames=[]
 for line in text.splitlines():
  sync=re.search(r'\b(fsync|fdatasync)\(\d+<([^>]*)>\)\s+=\s+0\s+<([0-9.]+)>',line)
  rename=re.search(r'\b(rename|renameat|renameat2)\((.*)\)\s+=\s+0\s+<([0-9.]+)>',line)
  if sync:
   path=sync[2];p=Path(path);entry={'syscall':sync[1],'path':path,'wall_ns':int(Decimal(sync[3])*10**9),'raw_line':line}
   if not p.is_absolute() or '..' in p.parts or not (p==root.parent or p==root or root in p.parents):raise ValueError('PhaseTraceForeignPath')
   if p.parent==root/'journal' and p.name.startswith('journal-stage-') and p.suffix=='.tmp':
    if path in pending_temp:raise ValueError('PhaseTraceRepeatedStagingSync')
    pending_temp[path]=entry;continue
   if p in [root.parent,root,root/'journal',root/'responses']:
    entry['role']=pending_dir.pop(path,'other');entry['kind']='directory'
   else:
    entry['role']=role(path);entry['kind']='file';pending_dir[str(p.parent)]=entry['role']
   syncs.append(entry)
  elif rename:
   paths=re.findall(r'"([^"]*)"',rename[2])
   if (len(paths)!=2 or Path(paths[0]).parent!=root/'journal' or Path(paths[1]).parent!=root/'journal'
       or paths[0] not in pending_temp):raise ValueError('PhaseTraceUnpairedRename')
   entry=pending_temp.pop(paths[0]);entry['role']=role(paths[1]);entry['kind']='file';entry['published_path']=paths[1];syncs.append(entry)
   pending_dir[str(root/'journal')]=entry['role'];renames.append({'from':paths[0],'to':paths[1],'role':entry['role'],'wall_ns':int(Decimal(rename[3])*10**9),'raw_line':line})
  elif re.search(r'\b(fsync|fdatasync|rename|renameat|renameat2)\(',line):raise ValueError('UnparsedPersistenceTrace:'+line)
 if pending_temp or pending_dir:raise ValueError('PhaseTraceIncompleteBarrier')
 groups=[]
 for group in ['commit_support','commit_transition','delivery','other']:
  selected=[v for v in syncs if v['role']==group];groups.append({'role':group,'calls':len(selected),'file_calls':sum(v['kind']=='file' for v in selected),'directory_calls':sum(v['kind']=='directory' for v in selected),'reported_wall_ns':sum(v['wall_ns'] for v in selected)})
 if any(v['calls']<4 for v in groups if v['role']!='other'):raise ValueError('PhaseTraceBarrierCoverage')
 return syncs,renames,groups
