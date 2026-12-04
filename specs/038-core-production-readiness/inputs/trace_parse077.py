"""Complete-endpoint persistence trace parser; published historical parser stays unchanged."""
import re
from decimal import Decimal
from pathlib import Path
def parse_io_trace(text,root,history):
 root=Path(root)
 if not root.is_absolute() or '..' in root.parts:raise ValueError('PhaseTraceRoot')
 def role(path,publication=False):
  p=Path(path)
  if p.parent==root/'journal':
   if re.fullmatch(r'operation-operation-000[01]\.json',p.name):return 'commit_support'
   m=re.fullmatch(r'journal-(\d{20})\.json',p.name)
   if m and int(m[1]) in [history+1,history+2]:return 'commit_transition' if publication else 'record_read_sync'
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
   if p in [root.parent,root,root/'journal',root/'responses',root/'observations']:
    entry['role']=pending_dir.pop(path,'other');entry['kind']='directory'
   else:
    entry['role']=role(path);entry['kind']='file';pending_dir[str(p.parent)]=entry['role']
   syncs.append(entry)
  elif rename:
   paths=re.findall(r'"([^"]*)"',rename[2])
   if (len(paths)!=2 or Path(paths[0]).parent!=root/'journal' or Path(paths[1]).parent!=root/'journal'
       or paths[0] not in pending_temp):raise ValueError('PhaseTraceUnpairedRename')
   entry=pending_temp.pop(paths[0]);entry['role']=role(paths[1],True);entry['kind']='file';entry['published_path']=paths[1];syncs.append(entry)
   pending_dir[str(root/'journal')]=entry['role'];renames.append({'from':paths[0],'to':paths[1],'role':entry['role'],'wall_ns':int(Decimal(rename[3])*10**9),'raw_line':line})
  elif re.search(r'\b(fsync|fdatasync|rename|renameat|renameat2)\(',line):raise ValueError('UnparsedPersistenceTrace:'+line)
 if pending_temp or pending_dir:raise ValueError('PhaseTraceIncompleteBarrier')
 groups=[]
 for group in ['commit_support','commit_transition','delivery','record_read_sync','other']:
  selected=[v for v in syncs if v['role']==group];groups.append({'role':group,'calls':len(selected),'file_calls':sum(v['kind']=='file' for v in selected),'directory_calls':sum(v['kind']=='directory' for v in selected),'reported_wall_ns':sum(v['wall_ns'] for v in selected)})
 if any(v['calls']<4 for v in groups if v['role'] in ['commit_support','commit_transition','delivery']):raise ValueError('PhaseTraceBarrierCoverage')
 return syncs,renames,groups
