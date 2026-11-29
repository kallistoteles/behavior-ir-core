#![allow(clippy::unwrap_used, clippy::expect_used)]
mod common;
use behavior_core::invocation::RequestedInvocation;
use behavior_core::semantic::module::Module;
use behavior_store::conformance::{Fault, FaultInjector};
use behavior_store::documents::{EvidencePolicy, HistoryRef};
use behavior_store::store::session::{Establishment, Session, SessionStatus};
use behavior_store::{Backend, InMemoryBackend, Store};
use serde_json::json;
use std::collections::BTreeMap;
use std::io::{self, Write};

fn request(_m: &Module, id: &str) -> RequestedInvocation {
    let (request, errors) = RequestedInvocation::decode(
        &json!({
            "format":"behavior.invocation.v1", "capability":"deposit",
            "bindings":{"account":{"entity":"Account","id":id}},
            "input":{"amount":"1.00"}, "context":{}
        })
        .to_string(),
    )
    .unwrap();
    assert!(errors.is_empty(), "{errors:?}");
    request.unwrap()
}
fn establishment<'a>(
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
fn strict_program() -> Module {
    let mut wire = common::json(&common::fixtures().join("wire/valid/accounts.json"));
    wire["constraints"][0]["body"]["args"][1]["value"] = json!("1");
    behavior_core::admit(&wire.to_string()).unwrap()
}

#[test]
fn borrowed_establishment_rejects_wrong_full_head_without_losing_store() {
    let m = common::accounts();
    let mut s = common::accounts_store();
    let origin = s.history_at(0).unwrap();
    let mut wrong = origin.clone();
    wrong.record = format!("sha256:{}", "1".repeat(64));
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    assert!(
        Session::open(
            &mut s,
            &m,
            establishment(&origin, &wrong, &m, &modules, &migrations)
        )
        .is_err()
    );
    assert_eq!(s.current_history().unwrap(), origin);
    let expected = origin.clone();
    let session = Session::open(
        &mut s,
        &m,
        establishment(&origin, &expected, &m, &modules, &migrations),
    )
    .unwrap();
    assert_eq!(session.status(), SessionStatus::Ready);
}

#[test]
fn empty_prefix_checks_origin_program_and_current_program_validity() {
    let m = common::accounts();
    let strict = strict_program();
    assert_eq!(
        behavior_core::schema(&m).hash,
        behavior_core::schema(&strict).hash
    );
    let mut s = common::accounts_store();
    let origin = s.history_at(0).unwrap();
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    assert!(
        Session::open(
            &mut s,
            &m,
            establishment(&origin, &origin, &strict, &modules, &migrations)
        )
        .is_err()
    );
    assert!(
        Session::open(
            &mut s,
            &strict,
            establishment(&origin, &origin, &m, &modules, &migrations)
        )
        .is_err()
    );
    assert_eq!(s.current_history().unwrap(), origin);
}

#[test]
fn prepare_is_read_only_and_exact_commit_then_delivery_enables_next_step() {
    let m = common::accounts();
    let mut s = common::accounts_store();
    let origin = s.history_at(0).unwrap();
    let req = request(&m, "a1");
    let original = s.invoke(&m, &req, common::T0, None, None).unwrap();
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    {
        let mut session = Session::open(
            &mut s,
            &m,
            establishment(&origin, &origin, &m, &modules, &migrations),
        )
        .unwrap();
        assert_eq!(
            session
                .prepare(&req, common::T0, None)
                .unwrap()
                .to_json_string(),
            original.record.to_json_string()
        );
        assert_eq!(session.status(), SessionStatus::Prepared);
        assert_eq!(session.history(), &origin);
        assert!(session.prepare(&req, common::T0, None).is_err());
        let committed = session.commit().unwrap();
        assert_eq!(committed.publication.result_state.position, 1);
        assert_eq!(session.status(), SessionStatus::CommittedUndelivered);
        let mut bytes = Vec::new();
        session.deliver(&mut bytes).unwrap();
        assert_eq!(bytes, original.record.to_json_string().as_bytes());
        assert_eq!(session.status(), SessionStatus::Ready);
    }
    assert_eq!(s.current().unwrap().position, 1);
    assert!(s.backend().record(2).unwrap().is_none());
}

#[test]
fn refusal_matches_original_and_keeps_established_parent() {
    let m = common::accounts();
    let mut s = common::accounts_store();
    let origin = s.history_at(0).unwrap();
    let req = request(&m, "missing");
    let original = s.invoke(&m, &req, common::T0, None, None).unwrap();
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    let mut session = Session::open(
        &mut s,
        &m,
        establishment(&origin, &origin, &m, &modules, &migrations),
    )
    .unwrap();
    assert_eq!(
        session
            .prepare(&req, common::T0, None)
            .unwrap()
            .to_json_string(),
        original.record.to_json_string()
    );
    assert_eq!(session.status(), SessionStatus::Ready);
    assert!(session.commit().is_err());
    assert_eq!(session.history(), &origin);
}

fn fault_store(fault: Fault) -> Store<FaultInjector<InMemoryBackend>> {
    let m = common::accounts();
    let mut b = FaultInjector::new(InMemoryBackend::new());
    b.next = Some(fault);
    Store::create(
        b,
        &m,
        behavior_store::store::genesis_for(&m, EvidencePolicy::none(), common::accounts_seed()),
    )
    .unwrap()
}
#[test]
fn prewrite_error_and_lost_ack_retry_exact_original_once() {
    for fault in [Fault::BeforeWrite, Fault::AfterWrite] {
        let m = common::accounts();
        let mut s = fault_store(fault);
        let origin = s.history_at(0).unwrap();
        let req = request(&m, "a1");
        let modules = BTreeMap::new();
        let migrations = BTreeMap::new();
        {
            let mut session = Session::open(
                &mut s,
                &m,
                establishment(&origin, &origin, &m, &modules, &migrations),
            )
            .unwrap();
            let bytes = session
                .prepare(&req, common::T0, None)
                .unwrap()
                .to_json_string();
            assert!(session.commit().is_err());
            assert_eq!(session.status(), SessionStatus::Quarantined);
            assert!(session.prepare(&req, common::T0, None).is_err());
            let recovered = session.retry_pending().unwrap();
            assert_eq!(recovered.publication.already, fault == Fault::AfterWrite);
            let mut output = Vec::new();
            session.deliver(&mut output).unwrap();
            assert_eq!(output, bytes.as_bytes());
        }
        assert_eq!(s.current().unwrap().position, 1);
        assert!(s.backend().record(2).unwrap().is_none());
    }
}
struct FailingSink {
    flush: bool,
}
impl Write for FailingSink {
    fn write(&mut self, bytes: &[u8]) -> io::Result<usize> {
        if self.flush {
            Ok(bytes.len())
        } else {
            Err(io::Error::other("write fault"))
        }
    }
    fn flush(&mut self) -> io::Result<()> {
        Err(io::Error::other("flush fault"))
    }
}
#[test]
fn delivery_failures_preserve_commit_and_resend_without_recommit() {
    let m = common::accounts();
    let mut s = common::accounts_store();
    let origin = s.history_at(0).unwrap();
    let req = request(&m, "a1");
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    {
        let mut session = Session::open(
            &mut s,
            &m,
            establishment(&origin, &origin, &m, &modules, &migrations),
        )
        .unwrap();
        let expected = session
            .prepare(&req, common::T0, None)
            .unwrap()
            .to_json_string();
        let confirmed = session.commit().unwrap();
        for flush in [false, true] {
            let failure = session.deliver(&mut FailingSink { flush }).unwrap_err();
            assert_eq!(
                failure.confirmed.as_ref().unwrap().history,
                confirmed.history
            );
            assert_eq!(session.status(), SessionStatus::CommittedUndelivered);
            assert!(session.prepare(&req, common::T0, None).is_err());
        }
        let mut good = Vec::new();
        session.deliver(&mut good).unwrap();
        assert_eq!(good, expected.as_bytes());
    }
    assert_eq!(s.current().unwrap().position, 1);
    assert!(s.backend().record(2).unwrap().is_none());
}

#[test]
fn nonempty_establishment_requires_actual_historical_module() {
    let m = common::accounts();
    let mut s = common::accounts_store();
    let origin = s.history_at(0).unwrap();
    let e = common::act(
        &s,
        "deposit",
        &[("account", "a1")],
        json!({"amount":"1.00"}),
    );
    common::commit_acc(&mut s, &e);
    let head = s.current_history().unwrap();
    let empty = BTreeMap::new();
    let migrations = BTreeMap::new();
    assert!(
        Session::open(
            &mut s,
            &m,
            establishment(&origin, &head, &m, &empty, &migrations)
        )
        .is_err()
    );
    let modules = BTreeMap::from([(m.behavior_version(), m.clone())]);
    let session = Session::open(
        &mut s,
        &m,
        establishment(&origin, &head, &m, &modules, &migrations),
    )
    .unwrap();
    assert_eq!(session.history(), &head);
}
