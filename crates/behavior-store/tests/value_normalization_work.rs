#![cfg(feature = "validation-work")]
#![allow(clippy::unwrap_used, clippy::expect_used)]
//! Exercise candidate normalization through the actual public Store invocation.
use behavior_core::{eval::work, invocation::RequestedInvocation};
use behavior_store::{InMemoryBackend, Store, documents::SeedEntity, store::genesis_v2_for};
use behavior_verify::governance::trusted::EvidencePolicyV2;
use serde_json::json;

#[test]
fn candidate_construction_does_not_reparse_an_existing_decision_value() {
    let loc = json!({"file":"value-normalization.beh","line":1});
    let module = behavior_core::admit(&json!({"ir_version":"0.7",
        "enums":[],"nominals":[],"derived":[],"reads":[],"invariants":[],"constraints":[],
        "entities":[{"name":"E","fields":[{"name":"x","type":{"t":"int"},"loc":loc}],"loc":loc}],
        "actions":[{"name":"set","params":[{"name":"e","role":"state","type":{"t":"entity","name":"E"}}],
            "preconditions":[],"postconditions":[],"effects":[{"target":{"param":"e","field":"x"},
            "value":{"op":"lit","type":{"t":"int"},"value":1,"loc":loc},"loc":loc}],"loc":loc}]
    }).to_string()).unwrap();
    let policy = EvidencePolicyV2::from_json(r#"{"format":"behavior.evidence_policy.v2","require":"none","execution_policies":[],"trusted_authorities":[]}"#).unwrap();
    let genesis = genesis_v2_for(
        &module,
        policy,
        vec![SeedEntity {
            entity: "E".into(),
            value: json!({"id":"e0","x":0}),
        }],
    )
    .unwrap();
    let store = Store::create(InMemoryBackend::new(), &module, genesis).unwrap();
    let (request, errors) = RequestedInvocation::decode(
        &json!({
            "format":"behavior.invocation.v1","capability":"set",
            "bindings":{"e":{"entity":"E","id":"e0"}},"input":{},"context":{}
        })
        .to_string(),
    )
    .unwrap();
    assert!(errors.is_empty());
    work::reset();
    let result = store
        .invoke(
            &module,
            &request.unwrap(),
            "2026-10-18T00:00:00Z",
            None,
            None,
        )
        .unwrap();
    let counts = work::read();
    let bundle = result.bundle.unwrap();
    assert_eq!(bundle.record["result"], "ALLOW");
    assert_eq!(bundle.record["record_version"], "0.8");
    assert_eq!(bundle.write_set.len(), 1);
    assert_eq!(bundle.write_set[0].new, json!(1));
    assert_eq!(
        counts.strict_decode_calls, 0,
        "candidate normalization performed a textual strict decode: {counts:?}"
    );
    assert_eq!(
        counts.record_parse_calls, 0,
        "candidate normalization reparsed an already materialized decision: {counts:?}"
    );
}
