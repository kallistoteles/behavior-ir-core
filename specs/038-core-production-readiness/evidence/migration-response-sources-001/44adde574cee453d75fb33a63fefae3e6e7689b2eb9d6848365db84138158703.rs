#![cfg(target_os = "linux")]
#![allow(clippy::unwrap_used, clippy::expect_used)]
//! The original migration response crosses the same checked Session and Journal boundaries.
mod common;
use behavior_core::migration::{Migration, SourceEntity};
use behavior_core::semantic::module::Module;
use behavior_store::documents::{EvidencePolicy, HistoryRef};
use behavior_store::journal::JournalBackend;
use behavior_store::replay::Migrations;
use behavior_store::store::session::{Establishment, MigrationSession, Session, SessionStatus};
use behavior_store::{Backend, Store};
use serde_json::{Value, json};
use std::collections::BTreeMap;
use std::os::unix::fs::DirBuilderExt;
use std::sync::atomic::{AtomicU64, Ordering};
static NEXT: AtomicU64 = AtomicU64::new(0);
struct Root(std::path::PathBuf);
impl Root {
    fn new() -> Self {
        let path = std::env::temp_dir().join(format!(
            "core038-migration-response-{}-{}",
            std::process::id(),
            NEXT.fetch_add(1, Ordering::Relaxed)
        ));
        std::fs::DirBuilder::new()
            .mode(0o700)
            .create(&path)
            .unwrap();
        Self(path)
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
fn fixture(refused: bool) -> (Module, Module, Migration, Value, String) {
    let source = common::accounts();
    let mut wire = common::json(&common::fixtures().join("wire/valid/accounts.json"));
    let loc = json!({"file":"migration-response.beh", "line":1});
    wire["entities"]
        .as_array_mut()
        .unwrap()
        .push(json!({"name":"NewEmptyType", "fields":[], "loc":loc}));
    let target = behavior_core::admit(&wire.to_string()).unwrap();
    let requirements = if refused {
        json!([{"name":"deliberate_refusal", "body":{"op":"lit", "type":{"t":"bool"}, "value":false, "loc":loc}, "loc":loc}])
    } else {
        json!([])
    };
    let migration = behavior_core::migration::admit_migration(&source, &target, &json!({"migration_ir":"0.1", "name":"response_test", "source":behavior_core::schema(&source).hash, "target":behavior_core::schema(&target).hash, "constants":[], "requirements":requirements, "transforms":[], "retire":[]}).to_string()).unwrap();
    let entities = common::accounts_seed()
        .into_iter()
        .map(|e| SourceEntity {
            entity: e.entity,
            value: e.value,
        })
        .collect::<Vec<_>>();
    let outcome =
        behavior_core::migration::apply_migration(&migration, &source, &target, &entities);
    assert_eq!(outcome.is_err(), refused);
    let expected = behavior_core::migration::outcome_json(&outcome);
    let bytes = format!(
        "{}\n",
        behavior_core::canonical::to_canonical_string(&expected).unwrap()
    );
    (source, target, migration, expected, bytes)
}
fn create(root: &Root, source: &Module, trusted: bool) -> Store<JournalBackend> {
    let genesis = if trusted {
        let policy = behavior_verify::governance::trusted::EvidencePolicyV2::from_json(
            include_str!("../../../tests/fixtures/governance-v2/evidence-policy-none.json"),
        )
        .unwrap();
        behavior_store::store::genesis_v2_for(source, policy, common::accounts_seed()).unwrap()
    } else {
        behavior_store::store::genesis_for(source, EvidencePolicy::none(), common::accounts_seed())
    };
    Store::create(root.backend(), source, genesis).unwrap()
}
fn establishment<'a>(
    origin: &'a HistoryRef,
    head: &'a HistoryRef,
    source: &'a Module,
    modules: &'a BTreeMap<String, Module>,
    migrations: &'a Migrations,
) -> Establishment<'a> {
    Establishment {
        expected_origin: origin,
        expected_head: head,
        origin_program: source,
        historical_modules: modules,
        migrations,
        legacy_migration_evidence: None,
    }
}
#[test]
fn accepted_migration_retains_recovers_and_delivers_the_exact_original_core_response() {
    for trusted in [false, true] {
        let (source, target, migration, expected, text) = fixture(false);
        let root = Root::new();
        let mut store = create(&root, &source, trusted);
        let origin = store.current_history().unwrap();
        let modules = BTreeMap::from([
            (source.behavior_version(), source.clone()),
            (target.behavior_version(), target.clone()),
        ]);
        let migrations = Migrations::from([(
            migration.hash(),
            (migration.clone(), source.clone(), target.clone()),
        )]);
        let session = Session::open(
            &mut store,
            &source,
            establishment(&origin, &origin, &source, &modules, &migrations),
        )
        .unwrap();
        let mut operation = session
            .prepare_migration(&target, &migration, common::T0)
            .unwrap();
        assert_eq!(operation.observation(), &expected);
        assert_eq!(operation.observation_text(), text);
        assert_eq!(operation.status(), SessionStatus::Prepared);
        assert!(root.backend().record(1).unwrap().is_none());
        let accepted = operation
            .commit_with_recovery("original-migration")
            .unwrap();
        assert_eq!(accepted.history.position, 1);
        assert_eq!(operation.status(), SessionStatus::CommittedUndelivered);
        drop(operation);
        drop(store);
        let mut reopened = Store::open(root.backend()).unwrap();
        let head = reopened.current_history().unwrap();
        let mut recovered = MigrationSession::recover(
            &mut reopened,
            &target,
            establishment(&origin, &head, &source, &modules, &migrations),
            "original-migration",
        )
        .unwrap();
        assert_eq!(recovered.observation(), &expected);
        assert_eq!(recovered.observation_text(), text);
        assert_eq!(recovered.confirmed().unwrap().history, accepted.history);
        assert!(recovered.confirmed().unwrap().publication.already);
        let mut output = Vec::new();
        assert_eq!(
            recovered.deliver(&mut output).unwrap().history,
            accepted.history
        );
        assert_eq!(output, text.as_bytes());
        assert_eq!(recovered.status(), SessionStatus::Ready);
        let next = recovered.into_session(&target).unwrap();
        assert_eq!(next.history(), &head);
        drop(next);
        assert_eq!(reopened.current_history().unwrap(), head);
        assert!(reopened.backend().record(2).unwrap().is_none());
    }
}
#[test]
fn refused_migration_recovers_its_complete_response_without_an_event_or_receipt() {
    for trusted in [false, true] {
        let (source, target, migration, expected, text) = fixture(true);
        assert_eq!(expected["result"], "MIGRATION_REQUIREMENT_FAILED");
        let root = Root::new();
        let mut store = create(&root, &source, trusted);
        let origin = store.current_history().unwrap();
        let modules = BTreeMap::from([
            (source.behavior_version(), source.clone()),
            (target.behavior_version(), target.clone()),
        ]);
        let migrations = Migrations::from([(
            migration.hash(),
            (migration.clone(), source.clone(), target.clone()),
        )]);
        let session = Session::open(
            &mut store,
            &source,
            establishment(&origin, &origin, &source, &modules, &migrations),
        )
        .unwrap();
        let mut operation = session
            .prepare_migration(&target, &migration, common::T0)
            .unwrap();
        assert_eq!(operation.observation(), &expected);
        assert!(operation.confirmed().is_none());
        assert!(operation.commit_with_recovery("not-a-commit").is_err());
        operation.retain_observation("original-refusal").unwrap();
        assert_eq!(operation.status(), SessionStatus::ObservationUndelivered);
        drop(operation);
        drop(store);
        let mut reopened = Store::open(root.backend()).unwrap();
        let mut recovered = MigrationSession::recover(
            &mut reopened,
            &source,
            establishment(&origin, &origin, &source, &modules, &migrations),
            "original-refusal",
        )
        .unwrap();
        assert_eq!(recovered.observation(), &expected);
        assert_eq!(recovered.observation_text(), text);
        assert!(recovered.confirmed().is_none());
        let mut output = Vec::new();
        recovered.deliver_observation(&mut output).unwrap();
        assert_eq!(output, text.as_bytes());
        let next = recovered.into_session(&source).unwrap();
        assert_eq!(next.history(), &origin);
        drop(next);
        assert_eq!(reopened.current_history().unwrap(), origin);
        assert!(reopened.backend().record(1).unwrap().is_none());
    }
}

#[test]
fn altered_original_migration_support_cannot_relabel_time_or_source_metadata() {
    let mut incorrectly_accepted = Vec::new();
    for trusted in [false, true] {
        for field in ["commit_time", "source_program"] {
            let (source, target, migration, _, _) = fixture(true);
            let root = Root::new();
            let mut store = create(&root, &source, trusted);
            let origin = store.current_history().unwrap();
            let modules = BTreeMap::from([
                (source.behavior_version(), source.clone()),
                (target.behavior_version(), target.clone()),
            ]);
            let migrations = Migrations::from([(
                migration.hash(),
                (migration.clone(), source.clone(), target.clone()),
            )]);
            let session = Session::open(
                &mut store,
                &source,
                establishment(&origin, &origin, &source, &modules, &migrations),
            )
            .unwrap();
            let mut operation = session
                .prepare_migration(&target, &migration, common::T0)
                .unwrap();
            operation.retain_observation("damaged-original").unwrap();
            drop(operation);
            drop(store);
            let path = root.0.join("operation-damaged-original.json");
            let mut raw: Value = serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
            if field == "commit_time" {
                assert_ne!(raw[field], "2026-10-02T10:00:01Z");
                raw[field] = json!("2026-10-02T10:00:01Z");
            } else {
                let mut wire: Value = serde_json::from_str(raw[field].as_str().unwrap()).unwrap();
                wire["entities"][0]["loc"]["file"] = json!("relocated-migration-source.beh");
                let changed = wire.to_string();
                assert_ne!(raw[field].as_str().unwrap(), changed);
                assert_eq!(
                    behavior_core::admit(&changed).unwrap().behavior_version(),
                    source.behavior_version()
                );
                raw[field] = json!(changed);
            }
            // Deliberate damage to an owned fixture: every claimed operation
            // remains semantically a valid refusal, but it is no longer original.
            std::fs::write(&path, raw.to_string()).unwrap();
            let mut reopened = Store::open(root.backend()).unwrap();
            if MigrationSession::recover(
                &mut reopened,
                &source,
                establishment(&origin, &origin, &source, &modules, &migrations),
                "damaged-original",
            )
            .is_ok()
            {
                incorrectly_accepted.push(format!("trusted={trusted}, field={field}"));
            }
            assert!(reopened.backend().record(1).unwrap().is_none());
        }
    }
    assert!(
        incorrectly_accepted.is_empty(),
        "altered original support accepted: {incorrectly_accepted:?}"
    );
}

#[derive(Default)]
struct Faults {
    support: std::cell::Cell<Option<bool>>,
    commit: std::cell::Cell<Option<bool>>,
}
struct Faulted {
    inner: JournalBackend,
    faults: std::rc::Rc<Faults>,
}
macro_rules! reads {
    ($(fn $name:ident(&self $(,$arg:ident:$ty:ty)*) -> $ret:ty;)*) => { $(
        fn $name(&self $(,$arg:$ty)*) -> $ret { self.inner.$name($($arg),*) }
    )* };
}
impl Backend for Faulted {
    reads! {
        fn genesis(&self)->Result<Option<behavior_store::documents::Genesis>,behavior_store::BackendError>;
        fn head(&self)->Result<Option<behavior_store::documents::Head>,behavior_store::BackendError>;
        fn version_at(&self,k:&behavior_store::documents::EntityKey,p:u64)->Result<Option<behavior_store::documents::EntityVersion>,behavior_store::BackendError>;
        fn version(&self,k:&behavior_store::documents::EntityKey,r:u64)->Result<Option<behavior_store::documents::EntityVersion>,behavior_store::BackendError>;
        fn record(&self,p:u64)->Result<Option<behavior_store::documents::TransitionRecord>,behavior_store::BackendError>;
        fn removed_at(&self,k:&behavior_store::documents::EntityKey)->Result<Option<u64>,behavior_store::BackendError>;
        fn incoming_at(&self,k:&behavior_store::documents::EntityKey,p:u64)->Result<Vec<behavior_store::RefEdge>,behavior_store::BackendError>;
        fn keys_at(&self,t:&str,p:u64)->Result<Vec<behavior_store::documents::EntityKey>,behavior_store::BackendError>;
        fn keys_by_field_at(&self,t:&str,f:&str,v:&Value,p:u64)->Result<Option<Vec<behavior_store::documents::EntityKey>>,behavior_store::BackendError>;
    }
    fn create(
        &mut self,
        g: &behavior_store::documents::Genesis,
        h: &behavior_store::documents::Head,
        s: &[behavior_store::documents::EntityVersion],
        r: &[behavior_store::documents::RefChange],
    ) -> Result<(), behavior_store::BackendError> {
        self.inner.create(g, h, s, r)
    }
    fn commit(
        &mut self,
        e: &str,
        v: &[behavior_store::documents::EntityVersion],
        r: &[behavior_store::documents::EntityKey],
        c: &[behavior_store::documents::RefChange],
        t: &behavior_store::documents::TransitionRecord,
        h: &behavior_store::documents::Head,
    ) -> Result<behavior_store::CasOutcome, behavior_store::BackendError> {
        let fault = self.faults.commit.take();
        if fault == Some(false) {
            return Err(behavior_store::BackendError(
                "before migration publication".into(),
            ));
        }
        let result = self.inner.commit(e, v, r, c, t, h)?;
        if fault == Some(true) && result == behavior_store::CasOutcome::Applied {
            return Err(behavior_store::BackendError(
                "migration published; acknowledgement lost".into(),
            ));
        }
        Ok(result)
    }
}
impl behavior_store::recovery::MigrationRecoveryBackend for Faulted {
    fn save_migration_operation(
        &self,
        id: &str,
        record: &behavior_store::recovery::MigrationRecoveryRecord,
    ) -> Result<(), behavior_store::BackendError> {
        let fault = self.faults.support.take();
        if fault == Some(false) {
            return Err(behavior_store::BackendError(
                "before original support publication".into(),
            ));
        }
        self.inner.save_migration_operation(id, record)?;
        if fault == Some(true) {
            return Err(behavior_store::BackendError(
                "support published; acknowledgement lost".into(),
            ));
        }
        Ok(())
    }
    fn load_migration_operation(
        &self,
        id: &str,
    ) -> Result<
        Option<behavior_store::recovery::MigrationRecoveryRecord>,
        behavior_store::BackendError,
    > {
        self.inner.load_migration_operation(id)
    }
}
fn faulted(
    root: &Root,
    source: &Module,
    trusted: bool,
    faults: &std::rc::Rc<Faults>,
) -> Store<Faulted> {
    Store::open(Faulted {
        inner: create(root, source, trusted).into_backend(),
        faults: std::rc::Rc::clone(faults),
    })
    .unwrap()
}
struct BadSink {
    remaining: Option<usize>,
    bytes: Vec<u8>,
    flushed: bool,
}
impl std::io::Write for BadSink {
    fn write(&mut self, bytes: &[u8]) -> std::io::Result<usize> {
        let count = self.remaining.unwrap_or(bytes.len()).min(bytes.len());
        if count == 0 {
            return Err(std::io::Error::other("migration output fault"));
        }
        self.bytes.extend_from_slice(&bytes[..count]);
        if let Some(remaining) = &mut self.remaining {
            *remaining -= count;
        }
        Ok(count)
    }
    fn flush(&mut self) -> std::io::Result<()> {
        self.flushed = true;
        Err(std::io::Error::other("migration flush fault"))
    }
}
#[test]
fn support_acknowledgement_errors_freeze_original_id_and_precede_any_commit() {
    use behavior_store::recovery::MigrationRecoveryBackend;
    for trusted in [false, true] {
        for refused in [false, true] {
            for after in [false, true] {
                let (source, target, migration, expected, text) = fixture(refused);
                let root = Root::new();
                let faults = std::rc::Rc::new(Faults::default());
                let mut store = faulted(&root, &source, trusted, &faults);
                let origin = store.current_history().unwrap();
                let modules = BTreeMap::new();
                let migrations = Migrations::new();
                let session = Session::open(
                    &mut store,
                    &source,
                    establishment(&origin, &origin, &source, &modules, &migrations),
                )
                .unwrap();
                let mut operation = session
                    .prepare_migration(&target, &migration, common::T0)
                    .unwrap();
                faults.support.set(Some(after));
                if refused {
                    assert!(operation.retain_observation("frozen-original").is_err());
                } else {
                    assert!(operation.commit_with_recovery("frozen-original").is_err());
                }
                assert_eq!(operation.status(), SessionStatus::Quarantined);
                assert!(operation.confirmed().is_none());
                assert!(operation.commit().is_err());
                assert!(operation.retry_pending().is_err());
                if refused {
                    assert!(operation.retain_observation("replacement").is_err());
                } else {
                    assert!(operation.commit_with_recovery("replacement").is_err());
                }
                assert!(root.backend().record(1).unwrap().is_none());
                assert!(
                    root.backend()
                        .load_migration_operation("replacement")
                        .unwrap()
                        .is_none()
                );
                assert_eq!(
                    root.backend()
                        .load_migration_operation("frozen-original")
                        .unwrap()
                        .is_some(),
                    after
                );
                if refused {
                    operation.retain_observation("frozen-original").unwrap();
                    let mut out = Vec::new();
                    operation.deliver_observation(&mut out).unwrap();
                    assert_eq!(out, text.as_bytes());
                } else {
                    operation.commit_with_recovery("frozen-original").unwrap();
                    let mut out = Vec::new();
                    operation.deliver(&mut out).unwrap();
                    assert_eq!(out, text.as_bytes());
                }
                assert_eq!(operation.observation(), &expected);
                drop(operation);
                assert_eq!(
                    store.current_history().unwrap().position,
                    u64::from(!refused)
                );
                assert!(store.backend().record(2).unwrap().is_none());
            }
        }
    }
}
#[test]
fn published_support_can_recover_an_unaccepted_original_after_reopen() {
    for trusted in [false, true] {
        let (source, target, migration, _, text) = fixture(false);
        let root = Root::new();
        let faults = std::rc::Rc::new(Faults::default());
        let mut store = faulted(&root, &source, trusted, &faults);
        let origin = store.current_history().unwrap();
        let modules = BTreeMap::new();
        let migrations = Migrations::new();
        let session = Session::open(
            &mut store,
            &source,
            establishment(&origin, &origin, &source, &modules, &migrations),
        )
        .unwrap();
        let mut operation = session
            .prepare_migration(&target, &migration, common::T0)
            .unwrap();
        faults.support.set(Some(true));
        assert!(
            operation
                .commit_with_recovery("unaccepted-original")
                .is_err()
        );
        assert!(root.backend().record(1).unwrap().is_none());
        drop(operation);
        drop(store);
        let mut reopened = Store::open(root.backend()).unwrap();
        let mut recovered = MigrationSession::recover(
            &mut reopened,
            &source,
            establishment(&origin, &origin, &source, &modules, &migrations),
            "unaccepted-original",
        )
        .unwrap();
        assert_eq!(recovered.status(), SessionStatus::Quarantined);
        assert!(recovered.confirmed().is_none());
        let accepted = recovered.retry_pending().unwrap();
        assert!(!accepted.publication.already);
        let mut out = Vec::new();
        recovered.deliver(&mut out).unwrap();
        assert_eq!(out, text.as_bytes());
        drop(recovered);
        assert_eq!(reopened.current_history().unwrap(), accepted.history);
        assert!(reopened.backend().record(2).unwrap().is_none());
    }
}
#[test]
fn commit_acknowledgement_recovery_and_failed_delivery_never_recommit() {
    for trusted in [false, true] {
        for after in [false, true] {
            let (source, target, migration, _, text) = fixture(false);
            let root = Root::new();
            let faults = std::rc::Rc::new(Faults::default());
            let mut store = faulted(&root, &source, trusted, &faults);
            let origin = store.current_history().unwrap();
            let modules = BTreeMap::new();
            let migrations = Migrations::new();
            let session = Session::open(
                &mut store,
                &source,
                establishment(&origin, &origin, &source, &modules, &migrations),
            )
            .unwrap();
            let mut operation = session
                .prepare_migration(&target, &migration, common::T0)
                .unwrap();
            faults.commit.set(Some(after));
            assert!(operation.commit_with_recovery("commit-original").is_err());
            assert_eq!(operation.status(), SessionStatus::Quarantined);
            assert!(operation.confirmed().is_none());
            assert_eq!(root.backend().record(1).unwrap().is_some(), after);
            let accepted = operation.retry_pending().unwrap();
            assert_eq!(accepted.publication.already, after);
            for remaining in [Some(0), Some(17), None] {
                let mut sink = BadSink {
                    remaining,
                    bytes: Vec::new(),
                    flushed: false,
                };
                let error = operation.deliver(&mut sink).unwrap_err();
                assert_eq!(error.confirmed.as_deref(), Some(&accepted));
                assert_eq!(operation.confirmed(), Some(&accepted));
                assert_eq!(operation.status(), SessionStatus::CommittedUndelivered);
                assert_eq!(sink.bytes, text.as_bytes()[..sink.bytes.len()]);
                assert_eq!(sink.flushed, remaining.is_none());
                assert!(operation.commit().is_err());
                assert!(operation.retry_pending().is_err());
            }
            let mut out = Vec::new();
            assert_eq!(operation.deliver(&mut out).unwrap(), accepted);
            assert_eq!(out, text.as_bytes());
            let next = operation.into_session(&target).unwrap();
            assert_eq!(next.history(), &accepted.history);
            drop(next);
            assert_eq!(store.current_history().unwrap(), accepted.history);
            assert!(store.backend().record(2).unwrap().is_none());
        }
    }
}

fn deposit(root: &Root, program: &Module) {
    let mut store = Store::open(root.backend()).unwrap();
    let request=behavior_core::invocation::RequestedInvocation::decode(&json!({"format":"behavior.invocation.v1","capability":"deposit","bindings":{"account":{"entity":"Account","id":"a1"}},"input":{"amount":"1.00"},"context":{}}).to_string()).unwrap().0.unwrap();
    let bundle = store
        .invoke(program, &request, common::T0, None, None)
        .unwrap()
        .bundle
        .unwrap();
    store
        .commit(program, &bundle.evaluated_state, &bundle)
        .unwrap();
}
#[test]
fn old_migration_responses_after_later_writers_never_promote_the_old_parent() {
    for trusted in [false, true] {
        for refused in [false, true] {
            let (source, target, migration, _, text) = fixture(refused);
            let root = Root::new();
            let mut store = create(&root, &source, trusted);
            let origin = store.current_history().unwrap();
            let modules = BTreeMap::from([
                (source.behavior_version(), source.clone()),
                (target.behavior_version(), target.clone()),
            ]);
            let migrations = Migrations::from([(
                migration.hash(),
                (migration.clone(), source.clone(), target.clone()),
            )]);
            let session = Session::open(
                &mut store,
                &source,
                establishment(&origin, &origin, &source, &modules, &migrations),
            )
            .unwrap();
            let mut operation = session
                .prepare_migration(&target, &migration, common::T0)
                .unwrap();
            if refused {
                operation.retain_observation("older-operation").unwrap();
            } else {
                operation.commit_with_recovery("older-operation").unwrap();
            }
            drop(operation);
            drop(store);
            let current = if refused { &source } else { &target };
            deposit(&root, current);
            let mut reopened = Store::open(root.backend()).unwrap();
            let head = reopened.current_history().unwrap();
            let event = reopened.backend().record(head.position).unwrap();
            let mut recovered = MigrationSession::recover(
                &mut reopened,
                current,
                establishment(&origin, &head, &source, &modules, &migrations),
                "older-operation",
            )
            .unwrap();
            let mut output = Vec::new();
            if refused {
                assert!(recovered.confirmed().is_none());
                recovered.deliver_observation(&mut output).unwrap();
                // Continuation comes from the independently established current
                // prefix; no old refusal parent is installed.
                let session = recovered.into_session(current).unwrap();
                assert_eq!(session.history(), &head);
                drop(session);
            } else {
                assert!(!recovered.confirmed().unwrap().continuation_current);
                assert_eq!(recovered.deliver(&mut output).unwrap().history.position, 1);
                assert_eq!(recovered.status(), SessionStatus::Quarantined);
                assert!(recovered.into_session(current).is_err());
            }
            assert_eq!(output, text.as_bytes());
            assert_eq!(reopened.current_history().unwrap(), head);
            assert_eq!(reopened.backend().record(head.position).unwrap(), event);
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
fn old_and_migration_support_share_one_immutable_id_namespace() {
    use behavior_store::recovery::RecoveryBackend;
    for migration_first in [false, true] {
        let (source, target, migration, _, _) = fixture(true);
        let root = Root::new();
        let mut store = create(&root, &source, false);
        let origin = store.current_history().unwrap();
        let modules = BTreeMap::new();
        let migrations = Migrations::new();
        if migration_first {
            let session = Session::open(
                &mut store,
                &source,
                establishment(&origin, &origin, &source, &modules, &migrations),
            )
            .unwrap();
            let mut operation = session
                .prepare_migration(&target, &migration, common::T0)
                .unwrap();
            operation.retain_observation("shared-id").unwrap();
            drop(operation);
        } else {
            let request=behavior_core::invocation::RequestedInvocation::decode(&json!({"format":"behavior.invocation.v1","capability":"deposit","bindings":{"account":{"entity":"Account","id":"a1"}},"input":{"amount":"1.00"},"context":{}}).to_string()).unwrap().0.unwrap();
            let mut session = Session::open(
                &mut store,
                &source,
                establishment(&origin, &origin, &source, &modules, &migrations),
            )
            .unwrap();
            session.prepare(&request, common::T0, None).unwrap();
            session.commit_with_recovery("shared-id").unwrap();
            drop(session);
            let raw = serde_json::to_value(
                store
                    .backend()
                    .load_operation("shared-id")
                    .unwrap()
                    .unwrap(),
            )
            .unwrap();
            for version in [
                "behavior.operation_recovery.v1",
                "behavior.operation_recovery.v2",
                "behavior.operation_recovery.v3",
            ] {
                let mut baseline = raw.clone();
                baseline["format"] = json!(version);
                assert!(
                    serde_json::from_value::<behavior_store::recovery::RecoveryRecord>(
                        baseline.clone()
                    )
                    .is_ok()
                );
                for (field, value) in [
                    ("migration", Value::Null),
                    ("accepted", json!(true)),
                    ("binding", json!("extra")),
                ] {
                    let mut changed = baseline.clone();
                    changed[field] = value;
                    assert!(
                        serde_json::from_value::<behavior_store::recovery::RecoveryRecord>(changed)
                            .is_err()
                    );
                }
            }
        }
        let before = std::fs::read(root.0.join("operation-shared-id.json")).unwrap();
        let head = store.current_history().unwrap();
        if migration_first {
            let request=behavior_core::invocation::RequestedInvocation::decode(&json!({"format":"behavior.invocation.v1","capability":"deposit","bindings":{"account":{"entity":"Account","id":"a1"}},"input":{"amount":"1.00"},"context":{}}).to_string()).unwrap().0.unwrap();
            let mut session = Session::open(
                &mut store,
                &source,
                establishment(&origin, &head, &source, &modules, &migrations),
            )
            .unwrap();
            session.prepare(&request, common::T0, None).unwrap();
            assert!(session.commit_with_recovery("shared-id").is_err());
            assert!(session.retry_pending().is_err());
            drop(session);
        } else {
            let mut all_modules = BTreeMap::new();
            all_modules.insert(source.behavior_version(), source.clone());
            let session = Session::open(
                &mut store,
                &source,
                establishment(&origin, &head, &source, &all_modules, &migrations),
            )
            .unwrap();
            let mut operation = session
                .prepare_migration(&target, &migration, common::T0)
                .unwrap();
            assert!(operation.retain_observation("shared-id").is_err());
            drop(operation);
        }
        assert_eq!(
            std::fs::read(root.0.join("operation-shared-id.json")).unwrap(),
            before
        );
        assert_eq!(store.current_history().unwrap(), head);
        assert!(store.backend().record(head.position + 1).unwrap().is_none());
    }
}
#[test]
fn authenticated_rewritten_migration_recovers_original_evidence_context_and_response() {
    use behavior_store::documents::SeedEntity;
    use behavior_verify::governance::trusted::*;
    let source = behavior_core::admit(&common::read(
        &common::fixtures().join("soundness/migration-source-a.json"),
    ))
    .unwrap();
    let target = behavior_core::admit(&common::read(
        &common::fixtures().join("soundness/migration-target.json"),
    ))
    .unwrap();
    let loc = json!({"file":"migration-signed-response.beh","line":1});
    let migration=behavior_core::migration::admit_migration(&source,&target,&json!({"migration_ir":"0.1","name":"add_z","source":behavior_core::schema(&source).hash,"target":behavior_core::schema(&target).hash,"constants":[],"requirements":[],"transforms":[{"entity":"E","fields":{"z":{"op":"derived","name":"calc","args":["old"],"loc":loc}},"drops":[]}],"retire":[]}).to_string()).unwrap();
    let policy_raw = common::json(&common::fixtures().join("governance-v2/policy-none.json"));
    let policy = ExecutionPolicyV2::from_json(&policy_raw.to_string()).unwrap();
    let mut required = common::json(&common::fixtures().join("governance-v2/evidence-policy.json"));
    required["execution_policies"] =
        json!([
            behavior_verify::hashing::document_hash("behavior.policy.v2", &policy_raw).unwrap()
        ]);
    let issuer = required["trusted_authorities"][0]["key_id"]
        .as_str()
        .unwrap()
        .to_owned();
    required.as_object_mut().unwrap().remove("format");
    let mut raw_ep =
        common::json(&common::fixtures().join("governance-v2/evidence-policy-none.json"));
    raw_ep["migration"] = required;
    let ep = EvidencePolicyV2::from_json(&raw_ep.to_string()).unwrap();
    let mut q_raw = common::json(&common::fixtures().join("governance-v2/context-unbound.json"));
    q_raw["policy_time"] = json!("2026-10-05T12:00:00Z");
    let q = AuthorizationContextV2::from_json(&q_raw.to_string(), &policy).unwrap();
    let seed = vec![SeedEntity {
        entity: "E".into(),
        value: json!({"id":"only","x":1,"y":2}),
    }];
    let expected =
        behavior_core::migration::outcome_json(&behavior_core::migration::apply_migration(
            &migration,
            &source,
            &target,
            &seed
                .iter()
                .map(|e| SourceEntity {
                    entity: e.entity.clone(),
                    value: e.value.clone(),
                })
                .collect::<Vec<_>>(),
        ));
    let text = format!(
        "{}\n",
        behavior_core::canonical::to_canonical_string(&expected).unwrap()
    );
    let root = Root::new();
    let mut store = Store::create(
        root.backend(),
        &source,
        behavior_store::store::genesis_v2_for(&source, ep.clone(), seed).unwrap(),
    )
    .unwrap();
    let origin = store.current_history().unwrap();
    let modules = BTreeMap::from([
        (source.behavior_version(), source.clone()),
        (target.behavior_version(), target.clone()),
    ]);
    let migrations = Migrations::from([(
        migration.hash(),
        (migration.clone(), source.clone(), target.clone()),
    )]);
    let session = Session::open(
        &mut store,
        &source,
        establishment(&origin, &origin, &source, &modules, &migrations),
    )
    .unwrap();
    let mut operation = session
        .prepare_migration(&target, &migration, common::T0)
        .unwrap();
    let candidate = operation.pending_candidate().unwrap();
    let authorization = authorize_trusted(
        &GovernanceSubject::Migration(&migration, &source, &target),
        &candidate,
        &ep,
        &policy,
        &[],
        &issuer,
        &q,
    )
    .unwrap();
    let signing_seed = common::read(&common::fixtures().join("governance-v2/authorizer.seed"));
    let signed = sign_authorization(&authorization, signing_seed.trim()).unwrap();
    let evidence=EvidenceV2::from_json(&json!({"format":"behavior.evidence.v2","execution_policy":policy.as_json(),"authorization":signed.as_json(),"verifications":[],"waivers":[],"waiver_signatures":[]}).to_string()).unwrap();
    operation.attach_authorization(&evidence, &q).unwrap();
    assert_eq!(operation.observation(), &expected);
    let accepted = operation.commit_with_recovery("signed-migration").unwrap();
    assert_eq!(accepted.publication.evidence_trust, Some("authenticated"));
    assert!(operation.attach_authorization(&evidence, &q).is_err());
    drop(operation);
    drop(store);
    let mut reopened = Store::open(root.backend()).unwrap();
    let head = reopened.current_history().unwrap();
    let mut operation = MigrationSession::recover(
        &mut reopened,
        &target,
        establishment(&origin, &head, &source, &modules, &migrations),
        "signed-migration",
    )
    .unwrap();
    assert_eq!(
        operation.confirmed().unwrap().publication.evidence_trust,
        Some("authenticated")
    );
    assert!(operation.confirmed().unwrap().publication.already);
    assert_eq!(operation.observation(), &expected);
    let mut output = Vec::new();
    operation.deliver(&mut output).unwrap();
    assert_eq!(output, text.as_bytes());
    drop(operation);
    let event = reopened.backend().record(1).unwrap().unwrap();
    assert!(!event.new_versions.is_empty());
    assert_eq!(
        event.migration.as_ref().unwrap().authorization_context,
        Some(q.as_json())
    );
    assert_eq!(
        event
            .migration
            .as_ref()
            .unwrap()
            .evidence
            .as_ref()
            .unwrap()
            .as_trusted()
            .unwrap()
            .as_json(),
        evidence.as_json()
    );
    assert!(reopened.backend().record(2).unwrap().is_none());
}

#[test]
fn a_recomputed_checksum_cannot_replace_core_or_actual_event_checks() {
    for trusted in [false, true] {
        for field in [
            "observation",
            "candidate",
            "commit_time",
            "context",
            "evidence",
            "migration",
            "target_program",
            "parent",
        ] {
            let (source, target, migration, _, _) = fixture(false);
            let root = Root::new();
            let mut store = create(&root, &source, trusted);
            let origin = store.current_history().unwrap();
            let modules = BTreeMap::from([
                (source.behavior_version(), source.clone()),
                (target.behavior_version(), target.clone()),
            ]);
            let migrations = Migrations::from([(
                migration.hash(),
                (migration.clone(), source.clone(), target.clone()),
            )]);
            let session = Session::open(
                &mut store,
                &source,
                establishment(&origin, &origin, &source, &modules, &migrations),
            )
            .unwrap();
            let mut operation = session
                .prepare_migration(&target, &migration, common::T0)
                .unwrap();
            operation.commit_with_recovery("rebound-damage").unwrap();
            drop(operation);
            let head = store.current_history().unwrap();
            drop(store);
            let path = root.0.join("operation-rebound-damage.json");
            let mut raw: Value = serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
            match field {
                "observation" => raw[field] = json!(format!("{} ", raw[field].as_str().unwrap())),
                "candidate" => raw[field] = Value::Null,
                "commit_time" => raw[field] = json!("2026-10-02T10:00:01Z"),
                "context" | "evidence" => raw[field] = json!({}),
                "migration" => raw[field] = json!("{}"),
                "target_program" => raw[field] = raw["source_program"].clone(),
                "parent" => raw[field]["record"] = json!("wrong-record"),
                _ => unreachable!(),
            }
            raw.as_object_mut().unwrap().remove("binding");
            let binding = behavior_store::documents::hash_of(
                "behavior.migration_operation_recovery.v1",
                &raw,
            )
            .unwrap();
            raw["binding"] = json!(binding);
            std::fs::write(&path, raw.to_string()).unwrap();
            let mut reopened = Store::open(root.backend()).unwrap();
            assert!(
                MigrationSession::recover(
                    &mut reopened,
                    &target,
                    establishment(&origin, &head, &source, &modules, &migrations),
                    "rebound-damage"
                )
                .is_err(),
                "trusted={trusted}, field={field}"
            );
            assert_eq!(reopened.current_history().unwrap(), head);
            assert!(reopened.backend().record(2).unwrap().is_none());
        }
    }
}

#[test]
fn continuation_requires_the_exact_target_including_source_metadata() {
    for trusted in [false, true] {
        let (source, target, migration, _, _) = fixture(false);
        let root = Root::new();
        let mut store = create(&root, &source, trusted);
        let origin = store.current_history().unwrap();
        let modules = BTreeMap::new();
        let migrations = Migrations::new();
        let session = Session::open(
            &mut store,
            &source,
            establishment(&origin, &origin, &source, &modules, &migrations),
        )
        .unwrap();
        let mut operation = session
            .prepare_migration(&target, &migration, common::T0)
            .unwrap();
        operation.commit().unwrap();
        operation.deliver(&mut Vec::new()).unwrap();
        let mut raw: Value =
            serde_json::from_str(&behavior_core::serialize::to_wire_json(&target)).unwrap();
        raw["entities"][0]["loc"]["file"] = json!("relocated-target.beh");
        let changed = behavior_core::admit(&raw.to_string()).unwrap();
        assert_eq!(changed.behavior_version(), target.behavior_version());
        assert!(operation.into_session(&changed).is_err());
        assert_eq!(store.current_history().unwrap().position, 1);
        assert!(store.backend().record(2).unwrap().is_none());
    }
}

#[test]
fn refused_delivery_errors_preserve_original_without_creating_acceptance() {
    for trusted in [false, true] {
        for remaining in [Some(0), Some(17), None] {
            let (source, target, migration, _, text) = fixture(true);
            let root = Root::new();
            let mut store = create(&root, &source, trusted);
            let origin = store.current_history().unwrap();
            let modules = BTreeMap::new();
            let migrations = Migrations::new();
            let session = Session::open(
                &mut store,
                &source,
                establishment(&origin, &origin, &source, &modules, &migrations),
            )
            .unwrap();
            let mut operation = session
                .prepare_migration(&target, &migration, common::T0)
                .unwrap();
            operation.retain_observation("refused-delivery").unwrap();
            let mut sink = BadSink {
                remaining,
                bytes: Vec::new(),
                flushed: false,
            };
            assert!(operation.deliver_observation(&mut sink).is_err());
            assert_eq!(
                sink.bytes,
                text.as_bytes()[..remaining.unwrap_or(text.len())]
            );
            assert_eq!(sink.flushed, remaining.is_none());
            assert_eq!(operation.status(), SessionStatus::ObservationUndelivered);
            assert!(operation.confirmed().is_none());
            assert!(operation.commit().is_err());
            assert!(operation.retry_pending().is_err());
            let mut out = Vec::new();
            operation.deliver_observation(&mut out).unwrap();
            assert_eq!(out, text.as_bytes());
            drop(operation);
            assert_eq!(store.current_history().unwrap(), origin);
            assert!(store.backend().record(1).unwrap().is_none());
        }
    }
}

#[test]
fn unaccepted_original_cannot_rebase_over_an_independent_writer() {
    for trusted in [false, true] {
        let (source, target, migration, _, _) = fixture(false);
        let root = Root::new();
        let faults = std::rc::Rc::new(Faults::default());
        let mut store = faulted(&root, &source, trusted, &faults);
        let origin = store.current_history().unwrap();
        let modules = BTreeMap::new();
        let migrations = Migrations::new();
        let session = Session::open(
            &mut store,
            &source,
            establishment(&origin, &origin, &source, &modules, &migrations),
        )
        .unwrap();
        let mut operation = session
            .prepare_migration(&target, &migration, common::T0)
            .unwrap();
        faults.commit.set(Some(false));
        assert!(
            operation
                .commit_with_recovery("unaccepted-original")
                .is_err()
        );
        drop(operation);
        drop(store);
        deposit(&root, &source);
        let mut reopened = Store::open(root.backend()).unwrap();
        let head = reopened.current_history().unwrap();
        assert!(
            MigrationSession::recover(
                &mut reopened,
                &source,
                establishment(&origin, &head, &source, &modules, &migrations),
                "unaccepted-original"
            )
            .is_err()
        );
        assert_eq!(reopened.current_history().unwrap(), head);
        assert!(reopened.backend().record(2).unwrap().is_none());
    }
}

#[test]
fn exact_deep_builder_programs_and_migration_recover_without_wire_readmission() {
    use behavior_core::builder::{Builder, ScopeSite};
    use behavior_core::semantic::types::SemanticProfile;
    use behavior_core::wire::{Loc, Role, WField, WParam, WType};
    for trusted in [false, true] {
        for refused in [false, true] {
            let loc = Loc {
                file: "deep-migration.beh".into(),
                line: 1,
            };
            let profile = if trusted {
                SemanticProfile::CommandIntents
            } else {
                SemanticProfile::Legacy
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
                    loc.clone(),
                )
                .unwrap();
            builder.pop_scope();
            let source = builder.finish(None).unwrap();
            let mut builder = Builder::for_module(&source);
            builder
                .declare_entity("EmptyTarget", vec![], loc.clone())
                .unwrap();
            let target = builder.finish(None).unwrap();
            let mut builder = Builder::for_migration(&source, &target);
            builder.push_requirement().unwrap();
            let mut condition = builder
                .lit(WType::Bool, json!(!refused), loc.clone())
                .unwrap();
            for _ in 0..80 {
                condition = builder.op("not", vec![condition], loc.clone()).unwrap();
            }
            builder
                .add_requirement("deep_requirement", condition, loc)
                .unwrap();
            builder.pop_scope();
            let migration = builder.finish_migration("deep_migration").unwrap();
            assert!(
                behavior_core::admit(&behavior_core::serialize::to_wire_json(&source)).is_err()
            );
            assert!(
                behavior_core::admit(&behavior_core::serialize::to_wire_json(&target)).is_err()
            );
            assert!(
                behavior_core::migration::admit_migration(
                    &source,
                    &target,
                    &migration.resolved().to_string()
                )
                .is_err()
            );
            let seed = vec![behavior_store::documents::SeedEntity {
                entity: "Flag".into(),
                value: json!({"id":"f1","enabled":true}),
            }];
            let entities = seed
                .iter()
                .map(|e| SourceEntity {
                    entity: e.entity.clone(),
                    value: e.value.clone(),
                })
                .collect::<Vec<_>>();
            let outcome =
                behavior_core::migration::apply_migration(&migration, &source, &target, &entities);
            assert_eq!(outcome.is_err(), refused);
            let expected = format!(
                "{}\n",
                behavior_core::canonical::to_canonical_string(
                    &behavior_core::migration::outcome_json(&outcome)
                )
                .unwrap()
            );
            let root = Root::new();
            let genesis = if trusted {
                let policy = behavior_verify::governance::trusted::EvidencePolicyV2::from_json(
                    include_str!("../../../tests/fixtures/governance-v2/evidence-policy-none.json"),
                )
                .unwrap();
                behavior_store::store::genesis_v2_for(&source, policy, seed).unwrap()
            } else {
                behavior_store::store::genesis_for(&source, EvidencePolicy::none(), seed)
            };
            let mut store = Store::create(root.backend(), &source, genesis).unwrap();
            let origin = store.current_history().unwrap();
            let modules = BTreeMap::from([
                (source.behavior_version(), source.clone()),
                (target.behavior_version(), target.clone()),
            ]);
            let migrations = Migrations::from([(
                migration.hash(),
                (migration.clone(), source.clone(), target.clone()),
            )]);
            let session = Session::open(
                &mut store,
                &source,
                establishment(&origin, &origin, &source, &modules, &migrations),
            )
            .unwrap();
            let mut operation = session
                .prepare_migration(&target, &migration, common::T0)
                .unwrap();
            if refused {
                operation.retain_observation("deep-original").unwrap();
            } else {
                operation.commit_with_recovery("deep-original").unwrap();
            }
            drop(operation);
            let head = store.current_history().unwrap();
            drop(store);
            let current = if refused { &source } else { &target };
            let mut reopened = Store::open(root.backend()).unwrap();
            let missing = Migrations::new();
            assert!(
                MigrationSession::recover(
                    &mut reopened,
                    current,
                    establishment(&origin, &head, &source, &modules, &missing),
                    "deep-original"
                )
                .is_err()
            );
            assert_eq!(reopened.current_history().unwrap(), head);
            let mut operation = MigrationSession::recover(
                &mut reopened,
                current,
                establishment(&origin, &head, &source, &modules, &migrations),
                "deep-original",
            )
            .unwrap();
            assert_eq!(operation.confirmed().is_some(), !refused);
            let mut bytes = Vec::new();
            if refused {
                operation.deliver_observation(&mut bytes).unwrap();
            } else {
                operation.deliver(&mut bytes).unwrap();
            }
            assert_eq!(bytes, expected.as_bytes());
            let session = operation.into_session(current).unwrap();
            assert_eq!(session.history(), &head);
            drop(session);
            assert_eq!(
                reopened.current_history().unwrap().position,
                u64::from(!refused)
            );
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
