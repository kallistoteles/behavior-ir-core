#![allow(clippy::unwrap_used, clippy::expect_used)]

use behavior_store::documents::{EntityVersion, Genesis, Head, HistoryRef, TransitionRecord};
use behavior_store::replay::replay_behavior_with;
use behavior_store::store::session::{Establishment, Session, SessionStatus};
use behavior_store::{Backend, CasOutcome, InMemoryBackend, Store};
use serde::Deserialize;
use std::collections::BTreeMap;

#[derive(Deserialize)]
struct ArchivedEvent {
    head: Head,
    record: TransitionRecord,
}

#[derive(Deserialize)]
struct LegacyHistory {
    genesis: Genesis,
    head: Head,
    origin: HistoryRef,
    endpoint: HistoryRef,
    seed: Vec<EntityVersion>,
    events: Vec<ArchivedEvent>,
    sources: [serde_json::Value; 2],
}

#[test]
fn legacy_prefix_can_replay_source_relocations_without_changing_behavior_identity() {
    // Produced by the v0.12.0 Store. Both programs admit with the same behavior
    // identity, but the original decisions retain each program's source file.
    let fixture: LegacyHistory = serde_json::from_str(include_str!(
        "support/fixtures/historical-source-relocation.json"
    ))
    .unwrap();
    let source = behavior_core::admit(&fixture.sources[0].to_string()).unwrap();
    let relocated = behavior_core::admit(&fixture.sources[1].to_string()).unwrap();
    let version = source.behavior_version();
    assert_eq!(version, relocated.behavior_version());
    let mut backend = InMemoryBackend::new();
    backend
        .create(&fixture.genesis, &fixture.head, &fixture.seed, &[])
        .unwrap();
    let mut parent = &fixture.head;
    for event in &fixture.events {
        assert!(event.record.removed.is_empty());
        assert_eq!(
            backend
                .commit(
                    &parent.last_record,
                    &event.record.new_versions,
                    &[],
                    &event.record.ref_changes,
                    &event.record,
                    &event.head,
                )
                .unwrap(),
            CasOutcome::Applied
        );
        parent = &event.head;
    }

    let mut store = Store::open(backend).unwrap();
    let migrations = BTreeMap::new();
    let mut modules = BTreeMap::from([(version, source.clone())]);
    let replay = |store: &Store<InMemoryBackend>, modules: &BTreeMap<_, _>| {
        replay_behavior_with(
            store,
            modules,
            &migrations,
            &fixture.origin.state_ref(),
            &fixture.endpoint.state_ref(),
        )
    };
    assert_eq!(replay(&store, &modules).divergence.unwrap().position, 2);

    modules.insert(
        format!("record:{}", fixture.endpoint.record),
        relocated.clone(),
    );
    let report = replay(&store, &modules);
    assert!(report.ok, "{report:?}");
    assert_eq!(report.checked, 2);
    let session = Session::open(
        &mut store,
        &relocated,
        Establishment {
            origin_program: &source,
            expected_origin: &fixture.origin,
            expected_head: &fixture.endpoint,
            historical_modules: &modules,
            migrations: &migrations,
            legacy_migration_evidence: None,
        },
    )
    .unwrap();
    assert_eq!(session.status(), SessionStatus::Ready);
    assert_eq!(session.history(), &fixture.endpoint);
}
