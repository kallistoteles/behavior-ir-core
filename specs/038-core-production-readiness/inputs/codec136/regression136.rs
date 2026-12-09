#[test]
fn journal_rejects_recovery_documents_its_reader_cannot_reopen() {
    use behavior_store::recovery::{RecoveryBackend, RecoveryRecord};

    let root = Root::new();
    let module = common::accounts();
    let store = create(&root);
    let parent = store.current_history().unwrap();
    let invocation = RequestedInvocation::decode(
        r#"{"format":"behavior.invocation.v1","capability":"unknown_action","bindings":{},"input":{},"context":{}}"#,
    )
    .unwrap()
    .0
    .unwrap();
    let observation = store
        .invoke(&module, &invocation, "2026-10-18T00:00:00Z", None, None)
        .unwrap();
    assert!(observation.bundle.is_none());

    for (depth, readable) in [(70, true), (140, false)] {
        let id = format!("diagnostic-depth-{depth}");
        let nested = (0..depth).fold(serde_json::json!(true), |value, _| {
            serde_json::Value::Array(vec![value])
        });
        let record: RecoveryRecord = serde_json::from_value(serde_json::json!({
            "format": "behavior.operation_recovery.v3",
            "operation_id": id,
            "parent": parent,
            "observation": observation.record.to_json_string(),
            "context": null,
            "provenance": {
                "program": behavior_core::serialize::to_wire_json(&module),
                "diagnostics": {"nested": nested}
            }
        }))
        .unwrap();
        let encoded = behavior_core::canonical::canonical(&record).unwrap();
        assert_eq!(
            behavior_core::canonical::decode_closed::<RecoveryRecord>(&encoded).is_ok(),
            readable
        );
        let prior = std::fs::read_dir(&root.0).unwrap().count();
        let saved = store.backend().save_operation(&id, &record);
        if readable {
            saved.unwrap();
            assert_eq!(root.backend().load_operation(&id).unwrap(), Some(record));
            assert_eq!(
                std::fs::read(root.0.join(format!("operation-{id}.json"))).unwrap(),
                encoded.as_bytes()
            );
        } else {
            assert!(
                saved
                    .unwrap_err()
                    .to_string()
                    .contains("recursion limit exceeded")
            );
            assert_eq!(root.backend().load_operation(&id).unwrap(), None);
            assert_eq!(std::fs::read_dir(&root.0).unwrap().count(), prior);
        }
    }
}
