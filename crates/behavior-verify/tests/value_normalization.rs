#![allow(clippy::unwrap_used, clippy::expect_used)]
//! Candidate normalization must preserve the complete textual boundary.
#[path = "support/trusted.rs"]
mod oracle;
use behavior_verify::governance::trusted::GovernanceCandidate;
use serde_json::{Value, json};

fn same(value: Value) {
    let expected = GovernanceCandidate::from_json(&value.to_string());
    let actual = GovernanceCandidate::from_value(value);
    match (expected, actual) {
        (Ok(expected), Ok(actual)) => {
            assert_eq!(actual.as_json(), expected.as_json());
            assert_eq!(actual.hash(), expected.hash());
        }
        (Err(expected), Err(actual)) => assert_eq!(actual, expected),
        (expected, actual) => panic!("text/value outcomes differ: {expected:?} / {actual:?}"),
    }
}

#[test]
fn candidate_values_preserve_complete_claims_identities_and_error_order() {
    let good = oracle::candidate(&oracle::module());
    GovernanceCandidate::from_json(&good.to_string()).unwrap();
    same(good.clone());
    for field in ["format", "transition_hash", "content"] {
        let mut bad = good.clone();
        bad.as_object_mut().unwrap().remove(field);
        same(bad);
    }
    for mutation in [
        "unknown", "store", "history", "record", "facts", "reads", "hash", "float",
    ] {
        let mut bad = good.clone();
        match mutation {
            "unknown" => bad["unknown"] = json!(true),
            "store" => bad["content"]["store"] = json!("wrong"),
            "history" => bad["content"]["evaluated_history"]["position"] = json!(-1),
            "record" => bad["content"]["record"]["record_version"] = json!("unsupported"),
            "facts" => bad["content"]["read_facts"] = json!({"unknown":true}),
            "reads" => bad["content"]["read_set"] = json!(null),
            "hash" => bad["transition_hash"] = json!("wrong"),
            "float" => {
                bad["format"] = json!("wrong");
                bad["content"]["float"] = json!(1.5);
            }
            _ => unreachable!(),
        }
        same(bad);
    }
    for depth in [0, 31, 63, 64, 65, 125, 126, 127, 128, 140] {
        let mut nested = json!(0);
        for _ in 0..depth {
            nested = json!([nested]);
        }
        let mut bad = good.clone();
        bad["content"]["extra"] = nested;
        same(bad.clone());
        bad["z_float"] = json!(-0.0);
        same(bad);
    }
}

#[test]
fn candidate_sequence_envelopes_keep_existing_observations() {
    let good = oracle::candidate(&oracle::module());
    let ordinary = GovernanceCandidate::from_value(good.clone()).unwrap();
    let sequence = json!([good["format"], good["transition_hash"], good["content"]]);
    let decoded = GovernanceCandidate::from_value(sequence.clone()).unwrap();
    assert_eq!(decoded.as_json(), sequence);
    assert_eq!(decoded.hash(), ordinary.hash());
    // The existing serde sequence representation is retained, including the
    // public accessors' object-only projection. It confers no live authority.
    assert_eq!(decoded.kind(), "");
    assert_eq!(decoded.content(), &Value::Null);
    assert_eq!(
        decoded.subject(),
        json!({"migration_hash":null,"source_behavior":null,"target_behavior":null,
            "source_schema":null,"target_schema":null})
    );
    same(sequence);
}

#[test]
fn candidate_envelope_preserves_sequence_lengths_and_first_errors() {
    let good = oracle::candidate(&oracle::module());
    let cases = [
        (
            json!([good["format"]]),
            "invalid length 1, expected struct CandidateBody with 3 elements",
        ),
        (
            json!([good["format"], good["transition_hash"]]),
            "invalid length 2, expected struct CandidateBody with 3 elements",
        ),
        (
            json!([
                good["format"],
                good["transition_hash"],
                good["content"],
                null
            ]),
            "invalid length 4, expected fewer elements in array",
        ),
        (
            json!({"format":"bad","transition_hash":false,"content":null}),
            "invalid type: boolean `false`, expected a string",
        ),
        (
            json!({"a_unknown":false,"transition_hash":good["transition_hash"],
                "content":good["content"]}),
            "unknown field `a_unknown`, expected one of `format`, `transition_hash`, `content`",
        ),
    ];
    for (input, message) in cases {
        let error = GovernanceCandidate::from_value(input.clone()).unwrap_err();
        assert_eq!(error.code, "INVALID_GOVERNANCE_DOCUMENT");
        assert_eq!(error.message, message);
        same(input);
    }
}
