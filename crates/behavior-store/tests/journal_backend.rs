#![cfg(target_os = "linux")]
#![allow(clippy::unwrap_used, clippy::expect_used)]
mod common;
use behavior_store::documents::EvidencePolicy;
use behavior_store::journal::JournalBackend;
use behavior_store::{Backend, Store};
use std::os::unix::fs::PermissionsExt;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
static NEXT: AtomicU64 = AtomicU64::new(0);
struct Root(PathBuf);
impl Root {
    fn new() -> Self {
        let p = std::env::temp_dir().join(format!(
            "core038-journal-{}-{}",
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
fn create(root: &Root) -> Store<JournalBackend> {
    let m = common::accounts();
    Store::create(
        root.backend(),
        &m,
        behavior_store::store::genesis_for(&m, EvidencePolicy::none(), common::accounts_seed()),
    )
    .unwrap()
}
#[test]
fn absent_is_distinct_from_partial_or_untrusted_storage() {
    let root = Root::new();
    assert!(root.backend().genesis().unwrap().is_none());
    std::fs::write(root.0.join("journal-00000000000000000000.json"), b"{}").unwrap();
    assert!(JournalBackend::open(&root.0).is_err());
    let missing = root.0.join("not-created");
    assert!(JournalBackend::open(&missing).is_err());
    assert!(!missing.exists());
}
#[test]
fn reopen_and_equivalent_create_preserve_original_lineage_and_exact_retry() {
    let root = Root::new();
    let m = common::accounts();
    let mut store = create(&root);
    let b = common::act(
        &store,
        "deposit",
        &[("account", "a1")],
        serde_json::json!({"amount":"1.00"}),
    )
    .bundle
    .unwrap();
    let committed = store.commit(&m, &b.evaluated_state, &b).unwrap();
    let head = store.current_history().unwrap();
    drop(store);
    let mut reopened = Store::open(root.backend()).unwrap();
    let retry = reopened.commit(&m, &b.evaluated_state, &b).unwrap();
    assert!(retry.already);
    assert_eq!(retry.record_id, committed.record_id);
    assert_eq!(reopened.current_history().unwrap(), head);
    drop(reopened);
    assert_eq!(create(&root).current_history().unwrap(), head);
    assert!(root.backend().record(2).unwrap().is_none());
}
#[test]
fn independent_handles_serialize_compare_and_set() {
    let root = Root::new();
    let m = common::accounts();
    let mut a = create(&root);
    let mut b = Store::open(root.backend()).unwrap();
    let x = common::act(
        &a,
        "deposit",
        &[("account", "a1")],
        serde_json::json!({"amount":"1.00"}),
    )
    .bundle
    .unwrap();
    let y = common::act(
        &b,
        "deposit",
        &[("account", "a1")],
        serde_json::json!({"amount":"2.00"}),
    )
    .bundle
    .unwrap();
    a.commit(&m, &x.evaluated_state, &x).unwrap();
    assert!(b.commit(&m, &y.evaluated_state, &y).is_err());
    assert_eq!(a.current_history().unwrap(), b.current_history().unwrap());
    assert!(b.backend().record(2).unwrap().is_none());
}
#[test]
fn shared_reference_host_conformance() {
    let roots = std::cell::RefCell::new(Vec::new());
    let report = behavior_store::conformance::run(|| {
        let root = Root::new();
        let backend = root.backend();
        roots.borrow_mut().push(root);
        backend
    });
    assert!(report.ok(), "{report:?}");
}
#[test]
fn symlink_and_unsafe_root_are_refused() {
    let root = Root::new();
    std::fs::set_permissions(&root.0, std::fs::Permissions::from_mode(0o777)).unwrap();
    assert!(JournalBackend::open(&root.0).is_err());
    std::fs::set_permissions(&root.0, std::fs::Permissions::from_mode(0o700)).unwrap();
    let alias = root.0.join("alias");
    std::os::unix::fs::symlink(Path::new(".."), &alias).unwrap();
    assert!(JournalBackend::open(&alias).is_err());
}

#[test]
fn actual_racing_writers_publish_one_complete_event() {
    let root = Root::new();
    drop(create(&root));
    let barrier = std::sync::Arc::new(std::sync::Barrier::new(3));
    let workers: Vec<_> = ["1.00", "2.00"]
        .into_iter()
        .map(|amount| {
            let path = root.0.clone();
            let barrier = barrier.clone();
            std::thread::spawn(move || {
                let m = common::accounts();
                let mut store = Store::open(JournalBackend::open(&path).unwrap()).unwrap();
                let b = common::act(
                    &store,
                    "deposit",
                    &[("account", "a1")],
                    serde_json::json!({"amount":amount}),
                )
                .bundle
                .unwrap();
                barrier.wait();
                store.commit(&m, &b.evaluated_state, &b).is_ok()
            })
        })
        .collect();
    barrier.wait();
    assert_eq!(
        workers
            .into_iter()
            .map(|worker| usize::from(worker.join().unwrap()))
            .sum::<usize>(),
        1
    );
    let reopened = Store::open(root.backend()).unwrap();
    assert_eq!(reopened.current().unwrap().position, 1);
    assert!(reopened.backend().record(2).unwrap().is_none());
}

#[test]
fn malformed_commit_products_never_publish_any_component() {
    let root = Root::new();
    let m = common::accounts();
    let mut reference = common::accounts_store();
    let b = common::act(
        &reference,
        "deposit",
        &[("account", "a1")],
        serde_json::json!({"amount":"1.00"}),
    )
    .bundle
    .unwrap();
    reference.commit(&m, &b.evaluated_state, &b).unwrap();
    let record = reference.backend().record(1).unwrap().unwrap();
    let head = reference.backend().head().unwrap().unwrap();
    let store = create(&root);
    let parent = store.current_history().unwrap();
    drop(store);
    let mut backend = root.backend();
    for variant in 0..5 {
        let mut versions = record.new_versions.clone();
        let mut removals = Vec::new();
        let mut refs = record.ref_changes.clone();
        let mut new_head = head.clone();
        let mut event = record.clone();
        match variant {
            0 => {
                versions.clear();
            }
            1 => {
                removals.push(behavior_store::documents::EntityKey {
                    entity: "Account".into(),
                    id: "a1".into(),
                });
            }
            2 => {
                refs.push(behavior_store::documents::RefChange {
                    op: "add".into(),
                    source: behavior_store::documents::EntityKey {
                        entity: "Account".into(),
                        id: "a1".into(),
                    },
                    field: "invented".into(),
                    target: behavior_store::documents::EntityKey {
                        entity: "Account".into(),
                        id: "a2".into(),
                    },
                });
            }
            3 => {
                new_head.state_ref.position += 1;
            }
            _ => {
                event.previous_record = "sha256:wrong".into();
            }
        }
        assert!(
            backend
                .commit(
                    &parent.record,
                    &versions,
                    &removals,
                    &refs,
                    &event,
                    &new_head
                )
                .is_err()
        );
        assert!(!root.0.join("journal-00000000000000000001.json").exists());
        assert_eq!(backend.head().unwrap().unwrap().state_ref.position, 0);
    }
    assert_eq!(
        backend
            .commit(
                &parent.record,
                &record.new_versions,
                &[],
                &record.ref_changes,
                &record,
                &head
            )
            .unwrap(),
        behavior_store::CasOutcome::Applied
    );
    assert_eq!(
        Store::open(root.backend())
            .unwrap()
            .current()
            .unwrap()
            .position,
        1
    );
}

#[test]
fn orphaned_or_truncated_events_are_integrity_errors() {
    let root = Root::new();
    std::fs::write(root.0.join("journal-00000000000000000001.json"), b"{}").unwrap();
    assert!(JournalBackend::open(&root.0).is_err());
    std::fs::remove_file(root.0.join("journal-00000000000000000001.json")).unwrap();
    drop(create(&root));
    std::fs::write(
        root.0.join("journal-00000000000000000001.json"),
        b"{\"format\":",
    )
    .unwrap();
    assert!(JournalBackend::open(&root.0).is_err());
}

use behavior_core::invocation::RequestedInvocation;
use behavior_store::store::session::{Establishment, Session, SessionStatus};
use std::collections::BTreeMap;
fn request() -> RequestedInvocation {
    let (value, errors) = RequestedInvocation::decode(
        &serde_json::json!({
            "format":"behavior.invocation.v1","capability":"deposit",
            "bindings":{"account":{"entity":"Account","id":"a1"}},
            "input":{"amount":"1.00"},"context":{}
        })
        .to_string(),
    )
    .unwrap();
    assert!(errors.is_empty());
    value.unwrap()
}
fn expected<'a>(
    origin: &'a behavior_store::documents::HistoryRef,
    head: &'a behavior_store::documents::HistoryRef,
    module: &'a behavior_core::semantic::module::Module,
    modules: &'a BTreeMap<String, behavior_core::semantic::module::Module>,
    migrations: &'a behavior_store::replay::Migrations,
) -> Establishment<'a> {
    Establishment {
        expected_origin: origin,
        expected_head: head,
        origin_program: module,
        historical_modules: modules,
        migrations,
        legacy_migration_evidence: None,
    }
}
#[test]
fn original_undelivered_response_is_recovered_after_restart_without_recommit() {
    let root = Root::new();
    let m = common::accounts();
    let mut store = create(&root);
    let origin = store.current_history().unwrap();
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    let (original, accepted) = {
        let mut session = Session::open(
            &mut store,
            &m,
            expected(&origin, &origin, &m, &modules, &migrations),
        )
        .unwrap();
        let original = session
            .prepare(&request(), common::T0, None)
            .unwrap()
            .to_json_string();
        let accepted = session.commit_with_recovery("request-1").unwrap();
        (original, accepted)
    };
    drop(store);
    let mut store = Store::open(root.backend()).unwrap();
    let modules = BTreeMap::from([(m.behavior_version(), m.clone())]);
    {
        let mut session = Session::recover(
            &mut store,
            &m,
            expected(&origin, &accepted.history, &m, &modules, &migrations),
            "request-1",
        )
        .unwrap();
        assert_eq!(session.status(), SessionStatus::CommittedUndelivered);
        assert!(session.confirmed().unwrap().publication.already);
        let mut bytes = Vec::new();
        session.deliver(&mut bytes).unwrap();
        assert_eq!(bytes, original.as_bytes());
        assert_eq!(session.status(), SessionStatus::Ready);
    }
    assert_eq!(store.current_history().unwrap(), accepted.history);
    assert!(store.backend().record(2).unwrap().is_none());
}
#[test]
fn accepted_response_survives_a_later_writer_but_cannot_continue_from_old_parent() {
    let root = Root::new();
    let m = common::accounts();
    let mut store = create(&root);
    let origin = store.current_history().unwrap();
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    let original = {
        let mut session = Session::open(
            &mut store,
            &m,
            expected(&origin, &origin, &m, &modules, &migrations),
        )
        .unwrap();
        let text = session
            .prepare(&request(), common::T0, None)
            .unwrap()
            .to_json_string();
        session.commit_with_recovery("first").unwrap();
        text
    };
    let b = common::act(
        &store,
        "deposit",
        &[("account", "a1")],
        serde_json::json!({"amount":"2.00"}),
    )
    .bundle
    .unwrap();
    store.commit(&m, &b.evaluated_state, &b).unwrap();
    let head = store.current_history().unwrap();
    drop(store);
    let mut store = Store::open(root.backend()).unwrap();
    let modules = BTreeMap::from([(m.behavior_version(), m.clone())]);
    let mut session = Session::recover(
        &mut store,
        &m,
        expected(&origin, &head, &m, &modules, &migrations),
        "first",
    )
    .unwrap();
    assert!(!session.confirmed().unwrap().continuation_current);
    let mut bytes = Vec::new();
    session.deliver(&mut bytes).unwrap();
    assert_eq!(bytes, original.as_bytes());
    assert_eq!(session.status(), SessionStatus::Quarantined);
    assert!(session.prepare(&request(), common::T0, None).is_err());
}
#[test]
fn an_operation_key_cannot_be_rebound_to_another_parent() {
    let root = Root::new();
    let m = common::accounts();
    let mut store = create(&root);
    let origin = store.current_history().unwrap();
    let migrations = BTreeMap::new();
    let modules = BTreeMap::new();
    let head = {
        let mut session = Session::open(
            &mut store,
            &m,
            expected(&origin, &origin, &m, &modules, &migrations),
        )
        .unwrap();
        session.prepare(&request(), common::T0, None).unwrap();
        let accepted = session.commit_with_recovery("once").unwrap();
        session.deliver(&mut Vec::new()).unwrap();
        accepted.history
    };
    let modules = BTreeMap::from([(m.behavior_version(), m.clone())]);
    {
        let mut session = Session::open(
            &mut store,
            &m,
            expected(&origin, &head, &m, &modules, &migrations),
        )
        .unwrap();
        session.prepare(&request(), common::T0, None).unwrap();
        assert!(session.commit_with_recovery("once").is_err());
        assert_eq!(session.status(), SessionStatus::Quarantined);
        assert!(session.commit().is_err());
        assert!(session.retry_pending().is_err());
    }
    assert_eq!(store.current_history().unwrap(), head);
}

#[test]
fn altered_or_foreign_recovery_material_never_installs_an_accepted_result() {
    let root = Root::new();
    let m = common::accounts();
    let mut store = create(&root);
    let origin = store.current_history().unwrap();
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    let accepted = {
        let mut session = Session::open(
            &mut store,
            &m,
            expected(&origin, &origin, &m, &modules, &migrations),
        )
        .unwrap();
        session.prepare(&request(), common::T0, None).unwrap();
        session.commit_with_recovery("check").unwrap()
    };
    let path = root.0.join("operation-check.json");
    let original = std::fs::read(&path).unwrap();
    let modules = BTreeMap::from([(m.behavior_version(), m.clone())]);
    for variant in 0..4 {
        let mut raw: serde_json::Value = serde_json::from_slice(&original).unwrap();
        match variant {
            0 => {
                raw["operation_id"] = serde_json::json!("foreign");
            }
            1 => {
                raw["parent"]["record"] = serde_json::json!(format!("sha256:{}", "0".repeat(64)));
            }
            2 => {
                let mut response: serde_json::Value =
                    serde_json::from_str(raw["observation"].as_str().unwrap()).unwrap();
                response["record_id"] = serde_json::json!("invocation:forged");
                raw["observation"] = serde_json::json!(response.to_string());
            }
            _ => {
                raw["context"] = serde_json::json!({"format":"behavior.authorization_context.v2"});
            }
        }
        std::fs::write(&path, serde_json::to_vec(&raw).unwrap()).unwrap();
        assert!(
            Session::recover(
                &mut store,
                &m,
                expected(&origin, &accepted.history, &m, &modules, &migrations),
                "check"
            )
            .is_err()
        );
        assert_eq!(store.current_history().unwrap(), accepted.history);
        assert!(store.backend().record(2).unwrap().is_none());
    }
    std::fs::write(path, original).unwrap();
}

#[test]
fn retained_operation_without_genesis_is_corruption_not_an_absent_target() {
    let root = Root::new();
    let m = common::accounts();
    let mut store = create(&root);
    let origin = store.current_history().unwrap();
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    {
        let mut session = Session::open(
            &mut store,
            &m,
            expected(&origin, &origin, &m, &modules, &migrations),
        )
        .unwrap();
        session.prepare(&request(), common::T0, None).unwrap();
        session.commit_with_recovery("retained").unwrap();
    }
    drop(store);
    std::fs::remove_file(root.0.join("journal-00000000000000000001.json")).unwrap();
    std::fs::remove_file(root.0.join("journal-00000000000000000000.json")).unwrap();
    assert!(JournalBackend::open(&root.0).is_err());
    assert!(root.0.join("operation-retained.json").is_file());
}

#[test]
fn authenticated_context_survives_actual_journal_serialization_and_restart() {
    use behavior_verify::governance::trusted::*;
    let root = Root::new();
    let m = common::accounts();
    let fixture = |name: &str| common::read(&common::fixtures().join("governance-v2").join(name));
    let execution = ExecutionPolicyV2::from_json(&fixture("policy-none.json")).unwrap();
    let mut raw: serde_json::Value =
        serde_json::from_str(&fixture("evidence-policy.json")).unwrap();
    raw["execution_policies"] = serde_json::json!([execution.hash()]);
    let policy = EvidencePolicyV2::from_json(&raw.to_string()).unwrap();
    let context =
        AuthorizationContextV2::from_json(&fixture("context-unbound.json"), &execution).unwrap();
    let mut store = Store::create(
        root.backend(),
        &m,
        behavior_store::store::genesis_v2_for(&m, policy.clone(), common::accounts_seed()).unwrap(),
    )
    .unwrap();
    let origin = store.current_history().unwrap();
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    let (original, accepted) = {
        let mut session = Session::open(
            &mut store,
            &m,
            expected(&origin, &origin, &m, &modules, &migrations),
        )
        .unwrap();
        let original = session
            .prepare(&request(), "2026-10-05T12:00:00Z", None)
            .unwrap()
            .to_json_string();
        let seed = fixture("authorizer.seed");
        let issuer = signing_key_id(seed.trim()).unwrap();
        let authorization = authorize_trusted(
            &GovernanceSubject::Module(&m),
            &session.pending_candidate().unwrap(),
            &policy,
            &execution,
            &[],
            &issuer,
            &context,
        )
        .unwrap();
        let signed = sign_authorization(&authorization, seed.trim()).unwrap();
        let evidence = EvidenceV2::from_json(
            &serde_json::json!({"format":"behavior.evidence.v2",
            "execution_policy":execution.as_json(),"authorization":signed.as_json(),
            "verifications":[],"waivers":[],"waiver_signatures":[]})
            .to_string(),
        )
        .unwrap();
        session.attach_authorization(&evidence, &context).unwrap();
        (
            original,
            session.commit_with_recovery("authenticated").unwrap(),
        )
    };
    drop(store);
    let mut store = Store::open(root.backend()).unwrap();
    let modules = BTreeMap::from([(m.behavior_version(), m.clone())]);
    {
        let mut session = Session::recover(
            &mut store,
            &m,
            expected(&origin, &accepted.history, &m, &modules, &migrations),
            "authenticated",
        )
        .unwrap();
        let publication = &session.confirmed().unwrap().publication;
        assert!(publication.already);
        assert_eq!(publication.evidence_trust, Some("authenticated"));
        let mut bytes = Vec::new();
        session.deliver(&mut bytes).unwrap();
        assert_eq!(bytes, original.as_bytes());
    }
    let path = root.0.join("operation-authenticated.json");
    let original = std::fs::read(&path).unwrap();
    let mut altered: serde_json::Value = serde_json::from_slice(&original).unwrap();
    altered["context"]["policy_time"] = serde_json::json!("2026-10-06T12:00:00Z");
    std::fs::write(&path, serde_json::to_vec(&altered).unwrap()).unwrap();
    assert!(
        Session::recover(
            &mut store,
            &m,
            expected(&origin, &accepted.history, &m, &modules, &migrations),
            "authenticated"
        )
        .is_err()
    );
    assert_eq!(store.current_history().unwrap(), accepted.history);
    assert!(store.backend().record(2).unwrap().is_none());
    std::fs::write(path, original).unwrap();
}

#[test]
fn accepted_delivery_uses_its_archived_program_instead_of_a_new_current_program() {
    let root = Root::new();
    let m = common::accounts();
    let mut store = create(&root);
    let origin = store.current_history().unwrap();
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    let (original, accepted) = {
        let mut session = Session::open(
            &mut store,
            &m,
            expected(&origin, &origin, &m, &modules, &migrations),
        )
        .unwrap();
        let original = session
            .prepare(&request(), common::T0, None)
            .unwrap()
            .to_json_string();
        (
            original,
            session.commit_with_recovery("old-program").unwrap(),
        )
    };
    let mut wire = common::json(&common::fixtures().join("wire/valid/accounts.json"));
    let mut constraint = wire["constraints"][0].clone();
    constraint["name"] = serde_json::json!("always_valid_for_recovery_test");
    constraint["body"] = serde_json::json!({"op":"lit","type":{"t":"bool"},"value":true,"loc":{"file":"/recovery.beh","line":1}});
    wire["constraints"].as_array_mut().unwrap().push(constraint);
    let current = behavior_core::admit(&wire.to_string()).unwrap();
    assert_ne!(current.behavior_version(), m.behavior_version());
    assert_eq!(
        behavior_core::schema(&current).hash,
        behavior_core::schema(&m).hash
    );
    let modules = BTreeMap::from([(m.behavior_version(), m.clone())]);
    let mut session = Session::recover(
        &mut store,
        &current,
        expected(&origin, &accepted.history, &m, &modules, &migrations),
        "old-program",
    )
    .unwrap();
    let mut bytes = Vec::new();
    session.deliver(&mut bytes).unwrap();
    assert_eq!(bytes, original.as_bytes());
    assert_eq!(session.status(), SessionStatus::Ready);
    session.prepare(&request(), common::T0, None).unwrap();
    assert_eq!(session.status(), SessionStatus::Prepared);
}
