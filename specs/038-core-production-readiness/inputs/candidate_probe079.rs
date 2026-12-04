//! Diagnostic public-API probe. It creates no authority or committed event.
use behavior_verify::governance::trusted::GovernanceCandidate;
use serde_json::{Value, json};
use std::io::{Read, Write};

fn hash(value: &Value) -> String {
    behavior_verify::hashing::document_hash("behavior.candidate_transition.v2", value).unwrap()
}
fn claim(content: Value) -> Value {
    json!({"format":"behavior.governance_candidate.v2","transition_hash":hash(&content),"content":content})
}
fn action() -> Value {
    let module=behavior_core::admit(include_str!("/data/repos/behavior-ir-core-033/tests/fixtures/verify/purchase_fixed.json")).unwrap();
    let mut request:Value=serde_json::from_str(include_str!("/data/repos/behavior-ir-core-033/tests/fixtures/governance/approve_request.json")).unwrap();
    request["facts"]=json!({"universe":[{"entity":"Employee","members":[]},{"entity":"Project","members":[request["state"]["project"].clone()]},{"entity":"Purchase","members":[request["state"]["purchase"].clone()]}]});
    let record=behavior_core::evaluate(&module,&request.to_string()).as_json().clone();assert_eq!(record["result"],"ALLOW");
    let h=format!("sha256:{}","ab".repeat(32));
    claim(json!({"kind":"action","store":h,"evaluated_history":{"format":"behavior.history_ref.v1","store":h,"state":h,"position":0,"record":h},"behavior_version":module.behavior_version(),"record":record,"entity_declarations":{},"read_set":[],"read_facts":{},"write_set":[],"write_lifecycle":[]}))
}
fn migration() -> Value {
    let h=format!("sha256:{}","ab".repeat(32));
    claim(json!({"kind":"migration","store":h,"evaluated_history":{"format":"behavior.history_ref.v1","store":h,"state":h,"position":0,"record":h},"entity_declarations":{},"read_set":[],"read_facts":{},"write_set":[],"write_lifecycle":[],"migration_hash":h,"source_behavior":h,"target_behavior":h,"source_schema":h,"target_schema":h,"requirements":[],"transformation":{"migration_hash":h,"entities":[],"report":{"migration":h,"types":{},"retired":[]}},"validations":{"source_validated":true,"target_validated":true}}))
}
fn outcome(value: Value) -> Value {
    match GovernanceCandidate::from_value(value) {
        Ok(v)=>json!({"ok":v.as_json(),"hash":v.hash(),"kind":v.kind(),"content":v.content(),"subject":v.subject()}),
        Err(e)=>json!({"error":{"code":e.code,"message":e.message}}),
    }
}
fn corpus() {
    let mut cases=Vec::new();
    for (label,good) in [("action",action()),("migration",migration())] {
        assert!(GovernanceCandidate::from_value(good.clone()).is_ok());
        cases.push((format!("{label}-object"),good.clone()));
        cases.push((format!("{label}-sequence"),json!([good["format"],good["transition_hash"],good["content"]])));
        for (i,value) in [json!([good["format"]]),json!([good["format"],good["transition_hash"]]),json!([good["format"],good["transition_hash"],good["content"],null]),json!([good["format"],null,good["content"]]),json!(["bad",null,good["content"]]),json!(["bad",good["transition_hash"],null])].into_iter().enumerate(){cases.push((format!("{label}-sequence-boundary-{i}"),value));}
        for key in ["a_unknown","z_unknown"] {
            for field in ["format","transition_hash","content"] {
                let mut bad=good.clone();bad[key]=json!(false);bad.as_object_mut().unwrap().remove(field);cases.push((format!("{label}-unknown-{key}-missing-{field}"),bad));
                let mut bad=good.clone();bad[key]=json!(false);bad[field]=json!(1);cases.push((format!("{label}-unknown-{key}-type-{field}"),bad));
            }
        }
        let mut bad=good.clone();bad["format"]=json!("bad");bad["transition_hash"]=json!(false);bad["content"]=json!(null);cases.push((format!("{label}-multiple-defects"),bad));

        for field in ["format","transition_hash","content"] {
            let mut bad=good.clone();bad.as_object_mut().unwrap().remove(field);cases.push((format!("{label}-missing-{field}"),bad));
            for (i,value) in [json!(null),json!(false),json!(1),json!([]),json!({}),json!("bad")].into_iter().enumerate() {
                let mut bad=good.clone();bad[field]=value;cases.push((format!("{label}-{field}-{i}"),bad));
            }
        }
        for field in ["kind","store","read_set","read_facts","write_set","write_lifecycle","entity_declarations"] {
            let mut bad=good.clone();bad["content"][field]=json!(null);cases.push((format!("{label}-bad-{field}"),bad));
        }
        for key in ["a_unknown","z_unknown"] {let mut bad=good.clone();bad[key]=json!([1,2]);cases.push((format!("{label}-{key}"),bad));}
        for depth in [0,31,63,64,65,125,126,127,128,140] {
            let mut nested=json!(0);for _ in 0..depth {nested=json!([nested]);}
            let mut bad=good.clone();bad["content"]["extra"]=nested;cases.push((format!("{label}-deep-{depth}"),bad));
        }
    }
    for (i,value) in [json!(null),json!(false),json!(1),json!("bad"),json!([]),json!([1]),json!([1,2]),json!([1,2,3]),json!([1,2,3,4])].into_iter().enumerate() {cases.push((format!("root-{i}"),value));}
    for (name,input) in cases {let result=outcome(input.clone());println!("{}",json!({"case":name,"input":input,"result":result}));}
}
fn bounded() {
    let pid=std::process::id();assert_ne!(pid,2217256);
    let status=std::fs::read_to_string("/proc/self/status").unwrap();
    let base=status.lines().find(|line|line.starts_with("VmSize:")).unwrap().split_whitespace().nth(1).unwrap().parse::<u64>().unwrap()*1024;
    const CELLS:usize=1_000_000;let payload=CELLS*std::mem::size_of::<Value>();
    println!("{}",json!({"pid":pid,"base_bytes":base,"payload_bytes":payload}));std::io::stdout().flush().unwrap();
    let mut go=[0];std::io::stdin().read_exact(&mut go).unwrap();assert_eq!(go,[1]);
    let mut content=serde_json::Map::new();content.insert("kind".into(),json!("action"));content.insert("unknown".into(),Value::Array(vec![Value::Null;CELLS]));
    let mut outer=serde_json::Map::new();outer.insert("format".into(),json!("behavior.governance_candidate.v2"));outer.insert("transition_hash".into(),json!("not-yet-checked"));outer.insert("content".into(),Value::Object(content));
    let error=GovernanceCandidate::from_value(Value::Object(outer)).unwrap_err();
    assert_eq!(error.code,"INVALID_CANDIDATE");assert_eq!(error.message,"missing or unknown candidate content field");println!("{}",json!({"error":{"code":error.code,"message":error.message}}));
}
fn main(){match std::env::args().nth(1).as_deref(){Some("corpus")=>corpus(),Some("bounded")=>bounded(),_=>panic!("mode")}}
