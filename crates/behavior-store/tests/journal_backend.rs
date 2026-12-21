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
fn session_refuses_missing_initial_references() {
    use behavior_store::StoreError;
    use behavior_store::store::session::{Establishment, Session};
    use std::collections::BTreeMap;

    let root = Root::new();
    let module = common::accounts();
    let store = create(&root);
    let origin = store.current_history().unwrap();
    drop(store);
    let path = root.0.join("journal-00000000000000000000.json");
    let mut entry: serde_json::Value =
        serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
    assert!(!entry["refs"].as_array().unwrap().is_empty());
    entry["refs"] = serde_json::json!([]);
    let corrupt = serde_json::to_vec(&entry).unwrap();
    std::fs::write(&path, &corrupt).unwrap();

    let mut reopened = Store::open(root.backend()).unwrap();
    assert_eq!(reopened.current_history().unwrap(), origin);
    let result = Session::open(
        &mut reopened,
        &module,
        Establishment {
            expected_origin: &origin,
            expected_head: &origin,
            origin_program: &module,
            historical_modules: &BTreeMap::new(),
            migrations: &BTreeMap::new(),
            legacy_migration_evidence: None,
        },
    );
    let error = match result {
        Ok(session) => panic!(
            "a missing initial reference relation produced {:?}",
            session.status()
        ),
        Err(error) => error,
    };
    assert!(
        matches!(
            error,
            StoreError::Contract {
                code: "STORE_INCOMPLETE",
                ..
            }
        ),
        "{error:?}"
    );
    assert_eq!(std::fs::read(&path).unwrap(), corrupt);
    assert!(reopened.backend().record(1).unwrap().is_none());
}

#[test]
fn journal_refuses_initial_references_outside_the_seed() {
    let root = Root::new();
    drop(create(&root));
    let path = root.0.join("journal-00000000000000000000.json");
    let original: serde_json::Value =
        serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
    let mut accepted = Vec::new();
    for endpoint in ["source", "target"] {
        let mut entry = original.clone();
        let refs = entry["refs"].as_array_mut().unwrap();
        let mut invalid = refs[0].clone();
        invalid[endpoint]["id"] = serde_json::json!("absent");
        refs.push(invalid);
        let corrupt = serde_json::to_vec(&entry).unwrap();
        std::fs::write(&path, &corrupt).unwrap();

        if JournalBackend::open(&root.0).is_ok() {
            accepted.push(endpoint);
        }
        assert_eq!(std::fs::read(&path).unwrap(), corrupt);
    }
    assert!(
        accepted.is_empty(),
        "Journal accepted absent endpoints: {accepted:?}"
    );
}

#[test]
fn nonregular_publications_are_refused_without_waiting_for_a_writer() {
    fn make_fifo(path: &Path) {
        use std::{ffi::CString, os::unix::ffi::OsStrExt};
        let path = CString::new(path.as_os_str().as_bytes()).unwrap();
        // SAFETY: path owns a valid NUL-terminated string for this call.
        let result = unsafe { libc::mkfifo(path.as_ptr(), 0o600) };
        assert_eq!(result, 0, "{}", std::io::Error::last_os_error());
    }

    fn assert_refused(
        check: impl FnOnce() -> Result<(), behavior_store::BackendError> + Send + 'static,
    ) {
        let (sender, receiver) = std::sync::mpsc::channel();
        let reader = std::thread::spawn(move || sender.send(check()).unwrap());
        let result = receiver
            .recv_timeout(std::time::Duration::from_secs(5))
            .expect("Journal reader waited for a writer on a nonregular publication");
        reader.join().unwrap();
        assert_eq!(
            result.unwrap_err().to_string(),
            "journal publication is not a regular file"
        );
    }

    let creation = Root::new();
    make_fifo(&creation.0.join("journal-00000000000000000000.json"));
    let path = creation.0.clone();
    assert_refused(move || JournalBackend::open(&path).map(|_| ()));

    let support = Root::new();
    drop(create(&support));
    make_fifo(&support.0.join("operation-damaged.json"));
    let backend = support.backend();
    assert_refused(move || {
        use behavior_store::recovery::RecoveryBackend;
        backend.load_operation("damaged").map(|_| ())
    });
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
    for variant in 0..9 {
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
            3 => {
                raw["context"] = serde_json::json!({"format":"behavior.authorization_context.v2"});
            }
            4 => raw["provenance"]["diagnostics"] = serde_json::json!({"forged":true}),
            5 => raw["provenance"]["program"] = serde_json::json!("{}"),
            6 => {
                raw["provenance"]["program"] =
                    serde_json::json!(behavior_core::serialize::to_wire_json(&common::ledger()))
            }
            7 => raw["provenance"] = serde_json::Value::Null,
            _ => raw["format"] = serde_json::json!("behavior.operation_recovery.v1"),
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

#[test]
fn recovery_keeps_original_diagnostics_when_current_source_locations_change() {
    use behavior_verify::governance::trusted::EvidencePolicyV2;
    fn relocate(value: &mut serde_json::Value) {
        match value {
            serde_json::Value::Object(object) => {
                if object.contains_key("loc") {
                    object.insert(
                        "loc".into(),
                        serde_json::json!({"file":"relocated.beh","line":99}),
                    );
                }
                for child in object.values_mut() {
                    relocate(child);
                }
            }
            serde_json::Value::Array(values) => {
                for child in values {
                    relocate(child);
                }
            }
            _ => {}
        }
    }
    let root = Root::new();
    let mut wire = common::json(&common::fixtures().join("wire/valid/accounts.json"));
    wire["ir_version"] = serde_json::json!("0.8");
    wire["commands"] = serde_json::json!([]);
    wire["reads"] = serde_json::json!([]);
    wire["actions"]
        .as_array_mut()
        .unwrap()
        .retain(|action| action["name"] == "deposit");
    for action in wire["actions"].as_array_mut().unwrap() {
        action["command_effects"] = serde_json::json!([]);
    }
    let original_module = behavior_core::admit(&wire.to_string()).unwrap();
    relocate(&mut wire);
    let relocated = behavior_core::admit(&wire.to_string()).unwrap();
    assert_eq!(
        original_module.behavior_version(),
        relocated.behavior_version()
    );
    assert_ne!(
        behavior_core::serialize::to_wire_json(&original_module),
        behavior_core::serialize::to_wire_json(&relocated)
    );
    let policy = EvidencePolicyV2::from_json(r#"{"format":"behavior.evidence_policy.v2","require":"none","trusted_authorities":[],"execution_policies":[]}"#).unwrap();
    let mut store = Store::create(
        root.backend(),
        &original_module,
        behavior_store::store::genesis_v2_for(&original_module, policy, common::accounts_seed())
            .unwrap(),
    )
    .unwrap();
    let origin = store.current_history().unwrap();
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    let (text, diagnostics, accepted) = {
        let mut session = Session::open(
            &mut store,
            &original_module,
            expected(&origin, &origin, &original_module, &modules, &migrations),
        )
        .unwrap();
        let record = session.prepare(&request(), common::T0, None).unwrap();
        let text = record.to_json_string();
        let diagnostics = record.diagnostics().clone();
        assert!(!diagnostics.is_null());
        (
            text,
            diagnostics,
            session.commit_with_recovery("provenance").unwrap(),
        )
    };
    drop(store);
    let mut store = Store::open(root.backend()).unwrap();
    let modules = BTreeMap::from([(relocated.behavior_version(), relocated.clone())]);
    let mut session = Session::recover(
        &mut store,
        &relocated,
        expected(
            &origin,
            &accepted.history,
            &relocated,
            &modules,
            &migrations,
        ),
        "provenance",
    )
    .unwrap();
    assert_eq!(session.observation().unwrap().to_json_string(), text);
    assert_eq!(session.observation().unwrap().diagnostics(), &diagnostics);
    session.deliver(&mut Vec::new()).unwrap();
    assert_eq!(store.current_history().unwrap(), accepted.history);
}

#[test]
fn legacy_v1_support_keeps_semantic_recovery_without_claiming_original_diagnostics() {
    let root = Root::new();
    let m = common::accounts();
    let mut store = create(&root);
    let origin = store.current_history().unwrap();
    let migrations = BTreeMap::new();
    let modules = BTreeMap::new();
    let (text, accepted) = {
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
        (text, session.commit_with_recovery("legacy").unwrap())
    };
    drop(store);
    let path = root.0.join("operation-legacy.json");
    let mut raw: serde_json::Value =
        serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
    assert_eq!(raw["format"], "behavior.operation_recovery.v2");
    raw["format"] = serde_json::json!("behavior.operation_recovery.v1");
    raw.as_object_mut().unwrap().remove("provenance");
    std::fs::write(path, serde_json::to_vec(&raw).unwrap()).unwrap();
    let mut store = Store::open(root.backend()).unwrap();
    let modules = BTreeMap::from([(m.behavior_version(), m.clone())]);
    let mut session = Session::recover(
        &mut store,
        &m,
        expected(&origin, &accepted.history, &m, &modules, &migrations),
        "legacy",
    )
    .unwrap();
    assert_eq!(session.observation().unwrap().to_json_string(), text);
    assert!(session.confirmed().unwrap().publication.already);
    session.deliver(&mut Vec::new()).unwrap();
    assert_eq!(store.current_history().unwrap(), accepted.history);
    assert!(store.backend().record(2).unwrap().is_none());
}

fn nested_flag_program(
    file: &str,
    profile: behavior_core::semantic::types::SemanticProfile,
) -> behavior_core::semantic::module::Module {
    use behavior_core::builder::{Builder, ScopeSite};
    use behavior_core::wire::{Loc, Role, WField, WParam, WType};
    let loc = Loc {
        file: file.into(),
        line: 1,
    };
    let mut builder = Builder::with_semantic_profile(profile);
    builder
        .declare_entity(
            "Flag",
            vec![WField {
                name: "enabled".into(),
                ty: WType::Bool,
                loc: loc.clone(),
            }],
            loc.clone(),
        )
        .unwrap();
    let params = vec![WParam {
        name: "flag".into(),
        role: Some(Role::State),
        ty: WType::Entity("Flag".into()),
    }];
    builder
        .push_scope(ScopeSite::Action, params.clone(), loc.clone())
        .unwrap();
    let mut condition = builder.field("flag", "enabled", loc.clone()).unwrap();
    for _ in 0..80 {
        condition = builder.op("not", vec![condition], loc.clone()).unwrap();
    }
    let value = builder.field("flag", "enabled", loc.clone()).unwrap();
    builder
        .add_action(
            "retain",
            params,
            vec![(condition, loc.clone())],
            vec![("flag".into(), "enabled".into(), value, loc.clone())],
            vec![],
            vec![],
            loc,
        )
        .unwrap();
    builder.pop_scope();
    builder.finish(None).unwrap()
}

#[test]
fn admitted_deep_builder_program_recovery_uses_exact_known_source() {
    use behavior_core::semantic::types::SemanticProfile;
    for profile in [SemanticProfile::Legacy, SemanticProfile::CommandIntents] {
        for enabled in [true, false] {
            let module = nested_flag_program("original-builder.beh", profile);
            let wire = behavior_core::serialize::to_wire_json(&module);
            assert!(behavior_core::admit(&wire).is_err());
            let root = Root::new();
            let seed = vec![behavior_store::documents::SeedEntity {
                entity: "Flag".into(),
                value: serde_json::json!({"id":"f1","enabled":enabled}),
            }];
            let genesis = match profile {
                SemanticProfile::Legacy => {
                    behavior_store::store::genesis_for(&module, EvidencePolicy::none(), seed)
                }
                SemanticProfile::CommandIntents => {
                    let policy = behavior_verify::governance::trusted::EvidencePolicyV2::from_json(
                        r#"{"format":"behavior.evidence_policy.v2","require":"none","trusted_authorities":[],"execution_policies":[]}"#).unwrap();
                    behavior_store::store::genesis_v2_for(&module, policy, seed).unwrap()
                }
            };
            let mut store = Store::create(root.backend(), &module, genesis).unwrap();
            let origin = store.current_history().unwrap();
            let empty_modules = BTreeMap::new();
            let migrations = BTreeMap::new();
            let requested = RequestedInvocation::decode(
                &serde_json::json!({"format":"behavior.invocation.v1",
                "capability":"retain","bindings":{"flag":{"entity":"Flag","id":"f1"}},
                "input":{},"context":{}})
                .to_string(),
            )
            .unwrap()
            .0
            .unwrap();
            let (original, diagnostics, head) = {
                let mut session = Session::open(
                    &mut store,
                    &module,
                    expected(&origin, &origin, &module, &empty_modules, &migrations),
                )
                .unwrap();
                let observed = session.prepare(&requested, common::T0, None).unwrap();
                assert_eq!(
                    observed.inner_record().unwrap()["result"],
                    if enabled { "ALLOW" } else { "DENY" }
                );
                let text = observed.to_json_string();
                let diagnostics = observed.diagnostics().clone();
                let head = if enabled {
                    session.commit_with_recovery("deep-known").unwrap().history
                } else {
                    session.retain_observation("deep-known").unwrap();
                    assert!(session.confirmed().is_none());
                    origin.clone()
                };
                (text, diagnostics, head)
            };
            let event = store.backend().record(1).unwrap();
            drop(store);
            // Construct a fresh admitted program rather than relying on a
            // process-local pointer, cached flag, or successful wire re-admission.
            let rebuilt = nested_flag_program("original-builder.beh", profile);
            assert_eq!(behavior_core::serialize::to_wire_json(&rebuilt), wire);
            let modules = BTreeMap::from([(rebuilt.behavior_version(), rebuilt.clone())]);
            let mut reopened = Store::open(root.backend()).unwrap();
            // Identical semantic identity is insufficient: the complete retained
            // source must match a supplied admitted object or pass admission.
            let support_path = root.0.join("operation-deep-known.json");
            let support = std::fs::read(&support_path).unwrap();
            let mut changed: serde_json::Value = serde_json::from_slice(&support).unwrap();
            changed["provenance"]["program"] = serde_json::json!(format!("{wire} "));
            std::fs::write(&support_path, serde_json::to_vec(&changed).unwrap()).unwrap();
            assert_eq!(
                Session::recover(
                    &mut reopened,
                    &rebuilt,
                    expected(&origin, &head, &rebuilt, &modules, &migrations),
                    "deep-known",
                )
                .err()
                .unwrap()
                .code(),
                "SESSION_OPERATION_PROVENANCE_INVALID"
            );
            assert_eq!(reopened.current_history().unwrap(), head);
            assert_eq!(reopened.backend().record(1).unwrap(), event);
            std::fs::write(&support_path, &support).unwrap();
            if profile == SemanticProfile::CommandIntents {
                let relocated = nested_flag_program("relocated-builder.beh", profile);
                assert_eq!(relocated.behavior_version(), rebuilt.behavior_version());
                assert_ne!(behavior_core::serialize::to_wire_json(&relocated), wire);
                let relocated_modules =
                    BTreeMap::from([(relocated.behavior_version(), relocated.clone())]);
                assert_eq!(
                    Session::recover(
                        &mut reopened,
                        &relocated,
                        expected(&origin, &head, &relocated, &relocated_modules, &migrations),
                        "deep-known",
                    )
                    .err()
                    .unwrap()
                    .code(),
                    "SESSION_OPERATION_PROVENANCE_INVALID"
                );
                // The exact archived source restores original diagnostics even
                // when the active program has moved to another source location.
                let mut session = Session::recover(
                    &mut reopened,
                    &relocated,
                    expected(&origin, &head, &relocated, &modules, &migrations),
                    "deep-known",
                )
                .unwrap();
                assert_eq!(session.observation().unwrap().to_json_string(), original);
                assert_eq!(session.observation().unwrap().diagnostics(), &diagnostics);
                let mut bytes = Vec::new();
                if enabled {
                    session.deliver(&mut bytes).unwrap();
                } else {
                    session.deliver_observation(&mut bytes).unwrap();
                }
                assert_eq!(bytes, original.as_bytes());
                assert_eq!(session.status(), SessionStatus::Ready);
            }
            {
                let mut session = Session::recover(
                    &mut reopened,
                    &rebuilt,
                    expected(&origin, &head, &rebuilt, &modules, &migrations),
                    "deep-known",
                )
                .unwrap();
                assert_eq!(session.observation().unwrap().to_json_string(), original);
                assert_eq!(session.observation().unwrap().diagnostics(), &diagnostics);
                let mut bytes = Vec::new();
                if enabled {
                    assert!(session.confirmed().unwrap().publication.already);
                    session.deliver(&mut bytes).unwrap();
                } else {
                    assert!(session.confirmed().is_none());
                    session.deliver_observation(&mut bytes).unwrap();
                }
                assert_eq!(bytes, original.as_bytes());
                assert_eq!(session.status(), SessionStatus::Ready);
            }
            assert_eq!(reopened.current_history().unwrap(), head);
            assert_eq!(reopened.backend().record(1).unwrap(), event);
            assert!(
                reopened
                    .backend()
                    .record(head.position + 1)
                    .unwrap()
                    .is_none()
            );
        }
    }
}

#[test]
fn accepted_action_survives_schema_migration_and_restart_with_its_original_observations() {
    use behavior_store::documents::SeedEntity;
    use behavior_store::recovery::RecoveryBackend;
    use serde_json::json;
    let root = Root::new();
    let module = |name: &str| {
        behavior_core::admit(&common::read(
            &common::fixtures()
                .join("migration/modules")
                .join(format!("{name}.json")),
        ))
        .unwrap()
    };
    let source = module("cultures_v1");
    let target = module("cultures_v2");
    assert_ne!(
        behavior_core::schema(&source).hash,
        behavior_core::schema(&target).hash
    );
    let migration = behavior_core::migration::admit_migration(
        &source,
        &target,
        &common::read(&common::fixtures().join("migration/valid/cultures_v1_to_v2.json")),
    )
    .unwrap();
    let seed = vec![
        SeedEntity {
            entity: "Customer".into(),
            value: json!({"id":"c1","name":"Ada","email":"a@x"}),
        },
        SeedEntity {
            entity: "Culture".into(),
            value: json!({"id":"k1","medium":"WPM","status":"ACTIVE","ph":7,
                "legacy_code":"L1","price":"1.50","fee":"0.1235"}),
        },
    ];
    let mut store = Store::create(
        root.backend(),
        &source,
        behavior_store::store::genesis_for(&source, EvidencePolicy::none(), seed),
    )
    .unwrap();
    let origin = store.current_history().unwrap();
    let empty_modules = BTreeMap::new();
    let empty_migrations = BTreeMap::new();
    let (requested, problems) = RequestedInvocation::decode(
        &json!({"format":"behavior.invocation.v1","capability":"kill",
            "bindings":{"culture":{"entity":"Culture","id":"k1"}},
            "input":{},"context":{}})
        .to_string(),
    )
    .unwrap();
    assert!(problems.is_empty());
    let (original, diagnostics, accepted) = {
        let mut session = Session::open(
            &mut store,
            &source,
            expected(&origin, &origin, &source, &empty_modules, &empty_migrations),
        )
        .unwrap();
        let record = session
            .prepare(&requested.unwrap(), common::T0, None)
            .unwrap();
        let original = record.to_json_string();
        let diagnostics = record.diagnostics().clone();
        let accepted = session
            .commit_with_recovery("before-schema-change")
            .unwrap();
        (original, diagnostics, accepted)
    };
    let original_event = store.backend().record(1).unwrap().unwrap();
    let original_support = store
        .backend()
        .load_operation("before-schema-change")
        .unwrap()
        .unwrap();
    let original_snapshot =
        serde_json::to_value(store.export_seed_at(&source, &accepted.history).unwrap()).unwrap();
    store
        .migrate(&migration, &source, &target, "2026-10-02T10:00:00Z", None)
        .unwrap();
    let head = store.current_history().unwrap();
    assert_eq!(head.position, 2);
    let current_snapshot =
        serde_json::to_value(store.export_seed_at(&target, &head).unwrap()).unwrap();
    let migration_event = store.backend().record(2).unwrap().unwrap();
    drop(store);

    let mut store = Store::open(root.backend()).unwrap();
    let modules = BTreeMap::from([(source.behavior_version(), source.clone())]);
    let migrations = BTreeMap::from([(
        migration.hash().to_string(),
        (migration, source.clone(), target.clone()),
    )]);
    // Retained bytes do not replace either the archived program or the complete prefix.
    assert_eq!(
        Session::recover(
            &mut store,
            &target,
            expected(&origin, &head, &source, &empty_modules, &migrations),
            "before-schema-change",
        )
        .err()
        .unwrap()
        .code(),
        "SESSION_PROGRAM_MISSING"
    );
    assert_eq!(
        Session::recover(
            &mut store,
            &target,
            expected(&origin, &head, &source, &modules, &empty_migrations),
            "before-schema-change",
        )
        .err()
        .unwrap()
        .code(),
        "SESSION_PREFIX_INVALID"
    );
    {
        let mut session = Session::recover(
            &mut store,
            &target,
            expected(&origin, &head, &source, &modules, &migrations),
            "before-schema-change",
        )
        .unwrap();
        assert_eq!(session.observation().unwrap().to_json_string(), original);
        assert_eq!(session.observation().unwrap().diagnostics(), &diagnostics);
        let confirmed = session.confirmed().unwrap();
        assert!(confirmed.publication.already);
        assert_eq!(confirmed.history, accepted.history);
        assert_eq!(
            confirmed.publication.record_id,
            accepted.publication.record_id
        );
        assert!(!confirmed.continuation_current);
        let mut delivered = Vec::new();
        session.deliver(&mut delivered).unwrap();
        assert_eq!(delivered, original.as_bytes());
        assert_eq!(session.status(), SessionStatus::Quarantined);
    }
    assert_eq!(store.current_history().unwrap(), head);
    assert_eq!(store.history_at(0).unwrap(), origin);
    assert_eq!(store.history_at(1).unwrap(), accepted.history);
    assert_eq!(store.backend().record(1).unwrap().unwrap(), original_event);
    assert_eq!(store.backend().record(2).unwrap().unwrap(), migration_event);
    assert!(store.backend().record(3).unwrap().is_none());
    assert_eq!(
        store
            .backend()
            .load_operation("before-schema-change")
            .unwrap()
            .unwrap(),
        original_support
    );
    assert_eq!(
        serde_json::to_value(store.export_seed_at(&source, &accepted.history).unwrap()).unwrap(),
        original_snapshot
    );
    assert_eq!(
        serde_json::to_value(store.export_seed_at(&target, &head).unwrap()).unwrap(),
        current_snapshot
    );
    let session = Session::open(
        &mut store,
        &target,
        expected(&origin, &head, &source, &modules, &migrations),
    )
    .unwrap();
    assert_eq!(session.status(), SessionStatus::Ready);
    assert_eq!(session.history(), &head);
}

#[test]
fn noncommitting_observation_envelopes_recover_without_claiming_acceptance() {
    use behavior_store::recovery::{RecoveryBackend, RecoveryRecord};
    use behavior_store::store::session::Session;
    use std::collections::BTreeMap;
    let root = Root::new();
    let dir = common::fixtures().join("invocation");
    let module = behavior_core::admit(&common::read(&dir.join("modules/ledger.json"))).unwrap();
    let snapshot = common::json(&dir.join("snapshots/s1.json"));
    let seed = snapshot["entities"]
        .as_array()
        .unwrap()
        .iter()
        .map(|value| behavior_store::documents::SeedEntity {
            entity: value["entity"].as_str().unwrap().into(),
            value: value["value"].clone(),
        })
        .collect();
    let mut store = Store::create(
        root.backend(),
        &module,
        behavior_store::store::genesis_for(&module, EvidencePolicy::none(), seed),
    )
    .unwrap();
    let origin = store.current_history().unwrap();
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    let mut reads = 0;
    let mut refusals = 0;
    for (index, path) in common::files(&dir.join("invocations"), ".json")
        .iter()
        .enumerate()
    {
        let requested = behavior_core::invocation::RequestedInvocation::decode(&common::read(path))
            .unwrap()
            .0
            .unwrap();
        let original = store
            .invoke(&module, &requested, common::T0, None, None)
            .unwrap();
        if original.bundle.is_some() {
            continue;
        }
        if original.record.as_json()["kind"] == "read" {
            reads += 1;
        }
        if original.record.outcome_kind() == "pre_evaluation_refusal" {
            refusals += 1;
        }
        let id = format!("observation-{index}");
        let envelope = serde_json::json!({
            "format":"behavior.operation_recovery.v3", "operation_id":id,
            "parent":origin, "observation":original.record.to_json_string(), "context":null,
            "provenance":{"program":behavior_core::serialize::to_wire_json(&module),
                "diagnostics":original.record.diagnostics()}
        });
        let record: RecoveryRecord = serde_json::from_value(envelope).unwrap();
        store.backend().save_operation(&id, &record).unwrap();
        let session = Session::recover(
            &mut store,
            &module,
            expected(&origin, &origin, &module, &modules, &migrations),
            &id,
        )
        .unwrap();
        assert_eq!(format!("{:?}", session.status()), "ObservationUndelivered");
        assert!(session.confirmed().is_none());
        assert_eq!(
            session.observation().unwrap().to_json_string(),
            original.record.to_json_string()
        );
        assert_eq!(
            session.observation().unwrap().diagnostics(),
            original.record.diagnostics()
        );
    }
    assert!(reads >= 4, "read corpus did not run: {reads}");
    assert!(refusals >= 2, "refusal corpus did not run: {refusals}");
    assert_eq!(store.current_history().unwrap(), origin);
    assert!(store.backend().record(1).unwrap().is_none());
}

#[test]
fn noncommitting_recovery_rejects_mixed_authority_and_altered_envelopes() {
    use serde_json::json;
    let root = Root::new();
    let m = common::accounts();
    let mut store = create(&root);
    let origin = store.current_history().unwrap();
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    let mut raw = request().as_json();
    raw["bindings"]["account"]["id"] = json!("missing");
    let missing = RequestedInvocation::decode(&raw.to_string())
        .unwrap()
        .0
        .unwrap();
    {
        let mut session = Session::open(
            &mut store,
            &m,
            expected(&origin, &origin, &m, &modules, &migrations),
        )
        .unwrap();
        session.prepare(&missing, common::T0, None).unwrap();
        session.retain_observation("untrusted-observation").unwrap();
    }
    let path = root.0.join("operation-untrusted-observation.json");
    let original = std::fs::read(&path).unwrap();
    let base: serde_json::Value = serde_json::from_slice(&original).unwrap();
    assert!(base.get("bundle").is_none());
    assert_eq!(base["format"], "behavior.operation_recovery.v3");
    let allowed = store
        .invoke(&m, &request(), common::T0, None, None)
        .unwrap();
    let allowed_bundle = serde_json::to_value(allowed.bundle.unwrap()).unwrap();
    for case in 0..9 {
        let mut changed = base.clone();
        match case {
            0 => changed["bundle"] = allowed_bundle.clone(),
            1 => changed["context"] = json!({}),
            2 => {
                changed.as_object_mut().unwrap().remove("provenance");
            }
            3 => changed["format"] = json!("behavior.operation_recovery.v2"),
            4 => changed["parent"]["record"] = json!(format!("sha256:{}", "1".repeat(64))),
            5 => changed["operation_id"] = json!("foreign-id"),
            6 => changed["observation"] = json!(allowed.record.to_json_string()),
            7 => changed["provenance"]["diagnostics"] = json!({"forged":true}),
            _ => changed["parent"]["position"] = json!(1),
        }
        std::fs::write(&path, serde_json::to_vec(&changed).unwrap()).unwrap();
        assert!(
            Session::recover(
                &mut store,
                &m,
                expected(&origin, &origin, &m, &modules, &migrations),
                "untrusted-observation"
            )
            .is_err(),
            "case {case}"
        );
        assert_eq!(store.current_history().unwrap(), origin);
        assert!(store.backend().record(1).unwrap().is_none());
    }
    std::fs::write(&path, original).unwrap();
    let mut session = Session::recover(
        &mut store,
        &m,
        expected(&origin, &origin, &m, &modules, &migrations),
        "untrusted-observation",
    )
    .unwrap();
    assert!(session.confirmed().is_none());
    session.deliver_observation(&mut Vec::new()).unwrap();
}

#[test]
fn noncommitting_original_survives_real_schema_migration_and_restart() {
    use behavior_store::documents::SeedEntity;
    use behavior_store::recovery::RecoveryBackend;
    use serde_json::json;
    let root = Root::new();
    let module = |name: &str| {
        behavior_core::admit(&common::read(
            &common::fixtures()
                .join("migration/modules")
                .join(format!("{name}.json")),
        ))
        .unwrap()
    };
    let source = module("cultures_v1");
    let target = module("cultures_v2");
    let migration = behavior_core::migration::admit_migration(
        &source,
        &target,
        &common::read(&common::fixtures().join("migration/valid/cultures_v1_to_v2.json")),
    )
    .unwrap();
    let seed = vec![
        SeedEntity {
            entity: "Customer".into(),
            value: json!({"id":"c1","name":"Ada","email":"a@x"}),
        },
        SeedEntity {
            entity: "Culture".into(),
            value: json!({"id":"k1","medium":"WPM","status":"ACTIVE","ph":7,
            "legacy_code":"L1","price":"1.50","fee":"0.1235"}),
        },
    ];
    let mut store = Store::create(
        root.backend(),
        &source,
        behavior_store::store::genesis_for(&source, EvidencePolicy::none(), seed),
    )
    .unwrap();
    let origin = store.current_history().unwrap();
    let empty_modules = BTreeMap::new();
    let empty_migrations = BTreeMap::new();
    let requested = RequestedInvocation::decode(
        &json!({"format":"behavior.invocation.v1","capability":"kill",
        "bindings":{"culture":{"entity":"Culture","id":"missing"}},"input":{},"context":{}})
        .to_string(),
    )
    .unwrap()
    .0
    .unwrap();
    let (original, diagnostics) = {
        let mut session = Session::open(
            &mut store,
            &source,
            expected(&origin, &origin, &source, &empty_modules, &empty_migrations),
        )
        .unwrap();
        let observed = session.prepare(&requested, common::T0, None).unwrap();
        assert_eq!(observed.refusal_stage(), Some("BINDING"));
        let result = (observed.to_json_string(), observed.diagnostics().clone());
        session
            .retain_observation("noncommit-before-migration")
            .unwrap();
        assert!(session.confirmed().is_none());
        result
    };
    assert!(store.backend().record(1).unwrap().is_none());
    let support = store
        .backend()
        .load_operation("noncommit-before-migration")
        .unwrap()
        .unwrap();
    let old_snapshot =
        serde_json::to_value(store.export_seed_at(&source, &origin).unwrap()).unwrap();
    store
        .migrate(&migration, &source, &target, "2026-10-02T10:00:00Z", None)
        .unwrap();
    let head = store.current_history().unwrap();
    assert_eq!(head.position, 1);
    let event = store.backend().record(1).unwrap().unwrap();
    drop(store);
    let mut store = Store::open(root.backend()).unwrap();
    let modules = BTreeMap::from([(source.behavior_version(), source.clone())]);
    let migrations = BTreeMap::from([(
        migration.hash().to_string(),
        (migration, source.clone(), target.clone()),
    )]);
    assert_eq!(
        Session::recover(
            &mut store,
            &target,
            expected(&origin, &head, &source, &empty_modules, &migrations),
            "noncommit-before-migration"
        )
        .err()
        .unwrap()
        .code(),
        "SESSION_PROGRAM_MISSING"
    );
    assert_eq!(
        Session::recover(
            &mut store,
            &target,
            expected(&origin, &head, &source, &modules, &empty_migrations),
            "noncommit-before-migration"
        )
        .err()
        .unwrap()
        .code(),
        "SESSION_PREFIX_INVALID"
    );
    {
        let mut session = Session::recover(
            &mut store,
            &target,
            expected(&origin, &head, &source, &modules, &migrations),
            "noncommit-before-migration",
        )
        .unwrap();
        assert_eq!(session.status(), SessionStatus::ObservationUndelivered);
        assert!(session.confirmed().is_none());
        assert_eq!(session.observation().unwrap().to_json_string(), original);
        assert_eq!(session.observation().unwrap().diagnostics(), &diagnostics);
        let mut delivered = Vec::new();
        session.deliver_observation(&mut delivered).unwrap();
        assert_eq!(delivered, original.as_bytes());
        assert_eq!(session.status(), SessionStatus::Ready);
        assert_eq!(session.history(), &head);
        let current = session.prepare(&requested, common::T0, None).unwrap();
        assert_eq!(
            current.as_json()["data_version"],
            behavior_store::documents::data_version(&head.store, &head.state_ref())
        );
    }
    assert_eq!(store.current_history().unwrap(), head);
    assert_eq!(store.backend().record(1).unwrap().unwrap(), event);
    assert!(store.backend().record(2).unwrap().is_none());
    assert_eq!(
        serde_json::to_value(store.export_seed_at(&source, &origin).unwrap()).unwrap(),
        old_snapshot
    );
    assert_eq!(
        store
            .backend()
            .load_operation("noncommit-before-migration")
            .unwrap()
            .unwrap(),
        support
    );
}

#[test]
fn raw_intent_session_preserves_original_response_across_restart() {
    let dir = common::fixtures().join("invocation");
    let module = behavior_core::admit(&common::read(&dir.join("modules/ledger.json"))).unwrap();
    let snapshot = common::json(&dir.join("snapshots/s1.json"));
    let mut allowed = 0;
    let mut noncommitting = 0;
    for (path, context) in common::files(&dir.join("intents"), ".json")
        .into_iter()
        .flat_map(|path| {
            [
                serde_json::json!({}),
                serde_json::json!({"actor":"session-original"}),
            ]
            .map(|context| (path.clone(), context))
        })
    {
        let root = Root::new();
        let seed = snapshot["entities"]
            .as_array()
            .unwrap()
            .iter()
            .map(|value| behavior_store::documents::SeedEntity {
                entity: value["entity"].as_str().unwrap().into(),
                value: value["value"].clone(),
            })
            .collect();
        let mut store = Store::create(
            root.backend(),
            &module,
            behavior_store::store::genesis_for(&module, EvidencePolicy::none(), seed),
        )
        .unwrap();
        let origin = store.current_history().unwrap();
        let text = common::read(&path);
        let original = store
            .invoke_intent(&module, &text, &context, common::T0, None)
            .unwrap();
        let is_action = original.bundle.is_some();
        let modules = BTreeMap::new();
        let migrations = BTreeMap::new();
        let head = {
            let mut session = Session::open(
                &mut store,
                &module,
                expected(&origin, &origin, &module, &modules, &migrations),
            )
            .unwrap();
            let observed = session.prepare_intent(&text, &context, common::T0).unwrap();
            assert_eq!(
                observed.to_json_string(),
                original.record.to_json_string(),
                "{}",
                path.display()
            );
            assert_eq!(observed.diagnostics(), original.record.diagnostics());
            if is_action {
                allowed += 1;
                assert!(session.prepare_intent(&text, &context, common::T0).is_err());
                session.commit_with_recovery("raw-intent").unwrap().history
            } else {
                noncommitting += 1;
                session.retain_observation("raw-intent").unwrap();
                assert!(session.prepare_intent(&text, &context, common::T0).is_err());
                assert!(session.confirmed().is_none());
                origin.clone()
            }
        };
        let event = store.backend().record(1).unwrap();
        drop(store);
        let modules = BTreeMap::from([(module.behavior_version(), module.clone())]);
        let mut reopened = Store::open(root.backend()).unwrap();
        {
            let mut recovered = Session::recover(
                &mut reopened,
                &module,
                expected(&origin, &head, &module, &modules, &migrations),
                "raw-intent",
            )
            .unwrap();
            assert_eq!(
                recovered.observation().unwrap().diagnostics(),
                original.record.diagnostics()
            );
            let mut bytes = Vec::new();
            if is_action {
                recovered.deliver(&mut bytes).unwrap();
            } else {
                recovered.deliver_observation(&mut bytes).unwrap();
            }
            assert_eq!(bytes, original.record.to_json_string().as_bytes());
            assert_eq!(recovered.status(), SessionStatus::Ready);
            assert!(
                recovered
                    .prepare_intent("bad JSON", &context, common::T0)
                    .is_err()
            );
            assert_eq!(recovered.status(), SessionStatus::Quarantined);
        }
        assert_eq!(reopened.current_history().unwrap(), head);
        assert_eq!(reopened.backend().record(1).unwrap(), event);
        assert!(
            reopened
                .backend()
                .record(head.position + 1)
                .unwrap()
                .is_none()
        );
    }
    assert!(allowed > 0);
    assert!(noncommitting > 0);
}

#[test]
fn journal_rejects_a_transition_that_its_typed_reader_cannot_reproduce() {
    let root = Root::new();
    let module = common::accounts();
    let policy = behavior_verify::governance::trusted::EvidencePolicyV2::from_json(&common::read(
        &common::fixtures().join("governance-v2/evidence-policy-none.json"),
    ))
    .unwrap();
    let genesis =
        behavior_store::store::genesis_v2_for(&module, policy, common::accounts_seed()).unwrap();
    let mut reference = Store::create(
        behavior_store::InMemoryBackend::new(),
        &module,
        genesis.clone(),
    )
    .unwrap();
    let bundle = common::act(
        &reference,
        "deposit",
        &[("account", "a1")],
        serde_json::json!({"amount":"1.00"}),
    )
    .bundle
    .unwrap();
    reference
        .commit(&module, &bundle.evaluated_state, &bundle)
        .unwrap();
    let original = reference.backend().record(1).unwrap().unwrap();
    let accepted_head = reference.backend().head().unwrap().unwrap();

    let mut nonrepresentable = original.clone();
    let carried = nonrepresentable.bundle.as_mut().unwrap();
    carried.authorization_context = Some(serde_json::Value::Null);
    nonrepresentable.bundle_hash = carried.hash().unwrap();
    let mut head = accepted_head.clone();
    head.last_record = nonrepresentable.hash().unwrap();

    let parent = Store::create(root.backend(), &module, genesis)
        .unwrap()
        .current_history()
        .unwrap();
    let mut backend = root.backend();
    let failure = backend.commit(
        &parent.record,
        &nonrepresentable.new_versions,
        &[],
        &nonrepresentable.ref_changes,
        &nonrepresentable,
        &head,
    );
    if failure.is_ok() {
        let reopened = JournalBackend::open(&root.0);
        panic!(
            "Journal acknowledged a typed transition with an unreadable identity: {}",
            reopened.err().unwrap()
        );
    }

    assert_eq!(backend.head().unwrap().unwrap().last_record, parent.record);
    assert!(backend.record(1).unwrap().is_none());
    assert!(!root.0.join("journal-00000000000000000001.json").exists());
    assert_eq!(
        backend
            .commit(
                &parent.record,
                &original.new_versions,
                &[],
                &original.ref_changes,
                &original,
                &accepted_head,
            )
            .unwrap(),
        behavior_store::CasOutcome::Applied
    );
    drop(backend);
    let reopened = root.backend();
    assert_eq!(reopened.record(1).unwrap().as_ref(), Some(&original));
    assert_eq!(reopened.head().unwrap().as_ref(), Some(&accepted_head));
}

#[test]
fn session_refuses_nonroundtrippable_recovery_support_without_reserving_id() {
    use behavior_store::documents::Evidence;
    use behavior_store::recovery::RecoveryBackend;
    use serde_json::Value;

    let root = Root::new();
    let module = common::accounts();
    let mut store = create(&root);
    let origin = store.current_history().unwrap();
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    let operation = "unpublished";
    {
        let mut session = Session::open(
            &mut store,
            &module,
            expected(&origin, &origin, &module, &modules, &migrations),
        )
        .unwrap();
        let evidence = Evidence {
            authorization: Value::Null,
            execution_policy: Some(Value::Null),
            attestation: None,
            waivers: Vec::new(),
        };
        session
            .prepare(&request(), common::T0, Some(evidence))
            .unwrap();
        assert!(session.commit_with_recovery(operation).is_err());
    }
    drop(store);

    let mut store = Store::open(root.backend()).unwrap();
    assert_eq!(store.current_history().unwrap(), origin);
    assert!(
        store.backend().load_operation(operation).unwrap().is_none(),
        "the failed commit retained support whose typed value changed on reopening"
    );
    let (original, accepted) = {
        let mut session = Session::open(
            &mut store,
            &module,
            expected(&origin, &origin, &module, &modules, &migrations),
        )
        .unwrap();
        let original = session
            .prepare(&request(), common::T0, None)
            .unwrap()
            .to_json_string();
        let accepted = session.commit_with_recovery(operation).unwrap();
        (original, accepted)
    };
    drop(store);
    let mut store = Store::open(root.backend()).unwrap();
    let modules = BTreeMap::from([(module.behavior_version(), module.clone())]);
    let mut session = Session::recover(
        &mut store,
        &module,
        expected(&origin, &accepted.history, &module, &modules, &migrations),
        operation,
    )
    .unwrap();
    let mut delivery = Vec::new();
    session.deliver(&mut delivery).unwrap();
    assert_eq!(delivery, original.as_bytes());
    assert_eq!(session.history(), &accepted.history);
    drop(session);
    assert!(store.backend().record(2).unwrap().is_none());
}
