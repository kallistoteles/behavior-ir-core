use behavior_verify::governance::trusted::GovernanceCandidate;
use serde_json::{json, Value as Json};
#[cfg(probe157)]
use std::sync::Arc;

#[cfg(probe157)]
#[derive(Clone)]
struct InvocationRecord {
    json: Json,
    record_id: String,
    diagnostics: Json,
    evaluated_text: Option<Arc<String>>,
}
#[cfg(probe157)]
impl InvocationRecord {
    fn as_json(&self) -> &Json { &self.json }
}
#[cfg(probe157)]
mod canonical {
    pub use behavior_core::canonical::same_json_order;
}
#[cfg(probe157)]
include!("expanded_reuse.rs");

#[cfg(probe157)]
fn check_exact_reuse(path: &str) {
    use behavior_core::canonical;
    let bytes=std::fs::read_to_string(path).unwrap();
    let original=canonical::decode_strict(&bytes).unwrap();
    let canonical_inner_id=canonical::tagged_hash("behavior.transition.v1",&original["outcome"]["record"]).unwrap();
    assert_eq!(original["outcome"]["record_id"],canonical_inner_id);
    let mut template=original.clone();
    template.as_object_mut().unwrap().remove("record_id");
    assert_eq!(original["record_id"],format!("invocation:{}",canonical::tagged_hash("behavior.invocation_record.v1",&template).unwrap()));
    template["outcome"]["record_id"]=Json::Null;
    let retained=InvocationRecord {
        record_id:original["record_id"].as_str().unwrap().into(),json:original.clone(),
        evaluated_text:Some(Arc::new(bytes)),diagnostics:Json::Null
    };
    let hit=reuse_evaluated_identities(&mut template.clone(),&retained).unwrap();
    assert_eq!(hit.json,original);
    assert_eq!(hit.record_id,retained.record_id);
    assert!(Arc::ptr_eq(hit.evaluated_text.as_ref().unwrap(),retained.evaluated_text.as_ref().unwrap()));
    assert_eq!(hit.diagnostics,Json::Null);
    let mut wrong_data=template.clone();
    wrong_data["data_version"]=json!("different-data-version");
    assert!(reuse_evaluated_identities(&mut wrong_data,&retained).is_none());
    assert!(wrong_data.get("record_id").is_none());
    let mut wrong_result=template.clone();
    wrong_result["outcome"]["record"]["result"]=json!("DENY");
    assert!(reuse_evaluated_identities(&mut wrong_result,&retained).is_none());
    let mut wrong_order=template.clone();
    wrong_order["outcome"]["record"]["trace"].as_array_mut().unwrap().reverse();
    assert!(reuse_evaluated_identities(&mut wrong_order,&retained).is_none());
    let mut unbranded=template.clone();
    let released=InvocationRecord { evaluated_text:None, ..retained };
    assert!(reuse_evaluated_identities(&mut unbranded,&released).is_none());
    assert_eq!(unbranded,template);
    eprintln!("retained body matched expected ids; four negative controls selected fallback");
}

fn main() {
    let args:Vec<_>=std::env::args().collect();
    let raw:Json=serde_json::from_slice(&std::fs::read(&args[1]).unwrap()).unwrap();
    let b=&raw["record"]["bundle"];
    let mut content=json!({"kind":"action","store":b["store"],"evaluated_history":b["evaluated_history"],
        "behavior_version":b["behavior_version"],"record":b["record"],"entity_declarations":b["entity_declarations"],
        "read_set":b["read_set"],"read_facts":b["read_facts"],"write_set":b["write_set"],"write_lifecycle":b["write_lifecycle"]});
    if content["read_facts"].is_null() { content["read_facts"]=json!({}); }
    if b.get("write_lifecycle").is_none() { content["write_lifecycle"]=json!([]); }
    let valid=GovernanceCandidate::from_transition_content(&content).unwrap();
    assert_eq!(valid.hash(),b["transition_hash"].as_str().unwrap());

    let mut cases=Vec::new();
    for field in content.as_object().unwrap().keys() {
        let mut missing=content.clone();missing.as_object_mut().unwrap().remove(field);
        cases.push(missing);
        let mut null=content.clone();null[field]=Json::Null;
        cases.push(null);
        let mut float=content.clone();float[field]=json!(1.25);
        cases.push(float);
    }
    for depth in [0,32,63,64,65,112,130] {
        let mut nested=json!(0);
        for _ in 0..depth { nested=json!([nested]); }
        let mut altered=content.clone();
        altered["unexpected"]=nested;
        cases.push(altered);
    }
    let related:Vec<_>=cases.iter().map(|value|match GovernanceCandidate::from_transition_content(value) {
        Ok(candidate)=>json!({"success":candidate.as_json()}),
        Err(error)=>json!({"error":error.to_string()})
    }).collect();
    #[cfg(probe157)]
    check_exact_reuse(&args[2]);
    println!("{}",json!({"valid":valid.as_json(),"variants":related}));
}
