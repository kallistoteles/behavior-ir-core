"""Apply timing-only insertions, or restore their exact published source frame."""
import hashlib,json,os,stat,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from source_manifest import verify
sha=lambda b:hashlib.sha256(b).hexdigest()
plan=json.loads(read(guarded(F/'inputs/phase-profile-001.json')))
quality=json.loads(read(guarded(F/plan['published_quality'])))
out=guarded(P/'phase-profile-source001')
def load(p):return json.loads(read(guarded(p)))
def closed(name,codes):
 r=load(E/name/'receipt.json');a=load(E/(name+'-source-after.json'))
 assert r['exit_code'] in codes and r['stop_reason'] is None and r['tree_empty'] and r['group_empty'] and not r['leftovers_killed'] and a['source_unchanged'],name
 return r,a
def replace_atomic(path,data,mode):
 path=guarded(path);temp=guarded(path.with_name(path.name+'.core038-profile-tmp'))
 with temp.open('xb') as stream:
  stream.write(data);stream.flush();os.fsync(stream.fileno())
 try:
  temp.chmod(mode);os.replace(temp,path)
 finally:
  if temp.exists():temp.unlink()
if sys.argv[1]=='apply':
 closed('allocation-phase20-green',{0});verify(R,E,quality['files_manifest'])
 git='/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git'
 assert subprocess.check_output([git,'rev-parse','HEAD'],cwd=R).decode().strip()==plan['native_parent']
 originals={};values={};patches=[]
 def value(path):
  if path not in values:originals[path]=read(guarded(R/path));values[path]=originals[path]
  return values[path]
 def change(path,before,after):
  before=before.encode();after=after.encode();raw=value(path);assert raw.count(before)==1,(path,before)
  values[path]=raw.replace(before,after,1);patches.append({'path':path,'before':before.decode(),'after':after.decode()})
 def entry(path,marker,statement):
  raw=value(path);marker=marker.encode();assert raw.count(marker)==1,(path,marker)
  start=raw.index(marker);end=raw.index(b'{\n',start)+2;header=raw[start:end].decode()
  change(path,header,header+statement+'\n')
 core='crates/behavior-core/src/'
 store='crates/behavior-store/src/'
 entry(core+'canonical.rs','pub fn to_canonical_string(', '    let _core038_span = core038_span("canonical_encode", "");')
 entry(core+'canonical.rs','pub fn canonical<T:', '    let _core038_span = core038_span("canonical_from_struct", "");')
 entry(core+'canonical.rs','pub fn tagged_hash(', '    let _core038_span = core038_span("tagged_hash", tag);')
 entry(core+'serialize.rs','pub fn to_wire_json(', '    let _core038_span = crate::canonical::core038_span("wire_encode", "");')
 entry(core+'invocation.rs','    pub fn to_json_string(', '        let _core038_span = crate::canonical::core038_span("invocation_encode", "");')
 for name,stage in [('prepare','prepare'),('commit_with_recovery','commit'),('deliver<W: Write>','delivery')]:
  entry(store+'store/session.rs','    pub fn '+name+'(', '        let _core038_context = behavior_core::canonical::core038_context("'+stage+'");')
 entry(store+'recovery.rs','    fn capture_with(', '        let _core038_span = behavior_core::canonical::core038_span("recovery_capture", "");')
 entry(store+'store.rs','    fn capture_invocation_provenance(', '        let _core038_span = behavior_core::canonical::core038_span("capture_invocation_provenance", "");')
 entry(store+'store.rs','    fn commit_impl(', '        let _core038_span = behavior_core::canonical::core038_span("store_commit", "");')
 entry(store+'journal.rs','    fn publish_document<T:', '        let _core038_span = behavior_core::canonical::core038_span("journal_publish", "");')
 before='    let v = serde_json::to_value(doc).map_err(|e| StoreError::BundleInvalid(e.to_string()))?;'
 change(store+'documents.rs',before,'    let core038_started = std::time::Instant::now();\n'+before+'\n    behavior_core::canonical::core038_trace_record("document_to_value", tag, core038_started.elapsed().as_nanos());')
 before='        let value = serde_json::to_value(entry).map_err(error)?;'
 change(store+'journal.rs',before,'        let core038_started = std::time::Instant::now();\n'+before+'\n        behavior_core::canonical::core038_trace_record("journal_to_value", "", core038_started.elapsed().as_nanos());')
 suffix=b'\n'+read(guarded(F/'inputs/phase_profile_probe.rs'));values[core+'canonical.rs']+=suffix
 inverted=dict(values);assert inverted[core+'canonical.rs'].endswith(suffix);inverted[core+'canonical.rs']=inverted[core+'canonical.rs'][:-len(suffix)]
 for p in reversed(patches):
  before=p['before'].encode();after=p['after'].encode();assert inverted[p['path']].count(after)==1
  inverted[p['path']]=inverted[p['path']].replace(after,before,1)
 assert inverted==originals
 out.mkdir(mode=0o700,exist_ok=False);guarded(out/'before').mkdir(mode=0o700);guarded(out/'after').mkdir(mode=0o700)
 rows=[]
 for path in sorted(values):
  p=guarded(R/path);s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==os.getuid()
  name=Path(path).name;assert not guarded(out/'before'/name).exists()
  guarded(out/'before'/name).write_bytes(originals[path]);guarded(out/'after'/name).write_bytes(values[path])
  rows.append({'path':path,'mode':stat.S_IMODE(s.st_mode),'before':{'snapshot':'before/'+name,'bytes':len(originals[path]),'sha256':sha(originals[path])},'after':{'snapshot':'after/'+name,'bytes':len(values[path]),'sha256':sha(values[path])}})
 manifest={'format':'core038.phase-profile-source-variant.v1','files':rows,'patches':patches,'whole_file_inverse_frame_checked':True,'published_source_manifest':quality['files_manifest'],'plan_sha256':sha(read(guarded(F/'inputs/phase-profile-001.json'))),'probe_sha256':sha(suffix[1:]),'controller_sha256':sha(read(guarded(Path(__file__)))),'scope':'Temporary timing-only native variant; never product source. All exact old/new payloads retained before mutation.','whole_product_complete':False}
 guarded(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 for row in rows:
  p=guarded(R/row['path']);assert sha(read(p))==row['before']['sha256']
  replace_atomic(p,values[row['path']],row['mode'])
  assert sha(read(p))==row['after']['sha256']
 p=guarded(E/'phase-profile-source-001.json');assert not p.exists();p.write_text(json.dumps(manifest,indent=2)+'\n')
 print(json.dumps({'instrumented_files':len(rows),'inverse_frame_checked':True,'published_source_requires_restore':True}))
elif sys.argv[1]=='restore':
 name=sys.argv[2];assert name.startswith('phase-profile-') and name.replace('-','').isalnum()
 r,a=closed(name,{0,101,1});subject=load(E/(name+'-subject.json'));actual=verify(R,E,subject['files_manifest']);manifest=load(out/'manifest.json')
 original=load(E/quality['files_manifest']['path']);changes={v['path']:v for v in manifest['files']}
 expected=[{'path':v['path'],'bytes':changes[v['path']]['after']['bytes'],'sha256':changes[v['path']]['after']['sha256']} if v['path'] in changes else v for v in original]
 assert actual==expected and a['manifest']=={k:v for k,v in subject['files_manifest'].items() if k!='root_id'}
 for row in manifest['files']:
  p=guarded(R/row['path']);assert sha(read(p))==row['after']['sha256'] and stat.S_IMODE(p.stat().st_mode)==row['mode']
  before=read(guarded(out/row['before']['snapshot']));assert len(before)==row['before']['bytes'] and sha(before)==row['before']['sha256']
 for row in manifest['files']:
  replace_atomic(guarded(R/row['path']),read(guarded(out/row['before']['snapshot'])),row['mode'])
 verify(R,E,quality['files_manifest'])
 result={'format':'core038.phase-profile-source-restoration.v1','after_run':name,'build_exit_code':r['exit_code'],'published_source_manifest':quality['files_manifest'],'instrumented_source_manifest':subject['files_manifest'],'all_native_inputs_match_published':True,'restored_files':manifest['files'],'controller_sha256':sha(read(guarded(Path(__file__)))),'whole_product_complete':False}
 p=guarded(E/'phase-profile-source-restored-001.json');assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({'restored_files':len(manifest['files']),'all_native_inputs_match_published':True}))
else:raise ValueError('PhaseProfileSourceMode')
