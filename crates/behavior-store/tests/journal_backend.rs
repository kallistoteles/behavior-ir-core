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
