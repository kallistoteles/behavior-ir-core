#[path = "record_component_subject.rs"]
mod subject;

fn fixture() -> (Vec<u8>, String) {
    (
        std::fs::read(std::env::var("CORE038_COMPONENT_FIXTURE").unwrap()).unwrap(),
        std::env::var("CORE038_COMPONENT_HASH").unwrap(),
    )
}

#[test]
fn exact_retained_record_round_trips() {
    let (bytes, hash) = fixture();
    let record = subject::decode_fixture(&bytes, 10, &hash).unwrap();
    let encoded = serde_json::to_value(&record).unwrap();
    let decoded = serde_json::from_value(encoded).unwrap();
    assert_eq!(record, decoded);
    assert_eq!(record.hash().unwrap(), hash);
}

#[test]
fn wrong_expected_position_rejects() {
    let (bytes, hash) = fixture();
    assert!(subject::decode_fixture(&bytes, 9, &hash).is_err());
}

#[test]
fn wrong_expected_identity_rejects() {
    let (bytes, _) = fixture();
    assert!(subject::decode_fixture(&bytes, 10, "sha256:wrong").is_err());
}

#[test]
fn changed_record_with_old_identity_rejects() {
    let (bytes, hash) = fixture();
    let mut entry: serde_json::Value = serde_json::from_slice(&bytes).unwrap();
    entry["record"]["new_versions"] = serde_json::json!([]);
    assert!(subject::decode_fixture(&serde_json::to_vec(&entry).unwrap(), 10, &hash).is_err());
}

#[test]
fn unknown_record_field_rejects() {
    let (bytes, hash) = fixture();
    let mut entry: serde_json::Value = serde_json::from_slice(&bytes).unwrap();
    entry["record"]["not_a_record_field"] = serde_json::json!(true);
    assert!(subject::decode_fixture(&serde_json::to_vec(&entry).unwrap(), 10, &hash).is_err());
}
