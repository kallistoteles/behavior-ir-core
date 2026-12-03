#![allow(dead_code)]
mod ld8;
mod capture;
mod observation;
use capture::Capture;
use behavior_engine::{invocation::RequestedInvocation, semantic::Module};
use behavior_engine::store::{Backend, InMemoryBackend, Store, journal::JournalBackend, session::{Establishment,Session,SessionStatus}};
use behavior_engine::store::documents::{CommitBundle, HistoryRef, SeedEntity};
use behavior_engine::store::store::genesis_v2_for;
use behavior_engine::verify::governance::EvidencePolicyV2;
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{collections::BTreeMap, fs::{self,File,OpenOptions}, io::{self,Write}, os::unix::fs::{OpenOptionsExt,PermissionsExt}, path::Path,time::Instant};
type BenchResult<T> = Result<T, Box<dyn std::error::Error>>;
fn library(e: impl std::fmt::Debug) -> Box<dyn std::error::Error> { format!("{e:?}").into() }
const NOW: &str = "2026-10-18T00:00:00Z";
fn ns(t:Instant)->u64 {u64::try_from(t.elapsed().as_nanos()).unwrap()}
fn digest(b:&[u8])->String {format!("{:x}",Sha256::digest(b))}
fn owned(p:&Path)->BenchResult<()> {
    if !p.is_absolute() || !p.starts_with("/var/tmp/behavior-ir-core036-v2/w039/tmp") || p.components().any(|c| matches!(c,std::path::Component::ParentDir) || matches!(c.as_os_str().to_str(),Some("parameters.bin"|"compression_prover_key.bin"))) {return Err("unowned benchmark path".into())} Ok(())
}
fn mkdir(p:&Path)->BenchResult<()> {owned(p)?;fs::create_dir(p)?;fs::set_permissions(p,fs::Permissions::from_mode(0o700))?;File::open(p)?.sync_all()?;File::open(p.parent().ok_or("parent")?)?.sync_all()?;Ok(())}
fn read(p:&Path)->BenchResult<Vec<u8>> {owned(p)?;if fs::metadata(p)?.len()>32*1024*1024{return Err("document bound".into())} Ok(fs::read(p)?)}
fn write_json(p:&Path,v:&Value)->BenchResult<()> {owned(p)?;let mut f=OpenOptions::new().write(true).create_new(true).mode(0o600).open(p)?;f.write_all(&serde_json::to_vec(v)?)?;f.sync_all()?;File::open(p.parent().ok_or("parent")?)?.sync_all()?;Ok(())}
fn write_gzip(p:&Path,bytes:&[u8])->BenchResult<()> {
    owned(p)?;if bytes.len()>32*1024*1024{return Err("observation byte bound".into())}
    let script="import gzip,os,pathlib,sys; p=pathlib.Path(sys.argv[1]); b=sys.stdin.buffer.read(32*1024*1024+1); assert len(b)<=32*1024*1024; z=gzip.compress(b,compresslevel=1,mtime=0); f=open(p,'xb'); f.write(z); f.flush(); os.fsync(f.fileno()); f.close(); d=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY); os.fsync(d); os.close(d)";
    let mut child=std::process::Command::new("/nix/store/15120b86w96z11g40jksih7vmr49pqzb-python3-3.13.15-env/bin/python3").args(["-B","-c",script]).arg(p).stdin(std::process::Stdio::piped()).spawn()?;
    child.stdin.take().ok_or("gzip stdin")?.write_all(bytes)?;
    if !child.wait()?.success(){return Err("gzip retention failed".into())}Ok(())
}
struct Sink {file:File,directory:File,syncs:u64}
impl Sink {fn open(path:&Path)->BenchResult<Self>{owned(path)?;Ok(Self{file:OpenOptions::new().write(true).create_new(true).mode(0o600).open(path)?,directory:File::open(path.parent().ok_or("parent")?)?,syncs:0})}}
impl Write for Sink {fn write(&mut self,b:&[u8])->io::Result<usize>{self.file.write(b)} fn flush(&mut self)->io::Result<()>{self.file.flush()?;self.file.sync_all()?;self.directory.sync_all()?;self.syncs+=1;Ok(())}}
fn request(action:&str)->String {
    let bindings=if action=="activate" {json!({"c":{"entity":"Child","id":"c0000"},"p":{"entity":"Parent","id":"p0000"}})} else {json!({"c":{"entity":"Child","id":"c0000"}})};
    json!({"format":"behavior.invocation.v1","capability":action,"bindings":bindings,"input":{},"context":{}}).to_string()
}
fn decode(text:&str)->BenchResult<RequestedInvocation> {let (r,e)=RequestedInvocation::decode(text)?;if !e.is_empty(){return Err(format!("request diagnostics: {e:?}").into())}r.ok_or_else(||"request missing".into())}
fn establish<'a>(origin:&'a HistoryRef,head:&'a HistoryRef,m:&'a Module,modules:&'a BTreeMap<String,Module>,migrations:&'a BTreeMap<String,(behavior_engine::migration::Migration,Module,Module)>)->Establishment<'a>{Establishment{expected_origin:origin,expected_head:head,origin_program:m,historical_modules:modules,migrations,legacy_migration_evidence:None}}
fn original<B:Backend>(s:&mut Store<B>,m:&Module,text:&str)->BenchResult<(String,CommitBundle,HistoryRef)> {
    let before=s.current_history()?;let r=decode(text)?;let inv=s.invoke(m,&r,NOW,None,Some(&before.state_ref()))?;
    let response=inv.record.to_json_string();let bundle=inv.bundle.ok_or("no original candidate")?;
    s.commit(m,&bundle.evaluated_state,&bundle)?;Ok((response,bundle,s.current_history()?))
}
fn run(root:&Path,n:usize,h:u64,warmup:usize,count:usize)->BenchResult<()> {
    owned(root)?;assert!([2,256].contains(&n));assert!([8,128].contains(&h));assert!([(0,2),(8,128)].contains(&(warmup,count)));
    mkdir(root)?;let journal=root.join("journal");let responses=root.join("responses");mkdir(&journal)?;mkdir(&responses)?;let observations=root.join("observations");mkdir(&observations)?;
    let t=Instant::now();let m=ld8::module(false,false)?;let program_ns=ns(t);let t=Instant::now();let analysis=observation::analysis(&m)?;let analysis_ns=ns(t);
    let mut seed=vec![];for i in 0..n/2 {let p=format!("p{i:04}");let c=format!("c{i:04}");seed.push(SeedEntity{entity:"Parent".into(),value:json!({"id":p,"phase":"Open"})});seed.push(SeedEntity{entity:"Child".into(),value:json!({"id":c,"owner":p,"phase":"Active"})});}
    let policy=EvidencePolicyV2::from_json(r#"{"execution_policies":[],"format":"behavior.evidence_policy.v2","require":"none","trusted_authorities":[]}"#)?;
    let g=genesis_v2_for(&m,policy,seed)?;
    let mut reference=Store::create(Capture::new(InMemoryBackend::new()),&m,g.clone())?;
    let t=Instant::now();let mut actual=Store::create(Capture::new(JournalBackend::open(&journal)?),&m,g)?;let creation_ns=ns(t);
    let origin=reference.history_at(0)?;assert_eq!(origin,actual.history_at(0)?);
    let finish=request("finish");let activate=request("activate");let t=Instant::now();
    for index in 0..h {let text=if index%2==0{&finish}else{&activate};let (expected,_,head)=original(&mut reference,&m,text)?;let (observed,_,actual_head)=original(&mut actual,&m,text)?;assert_eq!(expected,observed);assert_eq!(head,actual_head);}
    let history_acquisition_ns=ns(t);let head=reference.current_history()?;assert_eq!(head.position,h);
    let modules=BTreeMap::from([(m.behavior_version(),m.clone())]);let migrations=BTreeMap::new();
    let actual_capture=actual.backend().last.clone();let observer=Store::open(JournalBackend::open(&journal)?)?;let t=Instant::now();let mut session=Session::open(&mut actual,&m,establish(&origin,&head,&m,&modules,&migrations))?;let establishment_ns=ns(t);
    let mut all_samples=vec![];let mut measured=vec![];let mut all_times=vec![];let mut last_id=String::new();let mut last_sha=String::new();let mut last_head=head.clone();
    for index in 0..warmup+count {
        let text=if index%2==0{&finish}else{&activate};let action=if index%2==0{"finish"}else{"activate"};
        let id=format!("operation-{index:04}");let output=responses.join(format!("response-{index:04}.json"));
        let before=session.history().clone();let reference_before=reference.current_history()?;assert_eq!(before,reference_before);
        let audit=Instant::now();let (expected,bundle,expected_head)=original(&mut reference,&m,text)?;
        let reference_call=serde_json::to_value(reference.backend().last.borrow().as_ref().ok_or("missing reference call")?)?;
        let expected_complete=observation::complete(&reference,&m,&analysis,serde_json::from_str(&expected)?,serde_json::to_value(&bundle)?,reference_call,&reference_before,&expected_head)?;
        let expected_bytes=serde_json::to_vec(&expected_complete)?;write_gzip(&observations.join(format!("reference-{index:04}.json.gz")),&expected_bytes)?;let reference_ns=ns(audit);
        let started=Instant::now();let t=Instant::now();let req=decode(text)?;let decode_ns=ns(t);
        let t=Instant::now();session.prepare(&req,NOW,None)?;let prepare_ns=ns(t);
        let t=Instant::now();let confirmed=session.commit_with_recovery(&id)?;let commit_ns=ns(t);
        let t=Instant::now();let mut sink=Sink::open(&output)?;let delivered=session.deliver(&mut sink)?;assert_eq!(sink.syncs,1);drop(sink);let delivery_ns=ns(t);let complete_ns=ns(started);
        assert_eq!(session.status(),SessionStatus::Ready);assert_eq!(confirmed.history,expected_head);assert_eq!(delivered.history,expected_head);assert_ne!(last_head.state,expected_head.state);
        let audit=Instant::now();let bytes=read(&output)?;assert_eq!(bytes,expected.as_bytes());
        let persisted:Value=serde_json::from_slice(&read(&journal.join(format!("journal-{:020}.json",expected_head.position)))?)?;
        let expected_record=reference.backend().record(expected_head.position)?.ok_or("reference record missing")?;
        assert_eq!(persisted["record"],serde_json::to_value(&expected_record)?);assert_eq!(persisted["head"],serde_json::to_value(reference.backend().head()?.ok_or("reference head")?)?);
        assert_eq!(expected_record.new_versions.len(),1);let changed=&expected_record.new_versions[0];assert_eq!(changed.entity,"Child");assert_eq!(changed.id,"c0000");assert_eq!(changed.value["phase"],if action=="finish"{"Terminal"}else{"Active"});assert_eq!(changed.value["owner"],"p0000");assert!(expected_record.created.is_empty()&&expected_record.removed.is_empty());
        let support:Value=serde_json::from_slice(&read(&journal.join(format!("operation-{id}.json")))?)?;
        assert_eq!(support["bundle"],serde_json::to_value(&bundle)?);assert_eq!(support["observation"],expected);assert_eq!(support["parent"]["position"],expected_head.position-1);
        let actual_call=serde_json::to_value(actual_capture.borrow().as_ref().ok_or("missing actual call")?)?;
        let actual_complete=observation::complete(&observer,&m,&analysis,serde_json::from_slice(&bytes)?,support["bundle"].clone(),actual_call,&before,&expected_head)?;
        assert_eq!(actual_complete,expected_complete,"all eight original products");
        let actual_bytes=serde_json::to_vec(&actual_complete)?;assert_eq!(actual_bytes,expected_bytes);
        write_gzip(&observations.join(format!("actual-{index:04}.json.gz")),&actual_bytes)?;
        let response_sha=digest(&bytes);let audit_ns=ns(audit);
        assert!(decode_ns+prepare_ns+commit_ns+delivery_ns<=complete_ns);
        let row=json!({"index":index,"position":expected_head.position,"action":action,"complete_ns":complete_ns,"decode_ns":decode_ns,"prepare_ns":prepare_ns,"commit_with_recovery_ns":commit_ns,"delivery_ns":delivery_ns,"reference_ns":reference_ns,"audit_ns":audit_ns,"product_plus_audit_ns":complete_ns+audit_ns,"total_with_reference_ns":complete_ns+audit_ns+reference_ns,"all_eight_bytes":actual_bytes.len(),"all_eight_sha256":digest(&actual_bytes),"response_bytes":bytes.len(),"response_sha256":response_sha,"history":expected_head.as_json(),"exact_reply_history_record_support":true,"affected_entities":1,"file_syncs":1,"directory_syncs":1});
        all_times.push(complete_ns);all_samples.push(row.clone());if index>=warmup {measured.push(row);}
        last_id=id;last_sha=response_sha;last_head=expected_head;
    }
    drop(session);let t=Instant::now();let expected_state=reference.export_seed_at(&m,&last_head)?;let actual_state=actual.export_seed_at(&m,&last_head)?;assert_eq!(serde_json::to_value(&expected_state)?,serde_json::to_value(&actual_state)?);let final_audit_ns=ns(t);
    write_json(&root.join("restart-contract.json"),&json!({"origin":origin.as_json(),"head":last_head.as_json(),"operation_id":last_id,"response_sha256":last_sha,"behavior_version":m.behavior_version()}))?;
    let mut sorted:Vec<u64>=measured.iter().map(|r|r["complete_ns"].as_u64().unwrap()).collect();sorted.sort_unstable();let rank=|numerator:usize|sorted[(sorted.len()*numerator).div_ceil(100)-1];
    let amortization:Vec<Value>=[1usize,8,32,128].into_iter().filter(|k|*k<=all_times.len()).map(|k|json!({"operations":k,"establishment_plus_native_operations_ns":establishment_ns+all_times[..k].iter().sum::<u64>(),"including_audits_ns":establishment_ns+all_samples[..k].iter().map(|r|r["product_plus_audit_ns"].as_u64().unwrap()).sum::<u64>()})).collect();
    let result=json!({"format":"core038.complete-endpoint.v1","population":n,"initial_history":h,"warmup":warmup,"sample_count":count,"samples":measured,"all_samples":all_samples,"p50_ns":rank(50),"p95_ns":rank(95),"program_ns":program_ns,"analysis_ns":analysis_ns,"journal_creation_ns":creation_ns,"history_acquisition_ns":history_acquisition_ns,"establishment_ns":establishment_ns,"final_audit_ns":final_audit_ns,"amortization":amortization,"final_history":last_head.as_json(),"behavior_version":m.behavior_version(),"debug_assertions":cfg!(debug_assertions),"full_original_eight_observations":true,"whole_product_complete":false,"scope":"All eight complete originals compared against separate ordinary InMemory execution. Unchanged external Safety snapshot validation. Full argument capture copy is included in product time; complete materialization, independent Journal observer, gzip preservation and comparisons are charged in audit/reference times. This is diagnostic performance evidence, not static Safety certification or whole-product acceptance."});
    assert!(!cfg!(debug_assertions));write_json(&root.join("result.json"),&result)?;println!("{}",json!({"status":"completed","population":n,"history":h,"samples":count,"p50_ns":rank(50),"p95_ns":rank(95)}));Ok(())
}
fn restart(root:&Path)->BenchResult<()> {
    let started=Instant::now();owned(root)?;let c:Value=serde_json::from_slice(&read(&root.join("restart-contract.json"))?)?;
    let origin:HistoryRef=serde_json::from_value(c["origin"].clone())?;let head:HistoryRef=serde_json::from_value(c["head"].clone())?;
    let m=ld8::module(false,false)?;assert_eq!(m.behavior_version(),c["behavior_version"]);
    let mut store=Store::open(JournalBackend::open(&root.join("journal"))?)?;let modules=BTreeMap::from([(m.behavior_version(),m.clone())]);let migrations=BTreeMap::new();
    let mut session=Session::recover(&mut store,&m,establish(&origin,&head,&m,&modules,&migrations),c["operation_id"].as_str().ok_or("id")?)?;
    let output=root.join("responses/restarted.json");let mut sink=Sink::open(&output)?;session.deliver(&mut sink)?;assert_eq!(sink.syncs,1);drop(sink);drop(session);
    assert_eq!(store.current_history()?,head);assert!(store.backend().record(head.position+1)?.is_none());let bytes=read(&output)?;assert_eq!(digest(&bytes),c["response_sha256"]);
    let result=json!({"format":"core038.native-endpoint-restart.v1","native_ns":ns(started),"exact_original_response":true,"no_append":true,"history":head.as_json(),"response_sha256":digest(&bytes),"whole_product_complete":false});write_json(&root.join("restart-result.json"),&result)?;println!("{}",result);Ok(())
}
fn main(){let args:Vec<String>=std::env::args().collect();let result=match args.get(1).map(String::as_str){Some("run") if args.len()==7 =>run(Path::new(&args[2]),args[3].parse().unwrap(),args[4].parse().unwrap(),args[5].parse().unwrap(),args[6].parse().unwrap()),Some("restart")if args.len()==3=>restart(Path::new(&args[2])),_=>Err("endpoint usage".into())};if let Err(e)=result{eprintln!("ENDPOINT_FAILURE: {e}");std::process::exit(1)}}
