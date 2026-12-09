use behavior_verify::governance::trusted::GovernanceCandidate;
use behavior_verify::hashing::{TAG_CANDIDATE_TRANSITION_V2, document_hash};
use serde_json::{Value, json};
use std::hint::black_box;
use std::path::Path;
use std::time::Instant;

fn previous(content: &Value) -> Result<GovernanceCandidate, String> {
    let owned = serde_json::to_value(content).map_err(|error| error.to_string())?;
    let transition =
        document_hash(TAG_CANDIDATE_TRANSITION_V2, &owned).map_err(|error| error.to_string())?;
    GovernanceCandidate::from_value(json!({
        "format": "behavior.governance_candidate.v2",
        "content": content,
        "transition_hash": transition,
    }))
    .map_err(|error| error.to_string())
}

fn current(content: &Value) -> Result<GovernanceCandidate, String> {
    GovernanceCandidate::from_content(content).map_err(|error| error.to_string())
}

fn complete(
    outcome: Result<GovernanceCandidate, String>,
) -> Result<(Value, String, String, Value), String> {
    outcome.map(|candidate| {
        (
            candidate.as_json(),
            candidate.hash().to_owned(),
            candidate.kind().to_owned(),
            candidate.subject(),
        )
    })
}

fn check(name: &str, content: &Value, succeeds: bool) -> Value {
    let old = complete(previous(content));
    let new = complete(current(content));
    assert_eq!(new, old, "{name}");
    assert_eq!(old.is_ok(), succeeds, "{name}");
    match old {
        Ok((_, identity, _, _)) => json!({"case":name,"identity":identity}),
        Err(error) => json!({"case":name,"error":error}),
    }
}

fn action(support: &Value) -> Value {
    let bundle = &support["bundle"];
    let mut content = serde_json::Map::new();
    content.insert("kind".into(), json!("action"));
    for key in [
        "store",
        "evaluated_history",
        "behavior_version",
        "record",
        "entity_declarations",
        "read_set",
        "read_facts",
        "write_set",
        "write_lifecycle",
    ] {
        let value = match bundle.get(key) {
            None if key == "write_lifecycle" => json!([]),
            Some(value) => value.clone(),
            None => Value::Null,
        };
        content.insert(key.into(), value);
    }
    if content["read_facts"].is_null() {
        content.insert("read_facts".into(), json!({}));
    }
    Value::Object(content)
}

fn tampered_claim(content: &Value) -> Value {
    let candidate = current(content).unwrap();
    let mut claim = candidate.as_json();
    claim["transition_hash"] = Value::String(format!("sha256:{}", "0".repeat(64)));
    assert_ne!(claim["transition_hash"], candidate.hash());
    let by_value = GovernanceCandidate::from_value(claim.clone()).unwrap_err();
    let by_text = GovernanceCandidate::from_json(&claim.to_string()).unwrap_err();
    assert_eq!(by_text, by_value);
    assert_eq!(by_value.code, "HASH_MISMATCH");
    json!({"case":"tampered caller digest","error":by_value.to_string()})
}

fn measure(
    run: fn(&Value) -> Result<GovernanceCandidate, String>,
    content: &Value,
    identity: &str,
) -> u128 {
    let start = Instant::now();
    for _ in 0..8 {
        let candidate = black_box(run(black_box(content)).unwrap());
        assert_eq!(candidate.hash(), identity);
    }
    start.elapsed().as_nanos() / 8
}

fn measure_paired(content: &Value) -> Value {
    let expected = previous(content).unwrap();
    for _ in 0..4 {
        assert_eq!(current(content).unwrap().hash(), expected.hash());
        assert_eq!(previous(content).unwrap().hash(), expected.hash());
    }
    let mut rows = Vec::new();
    for i in 0..7 {
        let (old, new) = if i % 2 == 0 {
            (
                measure(previous, content, expected.hash()),
                measure(current, content, expected.hash()),
            )
        } else {
            let new = measure(current, content, expected.hash());
            (measure(previous, content, expected.hash()), new)
        };
        rows.push(json!({"round":i,"old_ns":old,"new_ns":new}));
    }
    json!(rows)
}

fn ordered_nested(depth: usize) -> Value {
    (0..depth).fold(json!([i64::MIN, u64::MAX, "å\n語"]), |inner, _| {
        Value::Array(vec![inner])
    })
}

fn load(path: &Path) -> Value {
    serde_json::from_slice(&std::fs::read(path).unwrap()).unwrap()
}

fn main() {
    let directory = std::env::args_os().nth(1).unwrap();
    let directory = Path::new(&directory);
    let finish = action(&load(&directory.join("finish-support.json")));
    let activate = action(&load(&directory.join("activate-support.json")));
    let migration = load(&directory.join("migration-candidate.json"));
    let mut controls = Vec::new();
    for (name, value) in [
        ("Finish", &finish),
        ("Activate", &activate),
        ("Migration", &migration["content"]),
    ] {
        controls.push(check(name, value, true));
    }
    for (name, key, replacement) in [
        ("wrong kind", "kind", json!("other")),
        ("wrong history", "evaluated_history", json!({})),
        ("bad record", "record", json!({"record_version":"0.8"})),
        ("bad facts", "read_facts", json!({"unknown":[] })),
        ("float before envelope validation", "unknown", json!(1.25)),
        ("stray top-level hash", "hash", json!("extra")),
    ] {
        let mut changed = finish.clone();
        changed[key] = replacement;
        controls.push(check(name, &changed, false));
    }
    controls.push(check("scalar", &json!(17), false));
    controls.push(check("array", &json!([{}, 1]), false));

    let mut legacy = finish.clone();
    let record = legacy["record"].as_object_mut().unwrap();
    record.insert("record_version".into(), json!("0.6"));
    for key in ["semantic_profile", "commands", "validation_profile"] {
        record.remove(key);
    }
    legacy["record"]["deep_candidate_control"] = ordered_nested(70);
    controls.push(check("valid deep legacy content", &legacy, true));
    legacy["record"]["deep_candidate_control"] = ordered_nested(140);
    controls.push(check("reader depth rejection", &legacy, false));
    controls.push(tampered_claim(&finish));
    controls.push(tampered_claim(&activate));

    println!(
        "{}",
        json!({
            "format":"core038.endpoint147-candidate-comparison.v1",
            "controls":controls,
            "finish":measure_paired(&finish),
            "activate":measure_paired(&activate),
            "whole_product_complete":false,
        })
    );
}
