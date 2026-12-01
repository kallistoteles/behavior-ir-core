"""Attribute actual persistence syscalls by complete publication and response paths."""
import hashlib,json,os,re,stat,subprocess,sys,time
from decimal import Decimal
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from source_manifest import verify
from endpoint_baseline import checked,executable_digest,environment,validate_result
from endpoint_compare import compare
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(read(guarded(p)))
plan=load(F/'inputs/phase-profile-io-001.json');quality=load(F/plan['published_quality']);verify(R,E,quality['files_manifest'])
restored=load(E/'phase-profile-source-restored-001.json');assert restored['all_native_inputs_match_published']
run=plan['compiled_source_run'];receipt=load(E/run/'receipt.json');after=load(E/(run+'-source-after.json'));built=load(E/(run+'-subject.json'))
assert receipt['exit_code']==0 and receipt['stop_reason'] is None and receipt['tree_empty'] and receipt['group_empty'] and not receipt['leftovers_killed'] and after['source_unchanged']
assert built['files_manifest']==restored['instrumented_source_manifest']
project,_=checked(plan['project']);binary=guarded(project/'endpoint.exe');assert executable_digest(binary)==plan['binary_sha256']
tracer=guarded(Path(plan['tracer']));tracer_sha=executable_digest(tracer)
previous=load(E/'commit-syscall-diagnosis-001.json');assert tracer_sha==previous['command']['tracer_sha256']
out=guarded(P/'phase-profile-io001');out.mkdir(mode=0o700,exist_ok=False)
root=guarded(P/'tmp/endpoint-phase-profile-io-n256-h8');assert not root.exists();trace=guarded(out/'syscalls.txt');case=plan['case']
commands=[]
for mode in ['run','restart']:
 native=[str(binary),mode,str(root)]
 if mode=='run':native += [str(case[k]) for k in ['population','history','warmup','samples']]
 argv=[str(tracer),'-f','--always-show-pid','-qq','-ttt','-T','-yy','-s','4096','-e','trace=fsync,fdatasync,rename,renameat,renameat2','-o',str(trace),*native] if mode=='run' else native
 started=time.monotonic_ns();child=subprocess.run(argv,cwd=project,env=environment(),capture_output=True,timeout=600)
 guarded(out/(mode+'.stdout.txt')).write_bytes(child.stdout);guarded(out/(mode+'.stderr.txt')).write_bytes(child.stderr)
 command={'mode':mode,'argv':argv,'exit_code':child.returncode,'process_wall_ns':time.monotonic_ns()-started};commands.append(command)
 guarded(out/(mode+'.command.json')).write_text(json.dumps(command,indent=2)+'\n');assert child.returncode==0
native=load(root/'result.json');validate_result(native,case);restart=load(root/'restart-result.json')
assert restart['exact_original_response'] and restart['no_append'] and restart['history']==native['final_history']
rows=compare(P/'tmp/endpoint-phase-profile-base-n256-h8',root)
raw_manifest=read(guarded(E/'phase-profile-pilot-001/manifest.json'));manifest=json.loads(raw_manifest);archive=read(guarded(E/'phase-profile-pilot-001/inputs.tar.xz'))
assert len(archive)==manifest['archive_bytes'] and sha(archive)==manifest['archive_sha256']
old_root=P/'tmp/endpoint-phase-profile-base-n256-h8';retained={v['path']:v for v in manifest['entries']};mapping=[]
for row in rows:
 name=row['path'] if 'path' in row else row['relative_path']
 prior=retained[str(old_root/name)];current=guarded(root/name);s=current.lstat();assert stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode)==prior['mode']
 data=read(current);assert len(data)==prior['bytes'] and sha(data)==prior['sha256']
 mapping.append({'path':str(current),'relative_path':name,'bytes':len(data),'sha256':sha(data),'mode':prior['mode'],'archive_member':prior['archive_member']})
directories=[]
for d in [root,root/'journal',root/'responses']:
 p=guarded(d);s=p.lstat();assert stat.S_ISDIR(s.st_mode) and s.st_uid==os.getuid();directories.append({'path':str(p),'mode':stat.S_IMODE(s.st_mode)})
def role(path):
 p=Path(path)
 if p.parent==root/'journal':
  if re.fullmatch(r'operation-operation-000[01]\.json',p.name):return 'commit_support'
  m=re.fullmatch(r'journal-(\d{20})\.json',p.name)
  if m and int(m[1]) in [case['history']+1,case['history']+2]:return 'commit_transition'
 if p.parent==root/'responses' and re.fullmatch(r'response-000[01]\.json',p.name):return 'delivery'
 return 'other'
pending_temp={};pending_dir={};syncs=[];renames=[]
for line in read(trace).decode().splitlines():
 sync=re.search(r'\b(fsync|fdatasync)\(\d+<([^>]*)>\)\s+=\s+0\s+<([0-9.]+)>',line)
 rename=re.search(r'\b(rename|renameat|renameat2)\((.*)\)\s+=\s+0\s+<([0-9.]+)>',line)
 if sync:
  path=sync[2];p=Path(path);ns=int(Decimal(sync[3])*10**9);entry={'syscall':sync[1],'path':path,'wall_ns':ns,'raw_line':line}
  assert p==root.parent or p==root or root in p.parents
  if p.parent==root/'journal' and p.name.startswith('journal-stage-') and p.suffix=='.tmp':
   assert path not in pending_temp;pending_temp[path]=entry;continue
  if p in [root.parent,root,root/'journal',root/'responses']:
   entry['role']=pending_dir.pop(path,'other');entry['kind']='directory'
  else:
   entry['role']=role(path);entry['kind']='file';pending_dir[str(p.parent)]=entry['role']
  syncs.append(entry)
 elif rename:
  paths=re.findall(r'"([^"]*)"',rename[2]);assert len(paths)==2 and Path(paths[0]).parent==root/'journal' and Path(paths[1]).parent==root/'journal'
  entry=pending_temp.pop(paths[0]);entry['role']=role(paths[1]);entry['kind']='file';entry['published_path']=paths[1];syncs.append(entry)
  pending_dir[str(root/'journal')]=entry['role'];renames.append({'from':paths[0],'to':paths[1],'role':entry['role'],'wall_ns':int(Decimal(rename[3])*10**9),'raw_line':line})
 elif re.search(r'\b(fsync|fdatasync|rename|renameat|renameat2)\(',line):raise ValueError('UnparsedPersistenceTrace:'+line)
assert not pending_temp and not pending_dir
groups=[]
for group in ['commit_support','commit_transition','delivery','other']:
 selected=[v for v in syncs if v['role']==group];groups.append({'role':group,'calls':len(selected),'file_calls':sum(v['kind']=='file' for v in selected),'directory_calls':sum(v['kind']=='directory' for v in selected),'reported_wall_ns':sum(v['wall_ns'] for v in selected)})
assert all(v['calls']>=4 for v in groups if v['role']!='other')
retention={'archive':'evidence/phase-profile-pilot-001/inputs.tar.xz','archive_bytes':len(archive),'archive_sha256':sha(archive),'manifest_sha256':sha(raw_manifest),'files':mapping,'directories':directories,'restore':'Restore each path from its recorded standard archive_member with the exact bytes/hash/mode; restore directory modes. All unique trace/timing/log/command results are retained separately.'}
for name in ['result.json','restart-result.json']:guarded(out/name).write_bytes(read(guarded(root/name)))
unique={}
for p in guarded(out).iterdir():
 if p.name in {'parameters.bin','compression_prover_key.bin'}:raise ValueError('ProtectedTraceEntry')
 p=guarded(p);unique[p.name]=read(p)
dest=guarded(E/'phase-profile-io-001');dest.mkdir(mode=0o700,exist_ok=False)
files=[]
for name,data in unique.items():guarded(dest/name).write_bytes(data);files.append({'path':name,'bytes':len(data),'sha256':sha(data)})
result={'format':'core038.native-phase-io-diagnosis.v1','plan_sha256':sha(read(guarded(F/'inputs/phase-profile-io-001.json'))),'tracer_sha256':tracer_sha,'binary_sha256':plan['binary_sha256'],'compiled_native_source_manifest':built['files_manifest'],'runtime_native_source_manifest':quality['files_manifest'],'commands':commands,'sync_groups':groups,'syncs':syncs,'renames':renames,'native_result':native,'restart_result':restart,'all_nontiming_originals_identical':True,'exact_original_files':len(rows),'original_retention':retention,'unique_files':files,'scope':plan['interpretation'],'controller_sha256':sha(read(guarded(Path(__file__)))),'whole_product_complete':False}
guarded(dest/'index.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'sync_groups':groups,'exact_original_files':len(rows),'cold_restart_no_append':True,'whole_product_complete':False}))
