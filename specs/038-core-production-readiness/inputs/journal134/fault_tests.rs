#![cfg(target_os = "linux")]
mod journal {
mod tests {
    use behavior_store::{Backend, Store};
    use behavior_store::documents::{CommitBundle, EvidencePolicy, SeedEntity};
    use behavior_store::journal::JournalBackend;
    use behavior_core::semantic::module::Module;
    use serde_json::json;
    use std::collections::BTreeMap;
    use std::os::unix::fs::PermissionsExt;
    use std::path::{Path, PathBuf};
    use std::sync::atomic::{AtomicU64, Ordering};
    static NEXT: AtomicU64 = AtomicU64::new(0);
    const CRASH_STAGES: &[&str] = &[
        "before-staging",
        "after-temp-create",
        "after-partial-write",
        "after-complete-write",
        "after-file-sync",
        "before-rename",
        "after-rename",
        "before-directory-sync",
        "after-directory-sync",
    ];

    #[test]
    fn crash_matrix_exercises_every_declared_publication_boundary() {
        let source = include_str!(concat!(env!("CORE038_JOURNAL_FAULT_TOP"),"/crates/behavior-store/src/journal.rs"))
            .split("\nmod tests {")
            .next()
            .unwrap();
        let declared: std::collections::BTreeSet<_> = source
            .lines()
            .filter_map(|line| line.trim().strip_prefix("boundary(\""))
            .map(|line| line.split('"').next().unwrap())
            .collect();
        assert_eq!(declared.len(), 9);
        let exercised: std::collections::BTreeSet<_> = CRASH_STAGES.iter().copied().collect();
        assert_eq!(
            exercised, declared,
            "every publication boundary needs a real process exit"
        );
    }

    const NOW: &str = "2026-10-05T12:00:00Z";
    struct Root(PathBuf);
    impl Root {
        fn new() -> Self {
            let path = std::env::temp_dir().join(format!(
                "core038-journal-crash-{}-{}",
                std::process::id(),
                NEXT.fetch_add(1, Ordering::Relaxed)
            ));
            std::fs::create_dir(&path).unwrap();
            std::fs::set_permissions(&path, std::fs::Permissions::from_mode(0o700)).unwrap();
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
    fn module() -> Module {
        behavior_core::admit(behavior_store::conformance::LEDGER_WIRE).unwrap()
    }
    fn create(root: &Path, m: &Module) -> Store<JournalBackend> {
        let seed = ["a1", "a2"]
            .into_iter()
            .map(|id| SeedEntity {
                entity: "Account".into(),
                value: json!({"id":id,"active":true,"balance":"10.00"}),
            })
            .collect();
        Store::create(
            JournalBackend::open(root).unwrap(),
            m,
            behavior_store::store::genesis_for(m, EvidencePolicy::none(), seed),
        )
        .unwrap()
    }
    fn candidate(store: &Store<JournalBackend>, m: &Module) -> CommitBundle {
        store
            .evaluate(
                m,
                "transfer",
                &BTreeMap::from([("from_".into(), "a1".into()), ("to".into(), "a2".into())]),
                &json!({"amount":"1.00"}),
                &json!({}),
                NOW,
                None,
            )
            .unwrap()
            .bundle
            .unwrap()
    }
    // This runs normally as a no-op in the suite. Only its exact subprocess
    // invocation receives the fault environment; no process-global mutation.
    #[test]
    fn crash_worker() {
        let Some(root) = std::env::var_os("BEHAVIOR_JOURNAL_TEST_ROOT") else {
            return;
        };
        let m = module();
        let mode = std::env::var("BEHAVIOR_JOURNAL_TEST_MODE").unwrap();
        if mode == "creation" {
            create(Path::new(&root), &m);
        } else if mode == "migration-session" {
            use behavior_store::store::session::{Establishment, Session};
            let (target, migration) = migration_fixture(&m);
            let mut store = Store::open(JournalBackend::open(Path::new(&root)).unwrap()).unwrap();
            let origin = store.history_at(0).unwrap();
            let modules = BTreeMap::new();
            let migrations = BTreeMap::new();
            let session = Session::open(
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
            session
                .prepare_migration(&target, &migration, NOW)
                .unwrap()
                .commit_with_recovery("original-migration")
                .unwrap();
        } else if mode == "session" {
            use behavior_store::store::session::{Establishment, Session};
            let mut store = Store::open(JournalBackend::open(Path::new(&root)).unwrap()).unwrap();
            let origin = store.history_at(0).unwrap();
            let head = store.current_history().unwrap();
            let modules = BTreeMap::new();
            let migrations = BTreeMap::new();
            let mut session = Session::open(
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
            )
            .unwrap();
            session.prepare(&request(), NOW, None).unwrap();
            let result = session.commit_with_recovery("original-request");
            if std::env::var("BEHAVIOR_JOURNAL_TEST_ACTION").unwrap() == "error" {
                assert!(result.is_err());
                std::process::exit(87);
            }
            result.unwrap();
        } else {
            let mut store = Store::open(JournalBackend::open(Path::new(&root)).unwrap()).unwrap();
            let b = candidate(&store, &m);
            let result = store.commit(&m, &b.evaluated_state, &b);
            if std::env::var("BEHAVIOR_JOURNAL_TEST_ACTION").unwrap() == "error" {
                assert!(result.is_err());
                std::process::exit(87);
            }
            result.unwrap();
        }
    }

    fn migration_fixture(source: &Module) -> (Module, behavior_core::migration::Migration) {
        let mut wire: serde_json::Value =
            serde_json::from_str(&behavior_core::serialize::to_wire_json(source)).unwrap();
        wire["entities"].as_array_mut().unwrap().push(json!({
            "name":"EmptyMigrationTarget", "fields":[],
            "loc":{"file":"journal-migration.beh","line":1}
        }));
        let target = behavior_core::admit(&wire.to_string()).unwrap();
        let migration = behavior_core::migration::admit_migration(
            source,
            &target,
            &json!({
                "migration_ir":"0.1", "name":"journal_response",
                "source":behavior_core::schema(source).hash,
                "target":behavior_core::schema(&target).hash,
                "constants":[], "requirements":[], "transforms":[], "retire":[]
            })
            .to_string(),
        )
        .unwrap();
        (target, migration)
    }

    #[test]
    fn migration_response_survives_real_process_exits() {
        use behavior_store::recovery::MigrationRecoveryBackend;
        use behavior_store::store::session::{Establishment, MigrationSession, Session, SessionStatus};
        let exe = std::env::current_exe().unwrap();
        let source = module();
        let (target, migration) = migration_fixture(&source);
        for trusted in [false, true] {
            for publication in ["operation", "transition"] {
                for &stage in CRASH_STAGES {
                    let root = Root::new();
                    let mut store = if trusted {
                        let policy = behavior_verify::governance::trusted::EvidencePolicyV2::from_json(
                            include_str!(concat!(env!("CORE038_JOURNAL_FAULT_TOP"),"/tests/fixtures/governance-v2/evidence-policy-none.json"))
                        ).unwrap();
                        let seed = ["a1", "a2"]
                            .into_iter()
                            .map(|id| SeedEntity {
                                entity: "Account".into(),
                                value: json!({"id":id,"active":true,"balance":"10.00"}),
                            })
                            .collect();
                        Store::create(
                            root.backend(),
                            &source,
                            behavior_store::store::genesis_v2_for(&source, policy, seed).unwrap(),
                        )
                        .unwrap()
                    } else {
                        create(&root.0, &source)
                    };
                    let origin = store.current_history().unwrap();
                    let modules = BTreeMap::from([
                        (source.behavior_version(), source.clone()),
                        (target.behavior_version(), target.clone()),
                    ]);
                    let migrations = behavior_store::replay::Migrations::from([(
                        migration.hash(),
                        (migration.clone(), source.clone(), target.clone()),
                    )]);
                    let session = Session::open(
                        &mut store,
                        &source,
                        Establishment {
                            expected_origin: &origin,
                            expected_head: &origin,
                            origin_program: &source,
                            historical_modules: &modules,
                            migrations: &migrations,
                            legacy_migration_evidence: None,
                        },
                    )
                    .unwrap();
                    let operation = session.prepare_migration(&target, &migration, NOW).unwrap();
                    let original = operation.observation_text().to_owned();
                    drop(operation);
                    drop(store);
                    let child = std::process::Command::new(&exe)
                        .args(["--exact", "journal::tests::crash_worker", "--nocapture"])
                        .env("BEHAVIOR_JOURNAL_TEST_ROOT", &root.0)
                        .env("BEHAVIOR_JOURNAL_TEST_MODE", "migration-session")
                        .env("BEHAVIOR_JOURNAL_TEST_STAGE", stage)
                        .env("BEHAVIOR_JOURNAL_TEST_PUBLICATION", publication)
                        .env("BEHAVIOR_JOURNAL_TEST_ACTION", "exit")
                        .output()
                        .unwrap();
                    assert_eq!(
                        child.status.code(),
                        Some(86),
                        "{trusted}/{publication}/{stage}: {} {}",
                        String::from_utf8_lossy(&child.stdout),
                        String::from_utf8_lossy(&child.stderr)
                    );
                    let visible = [
                        "after-rename",
                        "before-directory-sync",
                        "after-directory-sync",
                    ]
                    .contains(&stage);
                    let published = publication == "transition" && visible;
                    let backend = root.backend();
                    let support = backend
                        .load_migration_operation("original-migration")
                        .unwrap()
                        .is_some();
                    assert_eq!(support, publication == "transition" || visible);
                    let mut store = Store::open(backend).unwrap();
                    let head = store.current_history().unwrap();
                    assert_eq!(head.position, u64::from(published));
                    let program = if published { &target } else { &source };
                    let expected = Establishment {
                        expected_origin: &origin,
                        expected_head: &head,
                        origin_program: &source,
                        historical_modules: &modules,
                        migrations: &migrations,
                        legacy_migration_evidence: None,
                    };
                    let mut operation = if support {
                        MigrationSession::recover(
                            &mut store,
                            program,
                            expected,
                            "original-migration",
                        )
                        .unwrap()
                    } else {
                        let session = Session::open(&mut store, &source, expected).unwrap();
                        let mut operation =
                            session.prepare_migration(&target, &migration, NOW).unwrap();
                        operation
                            .commit_with_recovery("original-migration")
                            .unwrap();
                        operation
                    };
                    if operation.status() == SessionStatus::Quarantined {
                        assert!(!operation.retry_pending().unwrap().publication.already);
                    }
                    assert_eq!(
                        operation.confirmed().unwrap().publication.already,
                        published
                    );
                    let mut bytes = Vec::new();
                    operation.deliver(&mut bytes).unwrap();
                    assert_eq!(bytes, original.as_bytes());
                    drop(operation);
                    assert_eq!(store.current().unwrap().position, 1);
                    assert!(store.backend().record(2).unwrap().is_none());
                }
            }
        }
    }

    fn request() -> behavior_core::invocation::RequestedInvocation {
        let (request, errors) = behavior_core::invocation::RequestedInvocation::decode(&json!({
            "format":"behavior.invocation.v1","capability":"transfer",
            "bindings":{"from_":{"entity":"Account","id":"a1"},"to":{"entity":"Account","id":"a2"}},
            "input":{"amount":"1.00"},"context":{}
        }).to_string()).unwrap();
        assert!(errors.is_empty());
        request.unwrap()
    }
    #[test]
    fn operation_response_survives_real_process_exits() {
        use behavior_store::recovery::RecoveryBackend;
        use behavior_store::store::session::{Establishment, Session, SessionStatus};
        let exe = std::env::current_exe().unwrap();
        let m = module();
        for publication in ["operation", "transition"] {
            for &stage in CRASH_STAGES {
                let root = Root::new();
                let store = create(&root.0, &m);
                let origin = store.current_history().unwrap();
                let original = store
                    .invoke(&m, &request(), NOW, None, None)
                    .unwrap()
                    .record
                    .to_json_string();
                drop(store);
                let child = std::process::Command::new(&exe)
                    .args(["--exact", "journal::tests::crash_worker", "--nocapture"])
                    .env("BEHAVIOR_JOURNAL_TEST_ROOT", &root.0)
                    .env("BEHAVIOR_JOURNAL_TEST_MODE", "session")
                    .env("BEHAVIOR_JOURNAL_TEST_STAGE", stage)
                    .env("BEHAVIOR_JOURNAL_TEST_PUBLICATION", publication)
                    .env("BEHAVIOR_JOURNAL_TEST_ACTION", "exit")
                    .output()
                    .unwrap();
                assert_eq!(
                    child.status.code(),
                    Some(86),
                    "{publication}/{stage}: {} {}",
                    String::from_utf8_lossy(&child.stdout),
                    String::from_utf8_lossy(&child.stderr)
                );
                let visible = [
                    "after-rename",
                    "before-directory-sync",
                    "after-directory-sync",
                ]
                .contains(&stage);
                let published = publication == "transition" && visible;
                let backend = root.backend();
                let support = backend
                    .load_operation("original-request")
                    .unwrap()
                    .is_some();
                assert_eq!(
                    support,
                    publication == "transition" || visible,
                    "{publication}/{stage}"
                );
                let mut store = Store::open(backend).unwrap();
                let head = store.current_history().unwrap();
                assert_eq!(head.position, u64::from(published), "{publication}/{stage}");
                let modules = BTreeMap::from([(m.behavior_version(), m.clone())]);
                let migrations = BTreeMap::new();
                let expected = Establishment {
                    expected_origin: &origin,
                    expected_head: &head,
                    origin_program: &m,
                    historical_modules: &modules,
                    migrations: &migrations,
                    legacy_migration_evidence: None,
                };
                let mut session = if support {
                    Session::recover(&mut store, &m, expected, "original-request").unwrap()
                } else {
                    let mut session = Session::open(&mut store, &m, expected).unwrap();
                    session.prepare(&request(), NOW, None).unwrap();
                    session.commit_with_recovery("original-request").unwrap();
                    session
                };
                if session.status() == SessionStatus::Quarantined {
                    assert!(!session.retry_pending().unwrap().publication.already);
                }
                assert_eq!(session.confirmed().unwrap().publication.already, published);
                let mut bytes = Vec::new();
                session.deliver(&mut bytes).unwrap();
                assert_eq!(bytes, original.as_bytes());
                drop(session);
                assert_eq!(store.current().unwrap().position, 1);
                assert!(store.backend().record(2).unwrap().is_none());
            }
        }
    }
    #[test]
    fn publication_crash_boundaries() {
        let exe = std::env::current_exe().unwrap();
        let m = module();
        for mode in ["creation", "transition"] {
            for &stage in CRASH_STAGES {
                let root = Root::new();
                let original = if mode == "transition" {
                    let store = create(&root.0, &m);
                    Some(candidate(&store, &m))
                } else {
                    None
                };
                let child = std::process::Command::new(&exe)
                    .args(["--exact", "journal::tests::crash_worker", "--nocapture"])
                    .env("BEHAVIOR_JOURNAL_TEST_ROOT", &root.0)
                    .env("BEHAVIOR_JOURNAL_TEST_MODE", mode)
                    .env("BEHAVIOR_JOURNAL_TEST_STAGE", stage)
                    .env("BEHAVIOR_JOURNAL_TEST_ACTION", "exit")
                    .output()
                    .unwrap();
                assert_eq!(
                    child.status.code(),
                    Some(86),
                    "{mode}/{stage}: {} {}",
                    String::from_utf8_lossy(&child.stdout),
                    String::from_utf8_lossy(&child.stderr)
                );
                let published = [
                    "after-rename",
                    "before-directory-sync",
                    "after-directory-sync",
                ]
                .contains(&stage);
                let backend = root.backend();
                if mode == "creation" {
                    assert_eq!(backend.genesis().unwrap().is_some(), published, "{stage}");
                    assert_eq!(create(&root.0, &m).current().unwrap().position, 0);
                } else {
                    let mut store = Store::open(backend).unwrap();
                    assert_eq!(
                        store.current().unwrap().position,
                        u64::from(published),
                        "{stage}"
                    );
                    let b = original.unwrap();
                    assert_eq!(
                        store.commit(&m, &b.evaluated_state, &b).unwrap().already,
                        published
                    );
                    assert_eq!(store.current().unwrap().position, 1);
                    assert!(store.backend().record(2).unwrap().is_none());
                }
            }
        }
    }

    #[test]
    fn operational_errors_preserve_uncertain_acceptance_and_exact_retry() {
        let exe = std::env::current_exe().unwrap();
        let m = module();
        for stage in [
            "before-staging",
            "before-rename",
            "before-directory-sync",
            "after-directory-sync",
        ] {
            let root = Root::new();
            let store = create(&root.0, &m);
            let original = candidate(&store, &m);
            drop(store);
            let child = std::process::Command::new(&exe)
                .args(["--exact", "journal::tests::crash_worker", "--nocapture"])
                .env("BEHAVIOR_JOURNAL_TEST_ROOT", &root.0)
                .env("BEHAVIOR_JOURNAL_TEST_MODE", "transition")
                .env("BEHAVIOR_JOURNAL_TEST_STAGE", stage)
                .env("BEHAVIOR_JOURNAL_TEST_ACTION", "error")
                .output()
                .unwrap();
            assert_eq!(
                child.status.code(),
                Some(87),
                "{stage}: {} {}",
                String::from_utf8_lossy(&child.stdout),
                String::from_utf8_lossy(&child.stderr)
            );
            let published = ["before-directory-sync", "after-directory-sync"].contains(&stage);
            let mut reopened = Store::open(root.backend()).unwrap();
            assert_eq!(reopened.current().unwrap().position, u64::from(published));
            assert_eq!(
                reopened
                    .commit(&m, &original.evaluated_state, &original)
                    .unwrap()
                    .already,
                published
            );
            assert_eq!(reopened.current().unwrap().position, 1);
            assert!(reopened.backend().record(2).unwrap().is_none());
        }
    }
}
}
