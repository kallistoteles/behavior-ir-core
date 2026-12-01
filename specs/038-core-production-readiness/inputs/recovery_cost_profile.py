"""Isolated source-bound inclusive cost diagnosis; never a production latency result."""
import hashlib,json,os,sys
from pathlib import Path
sys.dont_write_bytecode=True
R=Path(__file__).absolute().parents[3];F=R/"specs/038-core-production-readiness";E=F/"evidence";P=Path("/var/tmp/behavior-ir-core036-v2/w039")
sys.path[:0]=[str(R/"experiments/kernel037"),str(F/"inputs")]
from runner import guarded,read
from endpoint_baseline import command,executable_digest,validate_result
from recovery_endpoint_compare import strict_closed
from endpoint_hash_compare import compare
S=P/"recovery-profile032"
def sha(b):return hashlib.sha256(b).hexdigest()
def put(p,b):
 p=guarded(p);p.parent.mkdir(mode=0o700,parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o600)
def json_put(p,v):put(p,(json.dumps(v,indent=2)+"\n").encode())
def insert_timer(root,rel,needle,label,start=0):
 p=guarded(root/rel);s=read(p).decode();at=s.index(needle,start);at=s.index('{',at)+1
 s=s[:at]+'\n        let _cost_timer = behavior_core::eval::work::timing::Timer::new("'+label+'");'+s[at:]
 if rel.startswith("crates/behavior-core/"):s=s.replace('behavior_core::eval::work::timing','crate::eval::work::timing')
 put(p,s.encode())
def verify_sources(subject):
 for folder,key in [("native-baseline","baseline_inputs"),("native-profiled","profiled_inputs")]:
  for row in subject[key]:
   b=read(S/folder/row['path'])
   if len(b)!=row['bytes'] or sha(b)!=row['sha256']:raise ValueError('ProfileSourceChanged:'+row['path'])
 for row in subject['project_inputs']:
  b=read(S/'project'/row['path'])
  if len(b)!=row['bytes'] or sha(b)!=row['sha256']:raise ValueError('ProfileProjectChanged')
def prepare():
 strict_closed('recovery-endpoint032-build001');strict_closed('recovery-endpoint032-cell-n256-h8');strict_closed('recovery-endpoint032-restart-n256-h8');strict_closed('recovery-endpoint032-compare002')
 guarded(S).mkdir(mode=0o700,exist_ok=False)
 after=json.loads(read(E/'recovery-endpoint032-build001-source-after.json'));manifest=read(E/after['manifest']['path'])
 if sha(manifest)!=after['manifest']['sha256']:raise ValueError('ProfileSourceManifestIdentity')
 rows=json.loads(manifest)
 for row in rows:
  rel=Path(row['path'])
  if rel.is_absolute() or '..' in rel.parts:raise ValueError('ProfileSourceEscape')
  b=read(R/rel)
  if len(b)!=row['bytes'] or sha(b)!=row['sha256']:raise ValueError('ProfileBaselineSourceChanged:'+str(rel))
  for folder in ['native-baseline','native-profiled']:put(S/folder/rel,b)
 root=S/'native-profiled'
 timing=r"""//! Diagnostic-only private clone: inclusive times overlap; no semantic authority.
use std::{cell::RefCell,collections::BTreeMap,time::Instant};
#[derive(Clone,Copy,Default,serde::Serialize)]
pub struct Total { pub calls:u64, pub elapsed_ns:u64 }
thread_local! { static TIMES:RefCell<BTreeMap<&'static str,Total>>=const{RefCell::new(BTreeMap::new())}; }
pub fn reset(){TIMES.with(|v|v.borrow_mut().clear());}
pub fn read()->BTreeMap<&'static str,Total>{TIMES.with(|v|v.borrow().clone())}
pub struct Timer { label:&'static str, start:Instant }
impl Timer { pub fn new(label:&'static str)->Self{Self{label,start:Instant::now()}} }
impl Drop for Timer { fn drop(&mut self){let elapsed=u64::try_from(self.start.elapsed().as_nanos()).unwrap_or(u64::MAX);TIMES.with(|v|{if let Ok(mut times)=v.try_borrow_mut(){let t=times.entry(self.label).or_default();t.calls=t.calls.saturating_add(1);t.elapsed_ns=t.elapsed_ns.saturating_add(elapsed);}});} }
"""
 put(root/'crates/behavior-core/src/eval/work/timing.rs',timing.encode())
 path=root/'crates/behavior-core/src/eval/work.rs';put(path,read(path)+b'\npub mod timing;\n')
 timers=[
 ('crates/behavior-core/src/canonical.rs','pub fn to_canonical_string(', 'core.canonical_string'),
 ('crates/behavior-core/src/canonical.rs','pub fn tagged_hash(', 'core.tagged_hash'),
 ('crates/behavior-core/src/record.rs','pub fn from_json(', 'core.record_parse'),
 ('crates/behavior-core/src/invocation.rs','pub fn from_replay_retained(', 'core.retained_invocation_replay'),
 ('crates/behavior-store/src/documents.rs','pub fn hash_of<', 'store.document_hash'),
 ('crates/behavior-store/src/documents.rs','pub fn governance_candidate(', 'store.governance_candidate'),
 ('crates/behavior-store/src/muhash.rs','pub fn state_id(', 'store.state_identity'),
 ('crates/behavior-store/src/store.rs','pub fn current_history(', 'store.current_history'),
 ('crates/behavior-store/src/store.rs','fn commit_impl(', 'store.commit'),
 ('crates/behavior-store/src/recovery.rs','fn capture_with(', 'store.response_capture'),
 ('crates/behavior-store/src/journal.rs','fn with_cache<', 'journal.with_cache'),
 ('crates/behavior-store/src/journal.rs','fn read_document<', 'journal.read_document'),
 ('crates/behavior-store/src/journal.rs','fn publish_document<', 'journal.publish_document'),
 ('crates/behavior-verify/src/hashing.rs','pub fn document_hash(', 'verify.document_hash')]
 for rel,needle,label in timers:insert_timer(root,rel,needle,label)
 rel='crates/behavior-store/src/documents.rs';text=read(root/rel).decode();insert_timer(root,rel,'pub fn hash(', 'store.transition_record_hash',text.index('impl TransitionRecord {'))
 path=root/rel;text=read(path).decode();old='        w.hash_document_json_bytes += v.to_string().len();';assert text.count(old)==1;put(path,text.replace(old,'        // Exclude the diagnostic byte counter encoding from timed diagnosis.').encode())
 project=guarded(S/'project');project.mkdir(mode=0o700)
 worker=read(F/'inputs/endpoint_main.rs').decode()
 old='let t=Instant::now();session.prepare(&req,NOW,None)?;let prepare_ns=ns(t);'
 new='behavior_core::eval::work::timing::reset();'+old+'let prepare_profile=behavior_core::eval::work::timing::read();'
 assert worker.count(old)==1;worker=worker.replace(old,new)
 old='let t=Instant::now();let confirmed=session.commit_with_recovery(&id)?;let commit_ns=ns(t);'
 new='behavior_core::eval::work::timing::reset();'+old+'let commit_profile=behavior_core::eval::work::timing::read();'
 assert worker.count(old)==1;worker=worker.replace(old,new)
 old='let t=Instant::now();let mut sink=Sink::open(&output)?;'
 assert worker.count(old)==1;worker=worker.replace(old,'behavior_core::eval::work::timing::reset();'+old)
 old='let delivery_ns=ns(t);let complete_ns=ns(started);'
 assert worker.count(old)==1;worker=worker.replace(old,'let delivery_ns=ns(t);let delivery_profile=behavior_core::eval::work::timing::read();let complete_ns=ns(started);')
 old='"affected_entities":1,"file_syncs":1,"directory_syncs":1'
 assert worker.count(old)==1;worker=worker.replace(old,old+',"diagnostic_inclusive_timings":{"prepare":prepare_profile,"commit":commit_profile,"delivery":delivery_profile}')
 put(project/'src/main.rs',worker.encode());put(project/'src/ld8.rs',read(F/'inputs/endpoint_ld8.rs'))
 manifest='[package]\nname="native-profile-diagnostic"\nversion="0.0.0"\nedition="2024"\n[workspace]\nresolver="3"\n[dependencies]\n'
 for name in ['behavior-engine','behavior-core','behavior-store']:
  manifest+=name+'={path='+json.dumps(str(root/'crates'/name))
  if name!='behavior-engine':manifest+=',features=["validation-work"]'
  manifest+='}\n'
 manifest+='serde_json="1"\nsha2="0.10"\n';put(project/'Cargo.toml',manifest.encode());put(project/'Cargo.lock',read(R/'Cargo.lock'))
 tools=json.loads(read(F/'inputs/tools.json'));command(project,'metadata',[tools['native']['cargo']['path'],'metadata','--manifest-path',str(project/'Cargo.toml'),'--offline','--format-version','1'],60)
 profiled=[];changes=[]
 paths=[row['path'] for row in rows]+['crates/behavior-core/src/eval/work/timing.rs']
 original={row['path']:row for row in rows}
 for rel in sorted(paths):
  b=read(root/rel);row={'path':rel,'bytes':len(b),'sha256':sha(b)};profiled.append(row)
  if original.get(rel)!=row:changes.append(rel)
 inputs=[]
 for rel in ['Cargo.toml','Cargo.lock','src/main.rs','src/ld8.rs']:
  b=read(project/rel);inputs.append({'path':rel,'bytes':len(b),'sha256':sha(b)})
 subject={'format':'core038.private-cost-profile-subject.v1','plan_sha256':sha(read(F/'inputs/recovery-cost-profile-plan001.json')),'controller_sha256':sha(read(Path(__file__))),'build_source_manifest':after['manifest'],'baseline_inputs':rows,'profiled_inputs':profiled,'changed_private_files':changes,'timers':timers,'project_inputs':inputs,'whole_product_complete':False}
 json_put(S/'subject.json',subject);put(S/'controller.py',read(Path(__file__)));put(S/'plan.json',read(F/'inputs/recovery-cost-profile-plan001.json'));verify_sources(subject)
 print(json.dumps({'mode':'prepare','baseline_files':len(rows),'profiled_files':len(profiled),'changed_files':changes,'whole_product_complete':False}))
def main():
 mode=sys.argv[1]
 if mode=='prepare':prepare();return
 subject=json.loads(read(S/'subject.json'));verify_sources(subject)
 if subject['controller_sha256']!=sha(read(Path(__file__))):raise ValueError('ProfileControllerChanged')
 tools=json.loads(read(F/'inputs/tools.json'));project=S/'project'
 if mode=='build':
  command(project,'build',[tools['native']['cargo']['path'],'build','--release','--offline','--locked','--manifest-path',str(project/'Cargo.toml'),'-vv'],1600)
  binary=guarded(project/'profile.exe');dig=executable_digest(P/'target/release/native-profile-diagnostic',binary);binary.chmod(0o700)
  json_put(project/'build-result.json',{'sha256':dig,'subject_sha256':sha(read(S/'subject.json'))})
 elif mode in ['baseline','profiled']:
  root=guarded(P/'tmp'/('recovery-profile032-'+mode))
  if mode=='baseline':
   binary=P/'endpoint-projects/endpoint032/endpoint.exe';build=json.loads(read(P/'endpoint-projects/endpoint032/build-result.json'));expected=build['binary_sha256']
  else:
   binary=project/'profile.exe';expected=json.loads(read(project/'build-result.json'))['sha256']
  if executable_digest(binary)!=expected:raise ValueError('ProfileBinaryChanged')
  command(project,mode,[str(binary),'run',str(root),'256','8','0','2'],1600)
  value=json.loads(read(root/'result.json'));validate_result(value,{'population':256,'history':8,'warmup':0,'samples':2})
  if mode=='profiled' and not all('diagnostic_inclusive_timings' in row for row in value['samples']):raise ValueError('ProfileTimingMissing')
 elif mode=='compare':
  for run in ['recovery-profile032-baseline','recovery-profile032-profiled']:strict_closed(run)
  rows=compare(P/'tmp/recovery-profile032-baseline',P/'tmp/recovery-profile032-profiled');json_put(S/'comparison.json',{'format':'core038.private-profile-comparison.v1','files':rows,'all_non_timing_products_identical':True,'scope':'Two source-bound diagnostic operations only. Inclusive nested times overlap; no product latency quantile or release acceptance.','whole_product_complete':False});print(json.dumps({'non_timing_files':len(rows),'all_identical':True}))
 else:raise ValueError('ProfileMode')
 verify_sources(subject);print(json.dumps({'mode':mode,'sources_unchanged':True,'whole_product_complete':False}))
if __name__=='__main__':main()
