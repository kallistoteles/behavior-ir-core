use behavior_verify::governance::trusted::GovernanceCandidate;
use serde_json::{Value as Json, json};

fn nested(depth: usize) -> Json {
    let mut value = Json::Null;
    for _ in 0..depth {
        value = Json::Array(vec![value]);
    }
    value
}

fn owned_check(content: &Json, borrowed: &Result<GovernanceCandidate, impl std::fmt::Display>) {
    #[cfg(owned)]
    {
        let value = content.clone();
        let stored_string = value["store"].as_str().map(str::as_ptr);
        let owned = GovernanceCandidate::from_owned_transition_content(value);
        match (borrowed, owned) {
            (Ok(expected), Ok((actual, retained))) => {
                assert_eq!(expected.hash(), actual.hash());
                assert_eq!(expected.as_json().to_string(), actual.as_json_ref().to_string());
                assert_eq!(actual.as_json().to_string(), actual.as_json_ref().to_string());
                if behavior_core::canonical::reusable_strict_value_inside(content, 1) {
                    assert!(retained.is_none());
                    assert_eq!(actual.content().to_string(), content.to_string());
                    assert_eq!(actual.content()["store"].as_str().map(str::as_ptr), stored_string);
                } else {
                    let retained = retained.unwrap();
                    assert_eq!(retained.to_string(), content.to_string());
                    assert_eq!(retained["store"].as_str().map(str::as_ptr), stored_string);
                }
            }
            (Err(expected), Err(actual)) => assert_eq!(expected.to_string(), actual.to_string()),
            _ => panic!("owned constructor changed the result"),
        }
    }
    #[cfg(not(owned))]
    let _ = (content, borrowed);
}

fn main() {
    let args: Vec<_> = std::env::args().collect();
    let raw: Json = serde_json::from_slice(&std::fs::read(&args[1]).unwrap()).unwrap();
    let bundle = &raw["record"]["bundle"];
    let mut exact = json!({
        "kind": "action", "store": bundle["store"], "evaluated_history": bundle["evaluated_history"],
        "behavior_version": bundle["behavior_version"], "record": bundle["record"],
        "entity_declarations": bundle["entity_declarations"], "read_set": bundle["read_set"],
        "read_facts": bundle["read_facts"], "write_set": bundle["write_set"],
        "write_lifecycle": bundle["write_lifecycle"],
    });
    if exact["read_facts"].is_null() {
        exact["read_facts"] = json!({});
    }
    if bundle.get("write_lifecycle").is_none() {
        exact["write_lifecycle"] = json!([]);
    }
    let original = GovernanceCandidate::from_transition_content(&exact).unwrap();
    assert_eq!(original.hash(), bundle["transition_hash"].as_str().unwrap());
    assert!(behavior_core::canonical::reusable_strict_value_inside(&exact, 1));
    let mut cases = vec![(exact.clone(), Some(true))];
    for field in exact.as_object().unwrap().keys() {
        let mut missing = exact.clone();
        missing.as_object_mut().unwrap().remove(field);
        cases.push((missing, Some(false)));
        let mut invalid = exact.clone();
        invalid[field] = json!(1.25);
        cases.push((invalid, Some(false)));
    }
    for version in ["0.4", "0.5", "0.6"] {
        for depth in [0, 60, 63, 64, 65, 110, 130] {
            let mut input = exact.clone();
            input["record"] = json!({
                "record_version": version, "behavior_version": exact["behavior_version"],
                "result":"ALLOW", "input":nested(depth)
            });
            cases.push((input, Some(depth < 125)));
        }
    }
    for profile in ["0.7", "0.8", "legacy", "unknown"] {
        let mut altered = exact.clone();
        altered["record"]["record_version"] = json!(profile);
        cases.push((altered, None));
    }
    let results: Vec<_> = cases.iter().map(|(input, expected)| {
        let result = GovernanceCandidate::from_transition_content(input);
        owned_check(input, &result);
        if let Some(ok) = expected {
            assert_eq!(result.is_ok(), *ok);
        }
        match result {
            Ok(value) => json!({"output":value.as_json(),"id":value.hash()}),
            Err(error) => json!({"error":error.to_string()}),
        }
    }).collect();
    println!("{}", serde_json::to_string(&results).unwrap());
}
