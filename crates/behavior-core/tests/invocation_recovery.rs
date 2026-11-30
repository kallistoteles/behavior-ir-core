#![allow(clippy::unwrap_used, clippy::expect_used)]
use behavior_core::invocation::InvocationRecord;
fn fixture() -> (behavior_core::semantic::module::Module, String) {
    (
        behavior_core::admit(include_str!(
            "../../../tests/fixtures/replay/018/rows/M08-H-D/module.json"
        ))
        .unwrap(),
        include_str!("../../../tests/fixtures/replay/018/records/M08-H-D.invocation.json")
            .trim()
            .to_string(),
    )
}
#[test]
fn recovered_record_has_the_same_semantic_bytes_and_identity() {
    let (module, text) = fixture();
    let original: serde_json::Value = serde_json::from_str(&text).unwrap();
    let record = InvocationRecord::from_replay(&module, &text).unwrap();
    assert_eq!(record.as_json(), &original);
    assert_eq!(record.record_id(), original["record_id"].as_str().unwrap());
    assert!(record.diagnostics().is_null());
}
#[test]
fn modified_record_never_becomes_a_recovered_value() {
    let (module, text) = fixture();
    let mut original: serde_json::Value = serde_json::from_str(&text).unwrap();
    original["record_id"] = serde_json::json!("invocation:forged");
    assert!(InvocationRecord::from_replay(&module, &original.to_string()).is_err());
    assert!(InvocationRecord::from_replay(&module, "{}").is_err());
}

mod common;
#[test]
fn replay_restores_supplied_module_diagnostics_for_actions_reads_and_intent_metadata() {
    use behavior_core::invocation::{
        RequestedInvocation, Snapshot, invoke_with_snapshot, with_intent_metadata,
    };
    let dir = common::fixtures().join("invocation");
    let mut wire = common::json(&dir.join("modules/ledger.json"));
    wire["ir_version"] = serde_json::json!("0.8");
    wire["commands"] = serde_json::json!([]);
    for action in wire["actions"].as_array_mut().unwrap() {
        action["command_effects"] = serde_json::json!([]);
    }
    wire["actions"]
        .as_array_mut()
        .unwrap()
        .retain(|action| action["name"] != "check_standing");
    let module = behavior_core::admit(&wire.to_string()).unwrap();
    let snapshot = Snapshot::decode(&module, &common::read(&dir.join("snapshots/s1.json")))
        .unwrap()
        .0
        .unwrap();
    let mut diagnosed = std::collections::BTreeSet::new();
    for path in common::files(&dir.join("invocations"), ".json") {
        let requested = RequestedInvocation::decode(&common::read(&path))
            .unwrap()
            .0
            .unwrap();
        let original = invoke_with_snapshot(&module, &requested, &snapshot).unwrap();
        let original =
            with_intent_metadata(original, Some(serde_json::json!({"request":"original"})))
                .unwrap();
        let restored = InvocationRecord::from_replay(&module, &original.to_json_string()).unwrap();
        assert_eq!(restored.to_json_string(), original.to_json_string());
        assert_eq!(
            restored.diagnostics(),
            original.diagnostics(),
            "{}",
            path.display()
        );
        if !original.diagnostics().is_null() {
            diagnosed.insert(original.as_json()["kind"].as_str().unwrap().to_owned());
        }
    }
    assert_eq!(
        diagnosed,
        std::collections::BTreeSet::from(["action".to_owned(), "read".to_owned()])
    );
}
