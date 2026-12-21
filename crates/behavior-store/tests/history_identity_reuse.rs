#![allow(clippy::unwrap_used, clippy::expect_used)]
//! Observable immutable-history reuse, independent writers and failed fresh reads.
mod common;
use behavior_core::semantic::module::Module;
use behavior_store::documents::*;
use behavior_store::store::genesis_for;
use behavior_store::{Backend, BackendError, CasOutcome, InMemoryBackend, RefEdge, Store};
use serde_json::json;
use std::cell::RefCell;
use std::rc::Rc;

#[derive(Default)]
struct State {
    data: InMemoryBackend,
    records: usize,
    heads: usize,
    fail_records: bool,
    record_override: Option<TransitionRecord>,
    head_override: Option<Head>,
}
#[derive(Clone, Default)]
struct Shared(Rc<RefCell<State>>);
impl Backend for Shared {
    fn genesis(&self) -> Result<Option<Genesis>, BackendError> {
        self.0.borrow().data.genesis()
    }
    fn head(&self) -> Result<Option<Head>, BackendError> {
        let mut s = self.0.borrow_mut();
        s.heads += 1;
        if let Some(h) = &s.head_override {
            Ok(Some(h.clone()))
        } else {
            s.data.head()
        }
    }
    fn create(
        &mut self,
        g: &Genesis,
        h: &Head,
        v: &[EntityVersion],
        r: &[RefChange],
    ) -> Result<(), BackendError> {
        self.0.borrow_mut().data.create(g, h, v, r)
    }
    fn version_at(&self, k: &EntityKey, p: u64) -> Result<Option<EntityVersion>, BackendError> {
        self.0.borrow().data.version_at(k, p)
    }
    fn version(&self, k: &EntityKey, r: u64) -> Result<Option<EntityVersion>, BackendError> {
        self.0.borrow().data.version(k, r)
    }
    fn record(&self, p: u64) -> Result<Option<TransitionRecord>, BackendError> {
        let mut s = self.0.borrow_mut();
        s.records += 1;
        if s.fail_records {
            Err(BackendError("history record unavailable".into()))
        } else if let Some(record) = &s.record_override
            && record.position == p
        {
            Ok(Some(record.clone()))
        } else {
            s.data.record(p)
        }
    }
    fn removed_at(&self, k: &EntityKey) -> Result<Option<u64>, BackendError> {
        self.0.borrow().data.removed_at(k)
    }
    fn incoming_at(&self, k: &EntityKey, p: u64) -> Result<Vec<RefEdge>, BackendError> {
        self.0.borrow().data.incoming_at(k, p)
    }
    fn keys_at(&self, t: &str, p: u64) -> Result<Vec<EntityKey>, BackendError> {
        self.0.borrow().data.keys_at(t, p)
    }
    fn commit(
        &mut self,
        e: &str,
        v: &[EntityVersion],
        r: &[EntityKey],
        f: &[RefChange],
        event: &TransitionRecord,
        h: &Head,
    ) -> Result<CasOutcome, BackendError> {
        self.0.borrow_mut().data.commit(e, v, r, f, event, h)
    }
}
fn module() -> Module {
    let mut wire = common::json(&common::fixtures().join("soundness/module.json"));
    wire["actions"][0]["params"]
        .as_array_mut()
        .unwrap()
        .push(json!({"name":"n","role":"input","type":{"t":"int"}}));
    wire["actions"][0]["effects"][0]["value"] =
        json!({"op":"param","param":"n","loc":{"file":"reuse.beh","line":1}});
    behavior_core::admit(&wire.to_string()).unwrap()
}
fn seeded(m: &Module) -> Store<Shared> {
    Store::create(
        Shared::default(),
        m,
        genesis_for(
            m,
            EvidencePolicy::none(),
            vec![SeedEntity {
                entity: "E".into(),
                value: json!({"id":"e0","x":1,"y":2}),
            }],
        ),
    )
    .unwrap()
}
fn change(s: &mut Store<Shared>, m: &Module, n: i64) {
    let b = s
        .evaluate(
            m,
            "set",
            &common::bind(&[("e", "e0")]),
            &json!({"n":n}),
            &json!({}),
            common::T0,
            None,
        )
        .unwrap()
        .bundle
        .unwrap();
    s.commit(m, &b.evaluated_state, &b).unwrap();
}
fn expected(s: &Store<Shared>, p: u64) -> HistoryRef {
    let data = s.backend().0.borrow();
    let event = data.data.record(p).unwrap().unwrap();
    HistoryRef {
        format: "behavior.history_ref.v1".into(),
        store: s.store_id().unwrap(),
        state: event.result_state.state.clone(),
        position: p,
        record: event.hash().unwrap(),
    }
}
#[test]
fn repeated_current_identity_keeps_actual_header_reads_and_reuses_pure_hashes() {
    let m = module();
    let mut s = seeded(&m);
    change(&mut s, &m, 2);
    change(&mut s, &m, 3);
    // Mutable host access invalidates any evidence established during commit.
    s.backend_mut();
    let want = expected(&s, 2);
    assert_eq!(s.current_history().unwrap(), want);
    {
        let mut probe = s.backend().0.borrow_mut();
        assert!(probe.records >= 2);
        probe.records = 0;
        probe.heads = 0;
    }
    #[cfg(feature = "validation-work")]
    behavior_core::eval::work::reset();
    for _ in 0..16 {
        assert_eq!(s.current_history().unwrap(), want);
        assert_eq!(s.history_at(2).unwrap(), want);
    }
    let probe = s.backend().0.borrow();
    assert_eq!(
        probe.records, 64,
        "warm identity omitted required current/parent record reads"
    );
    assert_eq!(probe.heads, 32, "reuse skipped current head acquisition");
    #[cfg(feature = "validation-work")]
    assert_eq!(
        behavior_core::eval::work::read().document_hash_calls,
        0,
        "warm exact records were rehashed"
    );
}
#[test]
#[cfg(feature = "validation-work")]
fn freshly_committed_identity_keeps_fresh_reads_without_rehashing_the_same_event() {
    let m = module();
    let mut rehashes = Vec::new();
    for trusted in [false, true] {
        let mut s = if trusted {
            Store::create(
                Shared::default(),
                &m,
                behavior_store::store::genesis_v2_for(
                    &m,
                    behavior_verify::governance::trusted::EvidencePolicyV2::from_json(
                        r#"{"execution_policies":[],"format":"behavior.evidence_policy.v2","require":"none","trusted_authorities":[]}"#,
                    )
                    .unwrap(),
                    vec![SeedEntity {
                        entity: "E".into(),
                        value: json!({"id":"e0","x":1,"y":2}),
                    }],
                )
                .unwrap(),
            )
            .unwrap()
        } else {
            seeded(&m)
        };
        for n in 2..5 {
            change(&mut s, &m, n);
            let position = (n - 1) as u64;
            let want = expected(&s, position);
            {
                let mut probe = s.backend().0.borrow_mut();
                probe.records = 0;
                probe.heads = 0;
            }
            behavior_core::eval::work::reset();
            assert_eq!(s.current_history().unwrap(), want);
            let probe = s.backend().0.borrow();
            assert_eq!(probe.heads, 1, "fresh head was not acquired");
            assert_eq!(probe.records, if position == 1 { 1 } else { 2 });
            rehashes.push((
                trusted,
                position,
                behavior_core::eval::work::read().document_hash_calls,
            ));
        }
    }
    assert!(
        rehashes.iter().all(|(_, _, count)| *count == 0),
        "already hashed complete events were hashed again: {rehashes:?}"
    );
}
#[test]
fn independent_writer_changes_the_exact_cached_history() {
    let m = module();
    let mut a = seeded(&m);
    change(&mut a, &m, 2);
    let old = a.current_history().unwrap();
    let mut b = Store::open(a.backend().clone()).unwrap();
    change(&mut b, &m, 3);
    let new = a.current_history().unwrap();
    assert_eq!(new, expected(&a, 2));
    assert_ne!(old, new);
    assert_eq!(a.history_at(1).unwrap(), old);
}
#[test]
fn equal_state_after_roundtrip_never_reuses_an_earlier_history() {
    let m = module();
    let mut s = seeded(&m);
    let origin = s.current_history().unwrap();
    change(&mut s, &m, 2);
    change(&mut s, &m, 1);
    let current = s.current_history().unwrap();
    assert_eq!(current.state, origin.state);
    assert_ne!(current, origin);
    assert_eq!(current, expected(&s, 2));
    assert_eq!(s.history_at(0).unwrap(), origin);
}
#[test]
fn mutable_backend_access_requires_a_fresh_record_check_and_propagates_failure() {
    let m = module();
    let mut s = seeded(&m);
    change(&mut s, &m, 2);
    s.current_history().unwrap();
    s.backend_mut().0.borrow_mut().fail_records = true;
    assert!(
        s.current_history()
            .unwrap_err()
            .to_string()
            .contains("history record unavailable")
    );
    s.backend_mut().0.borrow_mut().fail_records = false;
    assert_eq!(s.current_history().unwrap(), expected(&s, 1));
}
#[test]
fn same_position_and_state_with_a_different_head_record_is_rejected() {
    let m = module();
    let mut s = seeded(&m);
    change(&mut s, &m, 2);
    s.current_history().unwrap();
    let mut head = s.backend().head().unwrap().unwrap();
    head.last_record = format!("sha256:{}", "00".repeat(32));
    // Head reads can change independently of this Store's mutable access.
    s.backend().0.borrow_mut().head_override = Some(head);
    assert!(s.current_history().is_err());
}
#[test]
fn reopening_does_not_import_another_handles_cached_identity() {
    let m = module();
    let mut s = seeded(&m);
    change(&mut s, &m, 2);
    s.current_history().unwrap();
    let backend = s.into_backend();
    backend.0.borrow_mut().fail_records = true;
    assert!(Store::open(backend).is_err());
}

#[test]
fn a_changed_actual_record_never_hits_a_header_only_cache() {
    for nested in [false, true] {
        let m = module();
        let mut s = seeded(&m);
        change(&mut s, &m, 2);
        s.current_history().unwrap();
        let mut event = s.backend().0.borrow().data.record(1).unwrap().unwrap();
        if nested {
            event.new_versions[0].value["x"] = json!(7);
        } else {
            event.authorization = Some("changed actual metadata".into());
        }
        s.backend().0.borrow_mut().record_override = Some(event);
        assert!(
            s.current_history().is_err(),
            "changed complete record was hidden by cached identity"
        );
    }
}
#[test]
fn a_float_cannot_reuse_the_hash_of_an_integer_record() {
    assert_ne!(json!(1), json!(1.0));
    let m = module();
    let mut s = seeded(&m);
    change(&mut s, &m, 2);
    s.current_history().unwrap();
    let mut event = s.backend().0.borrow().data.record(1).unwrap().unwrap();
    event.new_versions[0].value["x"] = json!(2.0);
    s.backend().0.borrow_mut().record_override = Some(event);
    assert!(s.current_history().is_err());
}

#[test]
fn equal_signed_float_zeros_never_enter_the_history_hash_cache() {
    let positive = json!(0.0);
    let negative = json!(-0.0);
    assert_eq!(positive, negative);
    assert_ne!(positive.to_string(), negative.to_string());
    let m = module();
    let mut s = seeded(&m);
    change(&mut s, &m, 2);
    let original = s.backend().0.borrow().data.record(1).unwrap().unwrap();
    let canonical = s.current_history().unwrap();
    for zero in [positive, negative] {
        for in_version in [false, true] {
            let mut event = original.clone();
            if in_version {
                event.new_versions[0].value["x"] = zero.clone();
            } else {
                event.bundle.as_mut().unwrap().record["signed_zero_probe"] =
                    json!({"nested": [zero.clone()]});
            }
            // Successful full canonical hashing is the cache-entry premise.
            // Neither numerically equal float can ever establish that premise.
            assert!(event.hash().is_err());
            s.backend().0.borrow_mut().record_override = Some(event);
            assert!(s.current_history().is_err());
            s.backend().0.borrow_mut().record_override = None;
            assert_eq!(s.current_history().unwrap(), canonical);
        }
    }
}
