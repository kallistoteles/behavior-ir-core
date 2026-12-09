use behavior_core::invocation::RequestedInvocation;
use behavior_store::conformance::LEDGER_WIRE;
use behavior_store::documents::{EvidencePolicy, SeedEntity};
use behavior_store::journal::JournalBackend;
use behavior_store::recovery::{RecoveryBackend, RecoveryRecord};
use behavior_store::store::genesis_for;
use behavior_store::Store;
use serde_json::{Value,json};
use std::fs;
use std::os::unix::fs::PermissionsExt;
use std::path::Path;

const DEPTHS: &[usize]=&[0,62,64,70,118,120,121,122,123,124,125,126,127,128,129,130,140];

fn key(depth: usize) -> String {
    format!("diagnostic-depth-{depth}")
}

fn main() {
    let args:Vec<_>=std::env::args_os().skip(1).collect();
    assert_eq!(args.len(),2);
    let root=Path::new(&args[1]);
    if args[0]=="publish" {
        fs::create_dir(root).unwrap();
        fs::set_permissions(root,fs::Permissions::from_mode(0o700)).unwrap();
        let module=behavior_core::admit(LEDGER_WIRE).unwrap();
        let seed=["a1","a2"].into_iter().map(|id|SeedEntity{
            entity:"Account".into(),value:json!({"id":id,"active":true,"balance":"10.00"})
        }).collect();
        let store=Store::create(JournalBackend::open(root).unwrap(),&module,
                   genesis_for(&module,EvidencePolicy::none(),seed)).unwrap();
        let head=store.current_history().unwrap();
        let decoded=RequestedInvocation::decode(
            &json!({"format":"behavior.invocation.v1","capability":"unknown_action",
                    "bindings":{},"input":{},"context":{}}).to_string()
        ).unwrap().0.unwrap();
        let observation=store.invoke(&module,&decoded,"2026-10-18T00:00:00Z",None,None).unwrap();
        assert!(observation.bundle.is_none());
        let response=observation.record.to_json_string();
        let program=behavior_core::serialize::to_wire_json(&module);
        for &depth in DEPTHS {
            let id=key(depth);
            let nested=(0..depth).fold(json!(true),|value,_|Value::Array(vec![value]));
            let record:RecoveryRecord=serde_json::from_value(json!({
                "format":"behavior.operation_recovery.v3","operation_id":id,"parent":head,
                "observation":response,"context":null,"provenance":{
                    "program":program,"diagnostics":{"nested":nested}
                }
            })).unwrap();
            let result=store.backend().save_operation(&id,&record);
            let file=root.join(format!("operation-{id}.json"));
            println!("{}",json!({"depth":depth,"accepted":result.is_ok(),
                                 "error":result.err().map(|e|e.to_string()),"present":file.exists()}));
        }
    } else {
        assert_eq!(args[0],"reopen");
        let backend=JournalBackend::open(root).unwrap();
        for &depth in DEPTHS {
            let id=key(depth);
            let opened=backend.load_operation(&id);
            match opened {
                Ok(Some(record))=>{
                    let value=serde_json::to_value(record).unwrap();
                    let file=root.join(format!("operation-{id}.json"));
                    let data=fs::read(file).unwrap();
                    assert_eq!(behavior_core::canonical::to_canonical_string(&value).unwrap().as_bytes(),data);
                    println!("{}",json!({"depth":depth,"outcome":"exact"}));
                }
                Ok(None)=>println!("{}",json!({"depth":depth,"outcome":"absent"})),
                Err(error)=>println!("{}",json!({"depth":depth,"outcome":"error","message":error.to_string()})),
            }
        }
    }
}
