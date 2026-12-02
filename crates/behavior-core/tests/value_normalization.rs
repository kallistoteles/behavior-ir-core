#![allow(clippy::unwrap_used, clippy::expect_used)]
//! In-memory normalization must equal the existing textual codec, including errors.
mod common;
use behavior_core::{
    DecisionRecord,
    canonical::{decode_strict, strict_value},
};
use serde_json::{Value, json};

fn same_value(value: Value) {
    let expected = decode_strict(&value.to_string());
    assert_eq!(strict_value(value.clone()), expected, "value: {value}");
}

fn nested(mut value: Value, depth: usize) -> Value {
    for level in 0..depth {
        value = if level % 2 == 0 {
            json!([value])
        } else {
            json!({"nested":value})
        };
    }
    value
}

#[test]
fn canonical_integer_string_and_container_values_match_the_text_codec() {
    let atoms = [
        Value::Null,
        json!(false),
        json!(true),
        json!(i64::MIN),
        json!(u64::MAX),
        json!(0),
        json!(1),
        json!("å\u{0}\n\"\\😀"),
        json!([]),
        json!({}),
    ];
    for left in &atoms {
        same_value(left.clone());
        for right in &atoms {
            same_value(json!([left, right]));
            same_value(json!({"a":left,"z":right}));
            same_value(json!({"escaped\"key":[left,{"å":right}]}));
        }
    }
}

#[test]
fn float_and_depth_failures_keep_the_exact_first_textual_error() {
    for number in [0.0, -0.0, 1.0, -1.5, 1e30] {
        same_value(json!(number));
        for depth in [0, 1, 31, 63, 64, 65, 125, 126, 127, 128, 140] {
            same_value(nested(json!(number), depth));
            same_value(json!({"a":nested(json!(0),depth),"z":number}));
            same_value(json!({"a":number,"z":nested(json!(0),depth)}));
        }
    }
    for depth in 0..=140 {
        same_value(nested(json!(u64::MAX), depth));
        same_value(nested(json!({}), depth));
    }
}

fn same_record(value: Value) {
    let expected = DecisionRecord::from_json(&value.to_string());
    let actual = DecisionRecord::from_value(value);
    match (expected, actual) {
        (Ok(expected), Ok(actual)) => {
            assert_eq!(actual.as_json(), expected.as_json());
            assert_eq!(actual.to_json_string(), expected.to_json_string());
            assert_eq!(actual.diagnostics(), expected.diagnostics());
            assert_eq!(actual.command_intents(), expected.command_intents());
        }
        (Err(expected), Err(actual)) => assert_eq!(actual.to_string(), expected.to_string()),
        (expected, actual) => panic!("text/value outcomes differ: {expected:?} / {actual:?}"),
    }
}

#[test]
fn command_record_values_preserve_complete_results_and_rejections() {
    let original = common::json(&common::fixtures().join("commands/records/receipt.json"));
    DecisionRecord::from_json(&original.to_string()).unwrap();
    for current in [false, true] {
        let mut good = original.clone();
        if current {
            good["record_version"] = json!("0.8");
            good["validation_profile"] = json!("behavior.complete_resulting_state.v1");
        }
        DecisionRecord::from_json(&good.to_string()).unwrap();
        same_record(good.clone());
        for mutation in [
            "unknown",
            "profile",
            "version",
            "result",
            "float",
            "duplicates",
            "command",
        ] {
            let mut bad = good.clone();
            match mutation {
                "unknown" => bad["unknown"] = json!(true),
                "profile" => bad["semantic_profile"] = json!("unsupported"),
                "version" => bad["record_version"] = json!("unsupported"),
                "result" => bad["result"] = json!("unsupported"),
                "float" => bad["input"]["recipient"] = json!(1.5),
                "duplicates" => {
                    let intent = bad["commands"]["intents"][0].clone();
                    bad["commands"]["intents"]
                        .as_array_mut()
                        .unwrap()
                        .push(intent);
                }
                "command" => bad["commands"]["intents"][0]["intent_hash"] = json!("wrong"),
                _ => unreachable!(),
            }
            same_record(bad);
        }
        for depth in [63, 64, 65, 127, 128, 140] {
            let mut bad = good.clone();
            bad["input"] = nested(json!(0), depth);
            same_record(bad);
        }
    }
    for value in [
        Value::Null,
        json!(1.5),
        json!({"record_version":"0.8","invalid":1.0}),
    ] {
        same_record(value);
    }
}
