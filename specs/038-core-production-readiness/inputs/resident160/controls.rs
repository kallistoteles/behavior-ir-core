use behavior_core::DecisionRecord;
use behavior_verify::governance::trusted::GovernanceCandidate;
use serde_json::{Value as Json, json};
#[cfg(budget_fast)]
use std::io::Write;

const MAX_ENCODED_BYTES: usize = 1024 * 1024;
#[cfg(budget_fast)]
include!("extracted_budget.rs");

fn nested(depth: usize) -> Json {
    let mut value = Json::Null;
    for _ in 0..depth {
        value = Json::Array(vec![value]);
    }
    value
}

fn record_result(record: &Json) -> Json {
    let owned = DecisionRecord::from_value(record.clone()).map(|_| ());
    #[cfg(budget_fast)]
    assert_eq!(owned, DecisionRecord::validate_value(record));
    match owned {
        Ok(()) => json!({"valid":true}),
        Err(error) => json!({"error":error.to_string()}),
    }
}

fn candidate_result(content: &Json) -> Json {
    match GovernanceCandidate::from_owned_transition_content(content.clone()) {
        Ok((candidate, original)) => {
            let original_json = original.as_ref().unwrap_or_else(|| candidate.content());
            assert_eq!(original_json.to_string(), content.to_string());
            let encoded = serde_json::to_string(candidate.as_json_ref()).unwrap();
            let exact = serde_json::to_string(original_json).unwrap().len() + encoded.len();
            #[cfg(budget_fast)]
            {
                if original.is_none() {
                    assert_eq!(candidate.memo_encoded_len(), Some(exact));
                } else {
                    assert_eq!(candidate.memo_encoded_len(), None);
                }
                assert_eq!(eligible(original.as_ref(), &candidate), exact <= MAX_ENCODED_BYTES);
            }
            json!({
                "hash":candidate.hash(),"memo_charge":exact,"eligible":exact <= MAX_ENCODED_BYTES,
                "rendered_sha256":behavior_core::canonical::tagged_hash("fixture.full.claim", candidate.as_json_ref()).unwrap()
            })
        }
        Err(error) => json!({"error":error.to_string()}),
    }
}

fn main() {
    let path = std::env::args().nth(1).unwrap();
    let raw: Json = serde_json::from_slice(&std::fs::read(path).unwrap()).unwrap();
    let b = &raw["record"]["bundle"];
    let mut content = json!({
        "kind":"action","store":b["store"],"evaluated_history":b["evaluated_history"],
        "behavior_version":b["behavior_version"],"record":b["record"],"entity_declarations":b["entity_declarations"],
        "read_set":b["read_set"],"read_facts":b["read_facts"],"write_set":b["write_set"],"write_lifecycle":b["write_lifecycle"]
    });
    if content["read_facts"].is_null() {
        content["read_facts"] = json!({});
    }
    if b.get("write_lifecycle").is_none() {
        content["write_lifecycle"] = json!([]);
    }
    let exact = candidate_result(&content);
    assert_eq!(exact["hash"], b["transition_hash"]);
    assert_eq!(record_result(&content["record"])["valid"], true);

    let record07 = json!({
        "record_version":"0.7","semantic_profile":"0.8","behavior_version":content["behavior_version"],
        "data_version":content["record"]["data_version"],"action":content["record"]["action"],
        "state":{},"input":{},"context":{},"result":"ALLOW","reasons":[],"trace":[],"derived":[],"changes":[],
        "commands":{"declarations":[],"types":[],"intents":[]}
    });
    assert_eq!(record_result(&record07)["valid"], true);
    let mut legacy = content.clone();
    legacy["record"] = json!({
        "record_version":"0.6","behavior_version":content["behavior_version"],"result":"ALLOW","input":""
    });
    let base_charge = candidate_result(&legacy)["memo_charge"].as_u64().unwrap() as usize;
    let threshold = (MAX_ENCODED_BYTES - base_charge) / 2;
    let mut candidates = vec![exact];
    for count in [threshold - 1, threshold, threshold + 1] {
        legacy["record"]["input"] = json!("x".repeat(count));
        let outcome = candidate_result(&legacy);
        assert_eq!(outcome["memo_charge"], base_charge + 2 * count);
        assert_eq!(outcome["eligible"], count <= threshold);
        candidates.push(outcome);
    }
    legacy["record"]["input"] = json!(["ñ٭🌎", "\u{0}\n\"\\/"]);
    candidates.push(candidate_result(&legacy));

    for depth in [0, 60, 63, 64, 65, 110, 130] {
        legacy["record"]["input"] = nested(depth);
        let entry = candidate_result(&legacy);
        assert_eq!(entry.get("hash").is_some(), depth < 125);
        candidates.push(entry);
    }
    for key in content.as_object().unwrap().keys() {
        let mut missing = content.clone();
        missing.as_object_mut().unwrap().remove(key);
        let result = candidate_result(&missing);
        assert!(result.get("error").is_some());
        candidates.push(result);
    }
    for hash in [json!("unused"), json!(1.25), json!({"nested":1.25})] {
        let mut excluded = content.clone();
        excluded["hash"] = hash;
        let result = candidate_result(&excluded);
        assert!(result.get("error").is_some());
        candidates.push(result);
    }

    let mut decision_cases = Vec::new();
    for record in [&content["record"], &record07] {
        decision_cases.push(record_result(record));
        for key in record.as_object().unwrap().keys() {
            let mut missing = record.clone();
            missing.as_object_mut().unwrap().remove(key);
            decision_cases.push(record_result(&missing));
            let mut null = record.clone();
            null[key] = Json::Null;
            decision_cases.push(record_result(&null));
        }
        for depth in [60, 64, 65, 110, 130] {
            let mut deep = record.clone();
            deep["input"]["deep"] = nested(depth);
            decision_cases.push(record_result(&deep));
        }
        for value in [json!(-0.0), json!(1.25), json!(u64::MAX)] {
            let mut numeric = record.clone();
            numeric["input"]["numeric"] = value;
            decision_cases.push(record_result(&numeric));
        }
    }
    println!("{}", json!({"governance":candidates,"decisions":decision_cases}));
}
