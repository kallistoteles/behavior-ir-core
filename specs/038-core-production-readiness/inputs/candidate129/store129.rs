use candidate_store::documents::CommitBundle as Changed;
use original_store::documents::CommitBundle as Original;
use serde_json::{Value, json};

macro_rules! projection {
    ($value:expr) => {{
        let value = $value;
        json!({"json":value.as_json(),"id":value.hash(),"kind":value.kind(),
               "content":value.content(),"subject":value.subject()})
    }}
}

macro_rules! observe {
    ($ty:ty, $text:expr) => {{
        <$ty>::from_json($text).and_then(|bundle| {
            let hash = bundle.hash()?;
            let candidate = bundle.governance_candidate()?;
            Ok(json!({"bundle":bundle,"bundle_hash":hash,"candidate":projection!(candidate)}))
        }).map_err(|error| (format!("{error:?}"), error.to_string()))
    }}
}

fn compare(value: &Value) -> bool {
    let text=value.to_string();
    let direct = observe!(Original, &text);
    let reuse = observe!(Changed, &text);
    assert_eq!(reuse, direct);
    direct.is_ok()
}

fn nested(depth: usize) -> Value {
    (0..depth).fold(json!(true), |v, _| Value::Array(vec![v]))
}

fn cases(original: &Value) -> (usize, usize) {
    assert!(compare(original));
    let mut variants=vec![original.clone(), json!(null), json!([]), json!("invalid")];
    for key in original.as_object().unwrap().keys() {
        let mut missing=original.clone();
        missing.as_object_mut().unwrap().remove(key);
        variants.push(missing);
        for value in [json!(false),json!(17),json!("invalid"),json!(null),json!([]),json!({})] {
            let mut mutated=original.clone();
            mutated[key]=value;
            variants.push(mutated);
        }
    }
    for depth in [0,63,64,65,123,124,125,126,127,128,140] {
        let mut altered=original.clone();
        altered["record"]["unknown"]=nested(depth);
        variants.push(altered);
    }
    let mut altered=original.clone();
    altered["record"]["unknown"]=json!([u64::MAX,i64::MIN,1.5]);
    variants.push(altered);
    let accepted=variants.iter().filter(|value| compare(value)).count();
    (variants.len(),accepted)
}

fn main() {
    let paths: Vec<_>=std::env::args_os().skip(1).collect();
    assert_eq!(paths.len(),2);
    let (mut total, mut accepted)=(0,0);
    for path in paths {
        let text=std::fs::read_to_string(path).unwrap();
        let value=behavior_core::canonical::decode_strict(&text).unwrap();
        let (cases,successes)=cases(&value["bundle"]);
        total+=cases;
        accepted+=successes;
    }
    println!("{}",json!({"rows":total,"accepted":accepted,"complete_normalized_outputs_equal":true}));
}
