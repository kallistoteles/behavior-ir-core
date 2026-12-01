#![cfg(target_os = "linux")]
#![allow(clippy::unwrap_used, clippy::expect_used)]
mod common;
use behavior_core::invocation::{InvocationRecord, RequestedInvocation, invoke_document};
use behavior_core::semantic::module::Module;
use behavior_store::documents::{EvidencePolicy, HistoryRef, SeedEntity, data_version};
use behavior_store::journal::JournalBackend;
use behavior_store::store::session::{Establishment, Session, SessionStatus};
use behavior_store::{Backend, InMemoryBackend, Store};
use serde_json::{Value, json};
use std::collections::{BTreeMap, BTreeSet};
use std::os::unix::fs::PermissionsExt;
use std::sync::atomic::{AtomicU64, Ordering};
static NEXT: AtomicU64 = AtomicU64::new(0);
struct Root(std::path::PathBuf);
impl Root {
    fn new() -> Self {
        let p = std::env::temp_dir().join(format!(
            "core038-documents-{}-{}",
            std::process::id(),
            NEXT.fetch_add(1, Ordering::Relaxed)
        ));
        std::fs::create_dir(&p).unwrap();
        std::fs::set_permissions(&p, std::fs::Permissions::from_mode(0o700)).unwrap();
        Self(p)
    }
    fn backend(&self) -> JournalBackend {
        JournalBackend::open(&self.0).unwrap()
    }
}
impl Drop for Root {
    fn drop(&mut self) {
        std::fs::remove_dir_all(&self.0).unwrap();
    }
}
fn fixture() -> (Module, Value, Vec<String>) {
    let dir = common::fixtures().join("invocation");
    let module = behavior_core::admit(&common::read(&dir.join("modules/ledger.json"))).unwrap();
    let snapshot = common::json(&dir.join("snapshots/s1.json"));
    let mut cases: Vec<_> = common::files(&dir.join("invocations"), ".json")
        .iter()
        .map(|p| common::read(p))
        .collect();
    cases.extend([json!(null), json!([]), json!({}),
        json!({"format":"wrong","capability":"missing","bindings":{"a":{"entity":"","id":1}},"input":[],"context":null,"extra":true}),
        json!({"format":"behavior.invocation.v1","capability":"transfer","bindings":{},"input":{},"context":{},"extra":true})
    ].into_iter().map(|v| v.to_string()));
    (module, snapshot, cases)
}
fn create<B: Backend>(backend: B, m: &Module, snapshot: &Value) -> Store<B> {
    let seed = snapshot["entities"]
        .as_array()
        .unwrap()
        .iter()
        .map(|v| SeedEntity {
            entity: v["entity"].as_str().unwrap().into(),
            value: v["value"].clone(),
        })
        .collect();
    Store::create(
        backend,
        m,
        behavior_store::store::genesis_for(m, EvidencePolicy::none(), seed),
    )
    .unwrap()
}
fn original<B: Backend>(
    store: &Store<B>,
    m: &Module,
    snapshot: &Value,
    text: &str,
) -> InvocationRecord {
    let mut snapshot = snapshot.clone();
    snapshot["data_version"] = json!(data_version(
        &store.store_id().unwrap(),
        &store.current().unwrap()
    ));
    invoke_document(m, text, &snapshot.to_string(), None).unwrap()
}
fn established<'a>(
    origin: &'a HistoryRef,
    head: &'a HistoryRef,
    m: &'a Module,
    modules: &'a BTreeMap<String, Module>,
    migrations: &'a behavior_store::replay::Migrations,
) -> Establishment<'a> {
    Establishment {
        expected_origin: origin,
        expected_head: head,
        origin_program: m,
        historical_modules: modules,
        migrations,
        legacy_migration_evidence: None,
    }
}
fn material<B: Backend>(backend: &B, m: &Module, position: u64) -> Value {
    let mut keys = BTreeSet::new();
    let universes: Vec<_> = m
        .entities()
        .keys()
        .map(|entity| {
            let history: Vec<_> = (0..=position)
                .map(|p| {
                    let mut members = backend.keys_at(entity, p).unwrap();
                    members.sort();
                    keys.extend(members.clone());
                    members
                })
                .collect();
            json!({"entity":entity,"history":history})
        })
        .collect();
    let entities: Vec<_> = keys.into_iter().map(|key| {
        let history: Vec<_> = (0..=position).map(|p| {
            let mut incoming = backend.incoming_at(&key, p).unwrap();
            incoming.sort_by_key(|e| (e.entity.clone(), e.id.clone(), e.field.clone()));
            json!({"version":backend.version_at(&key,p).unwrap(),"used":backend.used_at(&key,p).unwrap(),"incoming":incoming})
        }).collect();
        json!({"key":key,"history":history,"removed":backend.removed_at(&key).unwrap(),
            "revisions":(1..=position+2).map(|r| backend.version(&key,r).unwrap()).collect::<Vec<_>>()})
    }).collect();
    json!({"genesis":backend.genesis().unwrap(),"head":backend.head().unwrap(),
        "events":(1..=position+1).map(|p| backend.record(p).unwrap()).collect::<Vec<_>>(),
        "universes":universes,"entities":entities})
}
#[test]
fn raw_documents_preserve_complete_core_results_and_candidate_authority() {
    let (m, snapshot, cases) = fixture();
    let store = create(InMemoryBackend::new(), &m, &snapshot);
    let before = store.current_history().unwrap();
    let mut refusals = 0;
    for text in cases {
        let expected = original(&store, &m, &snapshot, &text);
        let actual = store
            .invoke_document(&m, &text, common::T0, None, None)
            .unwrap();
        assert_eq!(
            actual.record.to_json_string(),
            expected.to_json_string(),
            "{text}"
        );
        assert_eq!(
            actual.record.diagnostics(),
            expected.diagnostics(),
            "{text}"
        );
        let allowed = expected.as_json()["kind"] == "action"
            && expected
                .inner_record()
                .is_some_and(|r| r["result"] == "ALLOW");
        assert_eq!(actual.bundle.is_some(), allowed, "{text}");
        if let Some(requested) = RequestedInvocation::decode(&text).unwrap().0 {
            let reference = store
                .invoke(&m, &requested, common::T0, None, None)
                .unwrap();
            assert_eq!(
                serde_json::to_value(&actual.bundle).unwrap(),
                serde_json::to_value(&reference.bundle).unwrap(),
                "{text}"
            );
        }
        if expected.as_json()["outcome"]
            .get("decode_evidence")
            .is_some()
        {
            refusals += 1;
        }
        assert!(
            store
                .replay_invocation(&m, &actual.record.to_json_string())
                .unwrap()
                .matches
        );
    }
    assert!(refusals >= 5);
    assert_eq!(store.current_history().unwrap(), before);
    assert!(store.backend().record(1).unwrap().is_none());
}
#[test]
fn raw_document_sessions_recover_exact_committed_and_noncommitting_originals() {
    let (m, snapshot, cases) = fixture();
    let mut committed = 0;
    let mut observations = 0;
    for text in cases {
        let root = Root::new();
        let mut store = create(root.backend(), &m, &snapshot);
        let origin = store.current_history().unwrap();
        let expected = original(&store, &m, &snapshot, &text);
        let allowed = expected.as_json()["kind"] == "action"
            && expected
                .inner_record()
                .is_some_and(|r| r["result"] == "ALLOW");
        let mut reference = create(InMemoryBackend::new(), &m, &snapshot);
        let reference_commit =
            RequestedInvocation::decode(&text)
                .unwrap()
                .0
                .and_then(|requested| {
                    let invocation = reference
                        .invoke(&m, &requested, common::T0, None, None)
                        .unwrap();
                    invocation.bundle.map(|bundle| {
                        reference
                            .commit(&m, &bundle.evaluated_state, &bundle)
                            .unwrap()
                    })
                });
        assert_eq!(reference_commit.is_some(), allowed);
        let modules = BTreeMap::from([(m.behavior_version(), m.clone())]);
        let migrations = BTreeMap::new();
        let head;
        {
            let mut session = Session::open(
                &mut store,
                &m,
                established(&origin, &origin, &m, &modules, &migrations),
            )
            .unwrap();
            let actual = session.prepare_document(&text, common::T0, None).unwrap();
            assert_eq!(actual.to_json_string(), expected.to_json_string(), "{text}");
            assert_eq!(actual.diagnostics(), expected.diagnostics(), "{text}");
            if allowed {
                assert_eq!(session.status(), SessionStatus::Prepared);
                let confirmed = session.commit_with_recovery("original-document").unwrap();
                assert_eq!(
                    serde_json::to_value(&confirmed.publication).unwrap(),
                    serde_json::to_value(reference_commit.as_ref().unwrap()).unwrap()
                );
                head = confirmed.history;
                assert_eq!(session.status(), SessionStatus::CommittedUndelivered);
                committed += 1;
            } else {
                assert_eq!(session.status(), SessionStatus::Ready);
                assert!(session.commit().is_err());
                session.retain_observation("original-document").unwrap();
                assert_eq!(session.status(), SessionStatus::ObservationUndelivered);
                head = origin.clone();
                observations += 1;
            }
            assert!(session.prepare_document(&text, common::T0, None).is_err());
        }
        drop(store);
        let mut reopened = Store::open(root.backend()).unwrap();
        {
            let mut session = Session::recover(
                &mut reopened,
                &m,
                established(&origin, &head, &m, &modules, &migrations),
                "original-document",
            )
            .unwrap();
            assert_eq!(
                session.observation().unwrap().to_json_string(),
                expected.to_json_string()
            );
            assert_eq!(
                session.observation().unwrap().diagnostics(),
                expected.diagnostics()
            );
            let mut delivered = Vec::new();
            if allowed {
                session.deliver(&mut delivered).unwrap();
            } else {
                session.deliver_observation(&mut delivered).unwrap();
            }
            assert_eq!(delivered, expected.to_json_string().as_bytes());
            assert_eq!(session.status(), SessionStatus::Ready);
        }
        assert_eq!(reopened.current_history().unwrap(), head);
        assert_eq!(head, reference.current_history().unwrap());
        assert_eq!(
            material(reopened.backend(), &m, head.position),
            material(reference.backend(), &m, head.position),
            "{text}"
        );
        assert_eq!(head.position, u64::from(allowed));
        assert!(
            reopened
                .backend()
                .record(head.position + 1)
                .unwrap()
                .is_none()
        );
    }
    assert!(committed > 0 && observations >= 5);
}
#[test]
fn transport_errors_quarantine_without_a_response_or_publication() {
    let (m, snapshot, _) = fixture();
    for text in [
        "not JSON",
        "{",
        r#"{"format":"behavior.invocation.v1","format":"behavior.invocation.v1"}"#,
        r#"{"input":{"n":0.0}}"#,
    ] {
        let root = Root::new();
        let mut store = create(root.backend(), &m, &snapshot);
        let origin = store.current_history().unwrap();
        let error = invoke_document(&m, text, &snapshot.to_string(), None)
            .unwrap_err()
            .to_string();
        assert!(
            store
                .invoke_document(&m, text, common::T0, None, None)
                .unwrap_err()
                .to_string()
                .contains(&error)
        );
        let modules = BTreeMap::new();
        let migrations = BTreeMap::new();
        {
            let mut session = Session::open(
                &mut store,
                &m,
                established(&origin, &origin, &m, &modules, &migrations),
            )
            .unwrap();
            assert!(
                session
                    .prepare_document(text, common::T0, None)
                    .unwrap_err()
                    .to_string()
                    .contains(&error)
            );
            assert_eq!(session.status(), SessionStatus::Quarantined);
            assert!(session.observation().is_none());
            assert!(session.confirmed().is_none());
            assert!(session.commit_with_recovery("invalid-document").is_err());
            assert!(session.retain_observation("invalid-document").is_err());
        }
        assert_eq!(store.current_history().unwrap(), origin);
        assert!(store.backend().record(1).unwrap().is_none());
    }
}

#[test]
fn documents_cannot_bypass_a_moved_session_parent_or_commit_historical_results() {
    let (m, snapshot, cases) = fixture();
    let root = Root::new();
    let mut store = create(root.backend(), &m, &snapshot);
    let origin = store.current_history().unwrap();
    let text = cases
        .into_iter()
        .find(|text| {
            original(&store, &m, &snapshot, text)
                .inner_record()
                .is_some_and(|r| r["result"] == "ALLOW")
        })
        .unwrap();
    let expected = original(&store, &m, &snapshot, &text);
    let mut other = Store::open(root.backend()).unwrap();
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    {
        let mut session = Session::open(
            &mut store,
            &m,
            established(&origin, &origin, &m, &modules, &migrations),
        )
        .unwrap();
        let bundle = other
            .invoke_document(&m, &text, common::T0, None, None)
            .unwrap()
            .bundle
            .unwrap();
        other.commit(&m, &bundle.evaluated_state, &bundle).unwrap();
        // Existing Session authority/status checks precede even malformed transport.
        let error = session
            .prepare_document("not JSON", common::T0, None)
            .unwrap_err();
        assert!(error.to_string().contains("SESSION_HISTORY_MOVED"));
        assert_eq!(session.status(), SessionStatus::Quarantined);
        assert!(session.observation().is_none());
        assert!(session.confirmed().is_none());
        assert!(session.prepare_document(&text, common::T0, None).is_err());
    }
    let past = store
        .invoke_document(&m, &text, common::T0, None, Some(&origin.state_ref()))
        .unwrap();
    assert_eq!(past.record.to_json_string(), expected.to_json_string());
    assert_eq!(past.record.diagnostics(), expected.diagnostics());
    assert!(past.bundle.is_none());
    let mut false_state = origin.state_ref();
    false_state.state = format!("sha256:{}", "0".repeat(64));
    assert!(
        store
            .invoke_document(&m, &text, common::T0, None, Some(&false_state))
            .is_err()
    );
    assert_eq!(
        store.current_history().unwrap(),
        other.current_history().unwrap()
    );
    assert!(store.backend().record(2).unwrap().is_none());
}
