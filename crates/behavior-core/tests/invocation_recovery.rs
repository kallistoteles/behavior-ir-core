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
