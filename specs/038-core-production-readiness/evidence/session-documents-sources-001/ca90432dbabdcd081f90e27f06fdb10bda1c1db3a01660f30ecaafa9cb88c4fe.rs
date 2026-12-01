//! The public facade supports checked Session use without private core crates.
use behavior_engine::invocation::RequestedInvocation;
use behavior_engine::store::documents::{EvidencePolicy, HistoryRef, SeedEntity};
use behavior_engine::store::session::{Establishment, Session, SessionStatus};
use behavior_engine::store::{Backend, InMemoryBackend, Store};
use serde_json::json;
use std::collections::BTreeMap;

#[test]
fn public_session_establishes_prepares_commits_and_delivers_original_invocation() {
    exercise(
        InMemoryBackend::new(),
        |session| session.commit().unwrap(),
        true,
    );
}

#[test]
fn public_session_raw_documents_preserve_decode_refusals_and_allowed_actions() {
    let m = behavior_engine::admit(include_str!(
        "../../tests/fixtures/wire/valid/accounts.json"
    ))
    .unwrap();
    let seed = vec![
        SeedEntity {
            entity: "Customer".into(),
            value: json!({"id":"c1","name":"Ada"}),
        },
        SeedEntity {
            entity: "Account".into(),
            value: json!({"id":"a1","owner":"c1","balance":"0.00"}),
        },
    ];
    let genesis =
        behavior_engine::store::store::genesis_for(&m, EvidencePolicy::none(), seed.clone());
    let mut store = Store::create(InMemoryBackend::new(), &m, genesis).unwrap();
    let origin = store.current_history().unwrap();
    let snapshot = json!({"format":"behavior.snapshot.v1","data_version":behavior_engine::store::documents::data_version(&store.store_id().unwrap(), &origin.state_ref()),
        "entities":seed.iter().map(|v| json!({"entity":v.entity,"value":v.value})).collect::<Vec<_>>(),"facts":{}}).to_string();
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    let mut session = Session::open(
        &mut store,
        &m,
        Establishment {
            expected_origin: &origin,
            expected_head: &origin,
            origin_program: &m,
            historical_modules: &modules,
            migrations: &migrations,
            legacy_migration_evidence: None,
        },
    )
    .unwrap();
    for text in ["[]".to_owned(), json!({"format":"behavior.invocation.v1","capability":"deposit","bindings":{"account":{"entity":"Account","id":"a1"}},"input":{"amount":"1.00"},"context":{}}).to_string()] {
        let expected = behavior_engine::invocation::invoke_document(&m, &text, &snapshot, None).unwrap();
        let record = session.prepare_document(&text, "2026-10-02T10:00:00Z", None).unwrap();
        assert_eq!(record.to_json_string(), expected.to_json_string());
        assert_eq!(record.diagnostics(), expected.diagnostics());
    }
    assert_eq!(session.status(), SessionStatus::Prepared);
    assert_eq!(session.commit().unwrap().history.position, 1);
    let mut delivered = Vec::new();
    session.deliver(&mut delivered).unwrap();
    assert_eq!(session.status(), SessionStatus::Ready);
    assert!(!delivered.is_empty());
}
fn exercise<B: Backend>(
    backend: B,
    commit: impl FnOnce(&mut Session<'_, '_, B>) -> behavior_engine::store::session::Confirmed,
    deliver: bool,
) -> (
    behavior_engine::semantic::module::Module,
    HistoryRef,
    HistoryRef,
    String,
) {
    let m = behavior_engine::admit(include_str!(
        "../../tests/fixtures/wire/valid/accounts.json"
    ))
    .unwrap();
    let seed = vec![
        SeedEntity {
            entity: "Customer".into(),
            value: json!({"id":"c1","name":"Ada"}),
        },
        SeedEntity {
            entity: "Account".into(),
            value: json!({"id":"a1","owner":"c1","balance":"0.00"}),
        },
    ];
    let genesis = behavior_engine::store::store::genesis_for(&m, EvidencePolicy::none(), seed);
    let mut store = Store::create(backend, &m, genesis).unwrap();
    let origin = store.history_at(0).unwrap();
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    let mut session = Session::open(
        &mut store,
        &m,
        Establishment {
            expected_origin: &origin,
            expected_head: &origin,
            origin_program: &m,
            historical_modules: &modules,
            migrations: &migrations,
            legacy_migration_evidence: None,
        },
    )
    .unwrap();
    let (request,errors)=RequestedInvocation::decode(&json!({"format":"behavior.invocation.v1","capability":"deposit",
        "bindings":{"account":{"entity":"Account","id":"a1"}},"input":{"amount":"1.00"},"context":{}}).to_string()).unwrap();
    assert!(errors.is_empty());
    let expected = session
        .prepare(&request.unwrap(), "2026-10-02T10:00:00Z", None)
        .unwrap()
        .to_json_string();
    let receipt = commit(&mut session);
    assert_eq!(receipt.history.position, 1);
    if deliver {
        let mut delivered = Vec::new();
        session.deliver(&mut delivered).unwrap();
        assert_eq!(delivered, expected.as_bytes());
        assert_eq!(session.status(), SessionStatus::Ready);
    }
    drop(session);
    assert_eq!(store.current_history().unwrap(), receipt.history);
    (m, origin, receipt.history, expected)
}

#[cfg(target_os = "linux")]
#[test]
fn public_durable_session_recovers_committed_and_noncommitting_responses() {
    use behavior_engine::store::journal::JournalBackend;
    use std::os::unix::fs::PermissionsExt;
    struct Root(std::path::PathBuf);
    impl Drop for Root {
        fn drop(&mut self) {
            std::fs::remove_dir_all(&self.0).unwrap();
        }
    }
    let path = std::env::temp_dir().join(format!(
        "core038-public-journal-{}-{}",
        std::process::id(),
        std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .unwrap()
            .as_nanos()
    ));
    std::fs::create_dir(&path).unwrap();
    std::fs::set_permissions(&path, std::fs::Permissions::from_mode(0o700)).unwrap();
    let root = Root(path);
    let (m, origin, head, original) = exercise(
        JournalBackend::open(&root.0).unwrap(),
        |session| session.commit_with_recovery("public-original").unwrap(),
        false,
    );
    let mut store = Store::open(JournalBackend::open(&root.0).unwrap()).unwrap();
    let modules = BTreeMap::from([(m.behavior_version(), m.clone())]);
    let migrations = BTreeMap::new();
    let mut session = Session::recover(
        &mut store,
        &m,
        Establishment {
            expected_origin: &origin,
            expected_head: &head,
            origin_program: &m,
            historical_modules: &modules,
            migrations: &migrations,
            legacy_migration_evidence: None,
        },
        "public-original",
    )
    .unwrap();
    assert_eq!(session.history(), &head);
    assert_eq!(session.status(), SessionStatus::CommittedUndelivered);
    let mut bytes = Vec::new();
    session.deliver(&mut bytes).unwrap();
    assert_eq!(bytes, original.as_bytes());
    assert_eq!(session.status(), SessionStatus::Ready);
    let intent = json!({"format":"behavior.capability_intent.v1",
        "capability":"deposit","bindings":{"account":{"entity":"Account","id":"missing"}},
        "input":{"amount":"1.00"},"metadata":{"message":"original-intent"}})
    .to_string();
    let record = session
        .prepare_intent(&intent, &json!({}), "2026-10-02T10:00:00Z")
        .unwrap();
    assert_eq!(
        record.as_json()["intent_metadata"]["message"],
        "original-intent"
    );
    let original_refusal = record.to_json_string();
    let original_diagnostics = record.diagnostics().clone();
    session.retain_observation("public-refusal").unwrap();
    assert_eq!(session.status(), SessionStatus::ObservationUndelivered);
    assert!(session.confirmed().is_none());
    drop(session);
    drop(store);
    let mut store = Store::open(JournalBackend::open(&root.0).unwrap()).unwrap();
    {
        let mut session = Session::recover(
            &mut store,
            &m,
            Establishment {
                expected_origin: &origin,
                expected_head: &head,
                origin_program: &m,
                historical_modules: &modules,
                migrations: &migrations,
                legacy_migration_evidence: None,
            },
            "public-refusal",
        )
        .unwrap();
        assert_eq!(session.status(), SessionStatus::ObservationUndelivered);
        assert!(session.confirmed().is_none());
        assert_eq!(
            session.observation().unwrap().diagnostics(),
            &original_diagnostics
        );
        let mut bytes = Vec::new();
        session.deliver_observation(&mut bytes).unwrap();
        assert_eq!(bytes, original_refusal.as_bytes());
        assert_eq!(session.status(), SessionStatus::Ready);
    }
    assert_eq!(store.current_history().unwrap(), head);
    assert!(store.backend().record(2).unwrap().is_none());
}
