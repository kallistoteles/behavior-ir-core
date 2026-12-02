"""Standard complete archive of actual-production primitive subjects and failures."""
import gzip,hashlib,io,json,os,re,stat,subprocess,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from source_manifest import verify
from phase_profile_logic import require_closed
from endpoint_baseline import executable_digest
sha=lambda x:hashlib.sha256(x).hexdigest()
def load(p):return json.loads(read(guarded(p)))
def decoded(p):
 raw=read(guarded(p))
 if p.suffix=='.gz':
  with gzip.GzipFile(fileobj=io.BytesIO(raw))as stream:raw=stream.read(32*1024**2+1)
 assert len(raw)<=32*1024**2
 return raw
own=sys.argv[1];assert re.fullmatch('native-primitive-retain[0-9]+',own)
stage=guarded(P/'native-primitive-retention'/own);stage.mkdir(mode=0o700,parents=True,exist_ok=False)
guarded(stage/'controller.py').write_bytes(read(guarded(Path(__file__))))
quality=load(E/'current-native-quality-016.json');current=verify(R,E,quality['files_manifest'])
check=subprocess.run([sys.executable,'-B',str(F/'inputs/native_primitive_quality.py'),'check'],cwd=R,capture_output=True,timeout=60)
assert check.returncode==0
for suffix,raw in [('stdout.txt',check.stdout),('stderr.txt',check.stderr)]:guarded(stage/('quality-check.'+suffix)).write_bytes(raw)
policy=load(F/'inputs/native-primitive-retention-policy.json');assert policy['ordinary_file_bytes']==32*1024**2 and policy['stream_block_bytes']==65536
roots=load(F/'inputs/native-primitive-roots.json');assert len(roots)==9
registered={row['path']:row for row in policy['proof_transport_scope']};assert len(registered)==4
for row in registered.values():
 require_closed(load(E/row['successful_run']/'receipt.json'),load(E/(row['successful_run']+'-source-after.json')),{0})
 assert sha(read(guarded(Path(row['result_path']))))==row['result_sha256']
# The only native variants are the two annotation frames and explicit wrong/benign controls.
old=load(E/'current-native-quality-015.json');variants={'original':{row['path']:row for row in load(E/old['files_manifest']['path'])}}
value=dict(variants['original'])
for name,folder in [('selection','native-primitive-annotations-source-001'),('baseline','native-primitive-annotations-source-002')]:
 for row in load(E/folder/'frame.json')['files']:
  assert value[row['path']]['sha256']==row['before_sha256']
  raw=read(E/folder/row['after_file']);assert sha(raw)==row['after_sha256']
  value[row['path']]={'path':row['path'],'bytes':len(raw),'sha256':sha(raw)}
 variants[name]=dict(value)
assert variants['baseline']=={row['path']:row for row in current}
owner_path='crates/behavior-core/src/semantic/types.rs'
for name in ['wrong','benign']:
 raw=read(E/('native-primitive-'+name+'-source-001')/'after.rs');variant=dict(value);variant[owner_path]={'path':owner_path,'bytes':len(raw),'sha256':sha(raw)};variants[name]=variant
paths=set();aliases={};closures=[];subjects=[];works={}
def add(p):paths.add(guarded(p))
def walk(base):
 base=guarded(base)
 for name in sorted(os.listdir(base)):
  if name in ['compiled','imports','parameters.bin','compression_prover_key.bin','probe.exe','link-smoke']:continue
  path=guarded(base/name);st=path.lstat()
  if stat.S_ISDIR(st.st_mode):walk(path)
  else:assert stat.S_ISREG(st.st_mode);add(path)
def receipt(run):
 raw=guarded(E/run/'receipt.json');z=guarded(E/run/'receipt.json.gz')
 if raw.exists():return read(raw)
 data=decoded(z)
 ledger=load(E/'failure-receipt-preservation-native049002-plan.json')
 row=next(row for row in ledger['rows']if row['path']==str(raw.relative_to(R)))
 backup=guarded(Path(row['backup']));assert read(backup)==data and sha(data)==row['sha256']
 aliases[raw]=(backup,row['mode']);return data
for name in sorted(os.listdir(guarded(E))):
 if not (name.startswith('native-primitive-')or name.startswith(('allocation-phase27-','allocation-phase28-'))or name in ['canonical-035','canonical-036','canonical-037']):continue
 if name==own:continue
 entry=guarded(E/name);st=entry.lstat()
 if not stat.S_ISDIR(st.st_mode):continue
 if not guarded(entry/'receipt.json').exists()and not guarded(entry/'receipt.json.gz').exists():continue
 rr=receipt(name);r=json.loads(rr);araw=read(E/(name+'-source-after.json'));after=json.loads(araw)
 if name in ['canonical-035','canonical-036','native-primitive-weak-proof001','native-primitive-retain002','native-primitive-retain003']:
  assert r['exit_code']==-9 and r['stop_reason']==('CacheGrowthLimit'if name=='native-primitive-weak-proof001'else'ArtifactGrowthLimit'if name in ['native-primitive-retain002','native-primitive-retain003']else'WallLimit')
  assert r['tree_empty']is True and r['group_empty']is True and after['source_unchanged']is True
 else:require_closed(r,after,{0,1})
 subject_path=E/(name+'-subject.json');sraw=read(subject_path);s=json.loads(sraw)
 assert sha(sraw)==r['source_subject_ref']['sha256']and after['manifest']=={k:v for k,v in s['files_manifest'].items()if k!='root_id'}
 manifest_path=E/s['files_manifest']['path'];mraw=read(manifest_path);assert (len(mraw),sha(mraw))==(s['files_manifest']['bytes'],s['files_manifest']['sha256'])
 candidates=[key for key,v in variants.items()if v=={row['path']:row for row in json.loads(mraw)}];assert len(candidates)==1
 assert sha(read(entry/'stdout.txt'))==r['stdout_sha256']and sha(read(entry/'stderr.txt'))==r['stderr_sha256']
 closures.append({'run':name,'exit_code':r['exit_code'],'stop_reason':r['stop_reason'],'leftovers_killed':r['leftovers_killed'],'wall_ns':r['wall_ns'],'native_variant':candidates[0],'receipt_sha256':sha(rr),'source_after_sha256':sha(araw)})
 walk(entry);add(subject_path);add(E/(name+'-source-after.json'));add(manifest_path)
 for i,arg in enumerate(r['argv']):
  leaf=Path(arg).name
  if leaf not in ['typing_extract.py','native_primitive_proof.py','native_primitive_native.py']:continue
  workname=r['argv'][i+1];assert re.fullmatch('[a-zA-Z0-9-]+',workname)
  group={'typing_extract.py':'typing-extractions','native_primitive_proof.py':'native-primitive-proofs','native_primitive_native.py':'native-primitive-native'}[leaf]
  work=guarded(P/group/workname);works[(leaf,workname)]=name;walk(work)
  if leaf=='typing_extract.py':
   body=read(work/'types.rs');assert sha(body)==variants[candidates[0]][owner_path]['sha256']
  elif leaf=='native_primitive_proof.py':
   proof_subject=load(work/'subject.json');producer=guarded(P/'typing-extractions'/proof_subject['producer_work'])
   for module,filename in [('BehaviorCore.Types','Types.lean'),('BehaviorCore.Funs','Funs.lean')]:assert read(work/'project'/(module.replace('.','/')+'.lean'))==read(producer/'generated'/filename)
   for row in proof_subject['sources']:
    raw=read(work/'project'/(row['module'].replace('.','/')+'.lean'));assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
   subjects.append({'run':name,'work':workname,**proof_subject})
byrun={row['run']:row for row in closures};assert len(byrun)==len(closures)
for workname,run in [('proof1','native-primitive-proof001'),('benign1','native-primitive-benign-proof001')]:
 work=guarded(P/'native-primitive-proofs'/workname);d=load(work/'check/result.json');subject=load(work/'subject.json')
 assert byrun[run]['exit_code']==0 and byrun[run]['stop_reason']is None and d['status']=='proved_for_declared_subject'
 assert len(d['audit'])==9 and d['export_policy']['declaration_count']==3062 and load(work/'roots.json')==roots
 assert d['literal_replay_control']['rejection_exit_code']==1 and b'fresh default kernel accepts'in read(work/'check/fresh-kernel/stdout.txt')
 producer=guarded(P/'typing-extractions'/subject['producer_work']);ps=load(producer/'subject.json');outcome=load(producer/'result.json');body=load(producer/'body-closure.json')
 assert ps['source_mode']=='production'and ps['source_root']==str(R)and ps['projection']is None
 assert outcome['charon_succeeded']and outcome['aeneas_succeeded']and body['complete']and len(body['methods'])==2
 for row in subject['sources']:
  if row['module'].startswith('Core038.'):assert read(work/'project'/(row['module'].replace('.','/')+'.lean'))==read(F/'model'/(row['module'].replace('.','/')+'.lean'))
wrong=guarded(P/'native-primitive-proofs/wrong1');assert byrun['native-primitive-wrong-model001']['exit_code']==1
assert load(wrong/'BehaviorCore.Types.command.json')['exit_code']==0 and load(wrong/'BehaviorCore.Funs.command.json')['exit_code']==0
assert load(wrong/'Core038.NativePrimitives.command.json')['exit_code']==1 and '⊢ False'in read(wrong/'Core038.NativePrimitives.stdout.txt').decode()
for workname,run,message in [('weakaudit1','native-primitive-weak-audit001',b'Wrong expected theorem type'),('axiomaudit1','native-primitive-axiom-audit001',b'Unexpected transitive axiom')]:
 work=guarded(P/'native-primitive-proofs'/workname);assert byrun[run]['exit_code']==1
 assert load(work/'Core038.NativePrimitives.command.json')['exit_code']==0 and load(work/'Audit.command.json')['exit_code']==1 and message in read(work/'Audit.stdout.txt')
for kind in ['wrong','benign']:
 folder=E/('native-primitive-'+kind+'-source-001');assert load(folder/'restored.json')['exact_before_bytes']is True
 assert read(folder/'before.rs')==read(R/owner_path)
# Preserve the nonabsolute command rejection without pretending that a child ran.
pre=E/'native-primitive-wrong-extract001-subject.json';predata=load(pre);assert not Path(predata['argv'][0]).is_absolute();add(pre)
native=guarded(P/'native-primitive-native/probe1');nr=load(native/'result.json');assert nr['all_observed_results_match']and nr['permission_call_count']==131072 and nr['numeric_cases']==4
raw=read(native/'matrix.stdout.txt');assert len(raw)==nr['complete_packed_matrix_bytes']and sha(raw)==nr['complete_packed_matrix_sha256']
assert load(native/'compile.command.json')['exit_code']==0 and load(native/'matrix.command.json')['exit_code']==0 and executable_digest(native/'probe.exe')==nr['binary_sha256']
for row in nr['libraries']:assert sha(read(guarded(Path(row['path']))))==row['sha256']
for row in registered.values():assert (len(read(guarded(Path(row['path'])))),sha(read(guarded(Path(row['path'])))))==(row['bytes'],row['sha256'])
# Restore-owned standard imports and original failure receipts are explicit aliases.
# Compiled backend libraries are locked external inputs, like the SDK.
contexts=[subject['application_imports']for subject in subjects]
assert contexts and all(context['entries']==contexts[0]['entries']for context in contexts)
backend=guarded(Path(load(F/'inputs/tools.json')['backend']))
source_root=guarded(stage/'backend-library-sources');source_root.mkdir()
source_refs=[]
def library_source(base,relative=Path('.')):
 for filename in sorted(os.listdir(guarded(base))):
  if filename in ['parameters.bin','compression_prover_key.bin','.lake','compiled','imports']:continue
  path=guarded(base/filename);rel=relative/filename
  st=path.lstat()
  if stat.S_ISDIR(st.st_mode):
   if relative!=Path('.')or filename in ['Aeneas','AeneasMeta']:library_source(path,rel)
  elif path.suffix=='.lean'or filename in ['lake-manifest.json','lean-toolchain']:
   assert stat.S_ISREG(st.st_mode);raw=read(path);target=guarded(source_root/rel);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw);add(target)
   source_refs.append({'original':str(path),'retained':str(target),'bytes':len(raw),'sha256':sha(raw)})
library_source(backend)
assert source_refs
bindings={'format':'core038.locked-backend-library-inputs.v1','backend':str(backend),'canonical_owned_import_root':str(P/'typing-proofs/shape002/imports'),'entries':contexts[0]['entries'],'source_files':source_refs,'scope':'Compiled .olean/.ilean/trace caches remain locked external inputs, like the SDK/compiler. Complete per-file identity catalog and complete backend library Lean/build source snapshot are retained. The complete literal good/invalid exports retain selected transitive proof declarations for fresh kernel replay. No inherited application proof acceptance is used.'}
bindings_path=guarded(stage/'locked-library-inputs.json');bindings_path.write_text(json.dumps(bindings,indent=2)+'\n');add(bindings_path)
# The first attempt's oversized reproducible cache bundle was rejected and reclaimed.
first=guarded(P/'native-primitive-retention/native-primitive-retain001')
for filename in ['controller.py','quality-check.stdout.txt','quality-check.stderr.txt']:add(first/filename)

for rel in ['typing-shape-proof002/receipt.json','typing-shape-proof002-source-after.json']:add(E/rel)
for name in sorted(os.listdir(guarded(E))):
 if name in ['parameters.bin','compression_prover_key.bin']:continue
 if name.startswith(('native-primitive-','allocation-phase27-','allocation-phase28-','receipt-preservation-native049','failure-receipt-preservation-native049','published-transport-reclaim-native049','cleanup139-native049','cleanup153-native-primitive-')):
  path=guarded(E/name)
  if path.is_dir():
   if not guarded(path/'receipt.json').exists()and not guarded(path/'receipt.json.gz').exists():walk(path)
  else:add(path)
for group,labels in [('closed-receipt-preservation',['native049001','native049002']),('closed-failure-receipt-preservation',['native049001','native049002'])]:
 for label in labels:walk(P/group/label)
walk(P/'native-primitive-catalog-source049')
for name in os.listdir(guarded(F/'inputs')):
 if name in ['parameters.bin','compression_prover_key.bin']:continue
 if name.startswith(('native_primitive','native-primitive','receipt-preservation-native049','failure-receipt-preservation-native049','allocation-phase27','allocation-phase28','test_allocation_phase27','test_allocation_phase28'))or name in ['run.py','typing_extract.py','cleanup139.py','cleanup153.py','closed_receipt_preserve.py','closed_failure_receipt_preserve.py','published_transport_reclaim.py','source_manifest.py','phase_profile_logic.py','model_gate.py','endpoint_baseline.py','tools.json','semantic-model-tools.json','coverage_inventory.py','coverage-inputs.json','profile-production-evidence160.json']:
  add(F/'inputs'/name)
for n in range(1,29):add(F/'inputs'/('allocation.json'if n==1 else'allocation-phase'+str(n)+'.json'))
for row in load(F/'inputs/semantic-model-tools.json')['checker_sources']:
 path=guarded(R/row['path']);raw=read(path);assert (len(raw),sha(raw))==(row['bytes'],row['sha256']);add(path)
for name in ['Core038.Numeric','Core038.ValueDomain','Core038.NativePrimitives']:add(F/'model'/(name.replace('.','/')+'.lean'))
for rel in ['evidence/current-native-quality-015.json','evidence/current-native-quality-016.json','evidence/ARCHIVE.md','coverage.json.gz','contracts/correspondence.md','checkpoint-049.md']:add(F/rel)
add(E/old['files_manifest']['path']);add(E/quality['files_manifest']['path']);add(stage/'controller.py');add(stage/'quality-check.stdout.txt');add(stage/'quality-check.stderr.txt')
entries=[];payloads={}
def fingerprint(path):
 path=guarded(path);st=path.lstat();assert stat.S_ISREG(st.st_mode)and st.st_uid==os.getuid()and st.st_size<=32*1024**2
 raw=read(path);assert len(raw)==st.st_size
 return len(raw),sha(raw),stat.S_IMODE(st.st_mode)
for logical in sorted(paths|set(aliases),key=str):
 source,mode=aliases.get(logical,(logical,None));size,h,actual_mode=fingerprint(source)
 if mode is None:mode=actual_mode
 member=h+'.payload';payloads.setdefault(member,source)
 entries.append({'path':str(logical),'root_id':'private'if logical.is_relative_to(P)else'repository','relative_path':str(logical.relative_to(P if logical.is_relative_to(P)else R)),'source_path':str(source),'bytes':size,'sha256':h,'mode':mode,'archive_member':member})
archive=guarded(stage/'inputs.tar.xz');members=[]
with tarfile.open(archive,'w:xz',preset=8)as tar:
 for member,path in sorted(payloads.items()):
  size,h,_=fingerprint(path);info=tarfile.TarInfo(member);info.size=size;info.mode=0o600;info.mtime=0
  with path.open('rb')as stream:tar.addfile(info,stream)
  members.append({'name':member,'bytes':size,'sha256':h})
with tarfile.open(archive,'r:xz')as tar:
 assert tar.getnames()==[row['name']for row in members]
 for row in members:
  with tar.extractfile(row['name'])as stream:raw=stream.read(32*1024**2+1)
  assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
for row in entries:assert fingerprint(Path(row['source_path']))[:2]==(row['bytes'],row['sha256'])
size,h,_=fingerprint(archive)
subject_refs=[]
for subject in subjects:
 subject_path=guarded(P/'native-primitive-proofs'/subject['work']/'subject.json');raw=read(subject_path)
 assert any(row['path']==str(subject_path)and row['sha256']==sha(raw)for row in entries)
 subject_refs.append({'run':subject['run'],'work':subject['work'],'path':str(subject_path),'bytes':len(raw),'sha256':sha(raw),'archive_member':sha(raw)+'.payload'})
manifest={'format':'core038.native-primitive-retention.v1','entries':entries,'members':members,'archive_bytes':size,'archive_sha256':h,'closures':closures,'proof_subjects':subject_refs,'pre_admission_rejection':{'subject':str(pre),'reason':'Nonabsolute argv0; V2CommandOrLimit before child admission; no receipt or proof acceptance.'},'ordinary_file_bytes':32*1024**2,'compression':policy['archive'],'scope':'Complete executed actual-source, independent model, roots, commands, diagnostics, good/invalid proof exports, native matrices and failure outcomes. Compiled application/probe/universal executables stay private with exact identities; backend compiled-library identity catalogs and complete Lean/build sources are retained. SDK/native/analysis tools and compiled backend caches remain pinned external inputs. Raw035/036 restoration aliases are backed by exact private originals. No whole-native/P1-P8/Safety or production-readiness claim.'}
mraw=(json.dumps(manifest,separators=(',',':'))+'\n').encode();assert len(mraw)<=32*1024**2
compressed=gzip.compress(mraw,compresslevel=9,mtime=0)
with gzip.GzipFile(fileobj=io.BytesIO(compressed))as stream:assert stream.read(32*1024**2+1)==mraw
for name,raw in [('manifest.json',mraw),('manifest.json.gz',compressed)]:guarded(stage/name).write_bytes(raw)
out=guarded(E/'native-primitive-pilot-001');out.mkdir(mode=0o700,exist_ok=False)
with archive.open('rb')as source,guarded(out/'inputs.tar.xz').open('xb')as target:
 for block in iter(lambda:source.read(65536),b''):target.write(block)
guarded(out/'manifest.json.gz').write_bytes(compressed);assert fingerprint(out/'inputs.tar.xz')[:2]==(size,h)
verify(R,E,quality['files_manifest'])
print(json.dumps({'files':len(entries),'unique_payloads':len(members),'archive_bytes':size,'archive_sha256':h,'manifest_gzip_bytes':len(compressed),'closed_precursors':len(closures),'proof_subjects':len(subjects),'whole_product_complete':False}))
