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
