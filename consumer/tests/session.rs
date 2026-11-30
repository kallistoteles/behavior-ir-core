//! The public facade supports checked Session use without private core crates.
use behavior_engine::invocation::RequestedInvocation;
use behavior_engine::store::documents::{EvidencePolicy, SeedEntity};
use behavior_engine::store::session::{Establishment, Session, SessionStatus};
use behavior_engine::store::{InMemoryBackend, Store};
use serde_json::json;
use std::collections::BTreeMap;

#[test]
fn public_session_establishes_prepares_commits_and_delivers_original_invocation() {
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
    let mut store = Store::create(InMemoryBackend::new(), &m, genesis).unwrap();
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
    let receipt = session.commit().unwrap();
    assert_eq!(receipt.history.position, 1);
    let mut delivered = Vec::new();
    session.deliver(&mut delivered).unwrap();
    assert_eq!(delivered, expected.as_bytes());
    assert_eq!(session.status(), SessionStatus::Ready);
    drop(session);
    assert_eq!(store.current_history().unwrap(), receipt.history);
}
