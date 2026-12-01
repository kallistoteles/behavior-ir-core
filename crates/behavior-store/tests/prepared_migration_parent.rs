#![cfg(target_os = "linux")]
#![allow(clippy::unwrap_used, clippy::expect_used)]
//! A cooperating writer runs after a real head read, before that captured head
//! is returned. The read remains linearizable; no backend answer is fabricated.
mod common;
use behavior_core::invocation::RequestedInvocation;
use behavior_store::documents::*;
use behavior_store::journal::JournalBackend;
use behavior_store::{Backend, BackendError, CasOutcome, RefEdge, Store};
use serde_json::{Value, json};
use std::cell::{Cell, RefCell};
use std::os::unix::fs::PermissionsExt;
use std::rc::Rc;
use std::sync::atomic::{AtomicU64, Ordering};
static NEXT: AtomicU64 = AtomicU64::new(0);
struct Root(std::path::PathBuf);
impl Root {
    fn new() -> Self {
        let p = std::env::temp_dir().join(format!(
            "core038-migration-parent-{}-{}",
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
#[derive(Default)]
struct Control {
    remaining: Cell<Option<usize>>,
    reads: Cell<usize>,
    fired: Cell<bool>,
    publishing: Cell<bool>,
    lose_ack: Cell<bool>,
    writer: RefCell<Option<Box<dyn FnOnce()>>>,
}
struct Interleaved {
    inner: JournalBackend,
    control: Rc<Control>,
}
macro_rules! reads {
    ($(fn $name:ident(&self $(,$arg:ident:$ty:ty)*) -> $ret:ty;)*) => { $(
        fn $name(&self $(,$arg:$ty)*) -> $ret { self.inner.$name($($arg),*) }
    )* };
}
impl Backend for Interleaved {
    reads! {
        fn genesis(&self)->Result<Option<Genesis>,BackendError>;
        fn version_at(&self,k:&EntityKey,p:u64)->Result<Option<EntityVersion>,BackendError>;
        fn version(&self,k:&EntityKey,r:u64)->Result<Option<EntityVersion>,BackendError>;
        fn record(&self,p:u64)->Result<Option<TransitionRecord>,BackendError>;
        fn removed_at(&self,k:&EntityKey)->Result<Option<u64>,BackendError>;
        fn incoming_at(&self,k:&EntityKey,p:u64)->Result<Vec<RefEdge>,BackendError>;
        fn keys_at(&self,t:&str,p:u64)->Result<Vec<EntityKey>,BackendError>;
        fn keys_by_field_at(&self,t:&str,f:&str,v:&Value,p:u64)->Result<Option<Vec<EntityKey>>,BackendError>;
    }
    fn head(&self) -> Result<Option<Head>, BackendError> {
        let captured = self.inner.head()?;
        if !self.control.publishing.get()
            && let Some(n) = self.control.remaining.get()
        {
            self.control.reads.set(self.control.reads.get() + 1);
            if n == 1 {
                self.control.remaining.set(None);
                self.control.fired.set(true);
                let writer = self.control.writer.borrow_mut().take().unwrap();
                writer();
            } else {
                self.control.remaining.set(Some(n - 1));
            }
        }
        Ok(captured)
    }
    fn create(
        &mut self,
        g: &Genesis,
        h: &Head,
        s: &[EntityVersion],
        r: &[RefChange],
    ) -> Result<(), BackendError> {
        self.inner.create(g, h, s, r)
    }
    fn commit(
        &mut self,
        e: &str,
        v: &[EntityVersion],
        r: &[EntityKey],
        c: &[RefChange],
        t: &TransitionRecord,
        h: &Head,
    ) -> Result<CasOutcome, BackendError> {
        self.control.publishing.set(true);
        let result = self.inner.commit(e, v, r, c, t, h)?;
        if result == CasOutcome::Applied && self.control.lose_ack.replace(false) {
            return Err(BackendError(
                "migration committed; acknowledgement lost".into(),
            ));
        }
        Ok(result)
    }
}

fn migration_retry_scenario(check_changed_time: bool) {
    fn extended(
        source: &behavior_core::semantic::module::Module,
        name: &str,
    ) -> behavior_core::semantic::module::Module {
        let mut wire: Value =
            serde_json::from_str(&behavior_core::serialize::to_wire_json(source)).unwrap();
        wire["entities"].as_array_mut().unwrap().push(json!({
            "name": name, "fields": [], "loc": {"file":"migration-retry.beh", "line":1}
        }));
        behavior_core::admit(&wire.to_string()).unwrap()
    }
    for trusted in [true, false] {
        for preceding_migration in [false, true] {
            let original = common::accounts();
            let root = Root::new();
            let control = Rc::new(Control::default());
            let mut store = Store::create(
                Interleaved {
                    inner: root.backend(),
                    control: Rc::clone(&control),
                },
                &original,
                genesis(&original, trusted),
            )
            .unwrap();
            let source = if preceding_migration {
                let source = extended(&original, "EarlierEmptyType");
                let first = migration(&original, &source);
                store
                    .migrate(&first, &original, &source, common::T0, None)
                    .unwrap();
                source
            } else {
                original
            };
            let target = extended(&source, "NextEmptyType");
            let migration = migration(&source, &target);
            let parent = store.current_history().unwrap();
            let prepared = store
                .prepare_migration(&source, &target, &migration, common::T0, Some(&parent))
                .unwrap();
            control.lose_ack.set(true);
            let failure = store
                .commit_prepared_migration(&source, &target, &migration, &prepared, None, None)
                .unwrap_err();
            assert_eq!(failure.code(), "BACKEND_ERROR");
            let accepted = store
                .backend()
                .record(parent.position + 1)
                .unwrap()
                .unwrap();
            assert!(accepted.is_migration());
            assert_eq!(accepted.previous_record, parent.record);
            drop(store);

            // Reopen the real journal, then let an independent Store publish a
            // subsequent action. Recognizing acceptance must not need the old head.
            let mut other = Store::open(root.backend()).unwrap();
            let request = RequestedInvocation::decode(&json!({"format":"behavior.invocation.v1","capability":"deposit","bindings":{"account":{"entity":"Account","id":"a1"}},"input":{"amount":"1.00"},"context":{}}).to_string()).unwrap().0.unwrap();
            let invocation = other
                .invoke(&target, &request, common::T0, None, None)
                .unwrap();
            let bundle = invocation.bundle.unwrap();
            other
                .commit(&target, &bundle.evaluated_state, &bundle)
                .unwrap();
            drop(other);
            let mut reopened = Store::open(root.backend()).unwrap();
            let head = reopened.backend().head().unwrap();
            let later = reopened.backend().record(parent.position + 2).unwrap();
            if !check_changed_time {
                for _ in 0..2 {
                    let result = reopened.commit_prepared_migration(
                    &source, &target, &migration, &prepared, None, None,
                ).unwrap_or_else(|e| panic!("lost migration acceptance not recognized: trusted={trusted}, preceding_migration={preceding_migration}: {e}"));
                    assert!(result.already);
                    assert_eq!(result.record_id, accepted.hash().unwrap());
                    assert_eq!(result.result_state, accepted.result_state);
                    assert_eq!(result.evidence_trust, None);
                    assert_eq!(reopened.backend().head().unwrap(), head);
                    assert_eq!(
                        reopened.backend().record(parent.position + 1).unwrap(),
                        Some(accepted.clone())
                    );
                    assert_eq!(
                        reopened.backend().record(parent.position + 2).unwrap(),
                        later
                    );
                    assert!(
                        reopened
                            .backend()
                            .record(parent.position + 3)
                            .unwrap()
                            .is_none()
                    );
                }
            } else {
                let changed_time = reopened
                    .prepare_migration(
                        &source,
                        &target,
                        &migration,
                        "2026-10-02T10:00:01Z",
                        Some(&parent),
                    )
                    .unwrap();
                assert!(
                    reopened
                        .commit_prepared_migration(
                            &source,
                            &target,
                            &migration,
                            &changed_time,
                            None,
                            None,
                        )
                        .is_err(),
                    "different original timestamp was treated as the same operation"
                );
                assert_eq!(reopened.backend().head().unwrap(), head);
            }
            println!(
                "migration retry: trusted={trusted}, preceding_migration={preceding_migration}, changed-time case={check_changed_time}"
            );
        }
    }
}
fn migration(
    m: &behavior_core::semantic::module::Module,
    target: &behavior_core::semantic::module::Module,
) -> behavior_core::migration::Migration {
    behavior_core::migration::admit_migration(m,target,&json!({"migration_ir":"0.1","name":"add_empty_entity_type",
        "source":behavior_core::schema(m).hash,"target":behavior_core::schema(target).hash,"constants":[],"requirements":[],"transforms":[],"retire":[]}).to_string()).unwrap()
}

fn genesis(m: &behavior_core::semantic::module::Module, trusted: bool) -> Genesis {
    if trusted {
        let p = behavior_verify::governance::trusted::EvidencePolicyV2::from_json(include_str!(
            "../../../tests/fixtures/governance-v2/evidence-policy-none.json"
        ))
        .unwrap();
        behavior_store::store::genesis_v2_for(m, p, common::accounts_seed()).unwrap()
    } else {
        behavior_store::store::genesis_for(m, EvidencePolicy::none(), common::accounts_seed())
    }
}
#[test]
fn prepared_migration_never_rebases_onto_a_cooperating_writer() {
    let m = common::accounts();
    let mut wire = common::json(&common::fixtures().join("wire/valid/accounts.json"));
    wire["entities"].as_array_mut().unwrap().push(
        json!({"name":"NewEmptyType","fields":[],"loc":{"file":"migration-parent.beh","line":1}}),
    );
    let target = behavior_core::admit(&wire.to_string()).unwrap();
    let migration = migration(&m, &target);
    for trusted in [false, true] {
        let mut fired_cases = 0;
        let mut untriggered_cases = 0;
        for boundary in 1..=16 {
            let root = Root::new();
            let control = Rc::new(Control::default());
            let mut store = Store::create(
                Interleaved {
                    inner: root.backend(),
                    control: Rc::clone(&control),
                },
                &m,
                genesis(&m, trusted),
            )
            .unwrap();
            let original = store.current_history().unwrap();
            let prepared = store
                .prepare_migration(&m, &target, &migration, common::T0, None)
                .unwrap();
            let mut other = Store::open(root.backend()).unwrap();
            let request = RequestedInvocation::decode(&json!({"format":"behavior.invocation.v1","capability":"deposit","bindings":{"account":{"entity":"Account","id":"a1"}},"input":{"amount":"1.00"},"context":{}}).to_string()).unwrap().0.unwrap();
            let bundle = other
                .invoke(&m, &request, common::T0, None, None)
                .unwrap()
                .bundle
                .unwrap();
            let source = m.clone();
            *control.writer.borrow_mut() = Some(Box::new(move || {
                other
                    .commit(&source, &bundle.evaluated_state, &bundle)
                    .unwrap();
            }));
            control.remaining.set(Some(boundary));
            let result =
                store.commit_prepared_migration(&m, &target, &migration, &prepared, None, None);
            control.remaining.set(None);
            if control.fired.get() {
                fired_cases += 1;
                assert!(
                    result.is_err(),
                    "prepared migration silently rebased: trusted={trusted}, head boundary={boundary}, reads={}, result={result:?}, original={original:?}",
                    control.reads.get()
                );
                assert_eq!(store.current_history().unwrap().position, 1);
                assert!(!store.backend().record(1).unwrap().unwrap().is_migration());
                assert!(store.backend().record(2).unwrap().is_none());
            } else {
                untriggered_cases += 1;
                let publication = result.unwrap();
                let mut reference = Store::create(
                    behavior_store::InMemoryBackend::new(),
                    &m,
                    genesis(&m, trusted),
                )
                .unwrap();
                let expected = reference
                    .migrate(&migration, &m, &target, common::T0, None)
                    .unwrap();
                assert_eq!(publication, expected);
                let event = store.backend().record(1).unwrap().unwrap();
                assert_eq!(
                    serde_json::to_value(&event).unwrap(),
                    serde_json::to_value(reference.backend().record(1).unwrap().unwrap()).unwrap()
                );
                assert_eq!(
                    serde_json::to_value(store.backend().head().unwrap()).unwrap(),
                    serde_json::to_value(reference.backend().head().unwrap()).unwrap()
                );
                assert!(event.is_migration());
                assert_eq!(event.committed_on, original.state_ref());
                assert_eq!(event.previous_record, original.record);
                assert_eq!(event.result_state, publication.result_state);
                assert_eq!(store.current_history().unwrap().position, 1);
                assert!(store.backend().record(2).unwrap().is_none());
            }
        }
        assert!(
            fired_cases > 0 && untriggered_cases > 0,
            "interleaving and ordinary control must both run"
        );
        println!(
            "migration parent schedules: trusted={trusted}, interrupted={fired_cases}, ordinary={untriggered_cases}"
        );
    }
}

#[test]
fn prepared_migration_recognizes_exact_acceptance_after_lost_ack_and_later_writer() {
    migration_retry_scenario(false);
}
#[test]
fn prepared_migration_retry_rejects_a_different_original_timestamp() {
    migration_retry_scenario(true);
}

#[test]
fn prepared_migration_retry_rejects_a_valid_but_wrong_physical_result() {
    for trusted in [false, true] {
        let source = common::accounts();
        let mut wire = common::json(&common::fixtures().join("wire/valid/accounts.json"));
        wire["entities"].as_array_mut().unwrap().push(json!({
            "name":"NextEmptyType", "fields":[], "loc":{"file":"migration-product.beh", "line":1}
        }));
        let target = behavior_core::admit(&wire.to_string()).unwrap();
        let migration = migration(&source, &target);
        let root = Root::new();
        let mut store = Store::create(root.backend(), &source, genesis(&source, trusted)).unwrap();
        let parent = store.current_history().unwrap();
        let prepared = store
            .prepare_migration(&source, &target, &migration, common::T0, None)
            .unwrap();
        let mut reference = Store::create(
            behavior_store::InMemoryBackend::new(),
            &source,
            genesis(&source, trusted),
        )
        .unwrap();
        reference
            .migrate(&migration, &source, &target, common::T0, None)
            .unwrap();
        let mut event = reference.backend().record(1).unwrap().unwrap();
        assert!(event.new_versions.is_empty());
        let mut head = reference.backend().head().unwrap().unwrap();
        let parent_head = store.backend().head().unwrap().unwrap();
        let key = EntityKey {
            entity: "Account".into(),
            id: "a1".into(),
        };
        let old = store.backend().version_at(&key, 0).unwrap().unwrap();
        let mut wrong = old.clone();
        wrong.value["balance"] = json!("1.00");
        wrong.revision += 1;
        wrong.created_at = 1;
        wrong.content_hash = wrong
            .content(&behavior_core::schema(&target).declarations["Account"])
            .hash()
            .unwrap();
        let mut acc = behavior_store::muhash::Accumulator::from_hex(
            &parent_head.acc_num,
            &parent_head.acc_den,
        )
        .unwrap();
        acc.remove(&old.content_hash).unwrap();
        acc.insert(&wrong.content_hash).unwrap();
        event.new_versions.push(wrong);
        event.result_state.state = acc.state_id().unwrap();
        head.state_ref = event.result_state.clone();
        (head.acc_num, head.acc_den) = acc.normalize().unwrap().to_hex();
        head.last_record = event.hash().unwrap();
        head.schema.as_mut().unwrap().migration_record = head.last_record.clone();
        // A real physical backend accepts this self-consistent publication. It
        // does not interpret Core: the extra deposit is valid but was not requested.
        assert_eq!(
            store
                .backend_mut()
                .commit(
                    &parent.record,
                    &event.new_versions,
                    &[],
                    &event.ref_changes,
                    &event,
                    &head,
                )
                .unwrap(),
            CasOutcome::Applied
        );
        drop(store);
        let mut reopened = Store::open(root.backend()).unwrap();
        let history = reopened.current_history().unwrap();
        reopened.export_seed_at(&target, &history).unwrap();
        let failure = reopened
            .commit_prepared_migration(&source, &target, &migration, &prepared, None, None)
            .unwrap_err();
        assert!(
            failure.to_string().contains("complete publication differs"),
            "{failure}"
        );
        assert_eq!(reopened.backend().head().unwrap(), Some(head));
        assert_eq!(reopened.backend().record(1).unwrap(), Some(event));
        assert!(reopened.backend().record(2).unwrap().is_none());
    }
}
