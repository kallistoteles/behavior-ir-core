use behavior_core::{admit, migration, schema};
use serde_json::{Value, json};

fn main() {
    let path = std::env::args().nth(1).expect("case path");
    let case: Value = serde_json::from_str(&std::fs::read_to_string(path).unwrap()).unwrap();
    let source = admit(case["source"].as_str().unwrap()).expect("source admission");
    let target = admit(case["target"].as_str().unwrap()).expect("target admission");
    let mut document = case["migration"].clone();
    document["source"] = json!(schema(&source).hash);
    document["target"] = json!(schema(&target).hash);
    let admitted = migration::admit_migration(&source, &target, &document.to_string())
        .expect("migration admission");
    let source_override = case["apply_source"]
        .as_str()
        .map(|text| admit(text).expect("alternate source admission"));
    let actual_source = source_override.as_ref().unwrap_or(&source);
    let result = migration::transform_one(
        &admitted,
        actual_source,
        &target,
        case["entity"].as_str().unwrap(),
        &case["value"],
    );
    let output = match result {
        Ok(value) => json!({"result": "TRANSFORMED", "value": value}),
        Err(refusal) => json!({
            "result": refusal.code,
            "message": refusal.message,
            "rule": refusal.rule,
            "entities": refusal.entities,
            "count": refusal.count,
        }),
    };
    println!("{output}");
}
