#![allow(clippy::unwrap_used, clippy::expect_used)]
#[path = "support/command_history.rs"]
mod commands;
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

// A cooperating shared backend permits a second genuine Store writer while
// Session exclusively borrows the first Store. Only fault selection is synthetic.
#[derive(Clone)]
struct Shared {
    inner: std::rc::Rc<std::cell::RefCell<InMemoryBackend>>,
    fault: std::rc::Rc<std::cell::Cell<Option<Fault>>>,
    calls: std::rc::Rc<std::cell::Cell<usize>>,
    support:
        std::rc::Rc<std::cell::RefCell<BTreeMap<String, behavior_store::recovery::RecoveryRecord>>>,
    support_fault: std::rc::Rc<std::cell::Cell<Option<Fault>>>,
}
impl Shared {
    fn new() -> Self {
        Self {
            inner: Default::default(),
            fault: Default::default(),
            calls: Default::default(),
            support: Default::default(),
            support_fault: Default::default(),
        }
    }
}
impl behavior_store::recovery::RecoveryBackend for Shared {
    fn save_operation(
        &self,
        id: &str,
        record: &behavior_store::recovery::RecoveryRecord,
    ) -> Result<(), BackendError> {
        let fault = self.support_fault.take();
        if fault == Some(Fault::BeforeWrite) {
            return Err(BackendError("support prewrite fault".into()));
        }
        let mut saved = self.support.borrow_mut();
        if let Some(original) = saved.get(id) {
            if original != record {
                return Err(BackendError("support ID conflict".into()));
            }
        } else {
            saved.insert(id.into(), record.clone());
        }
        if fault == Some(Fault::AfterWrite) {
            return Err(BackendError("support lost acknowledgement".into()));
        }
        Ok(())
    }
    fn load_operation(
        &self,
        id: &str,
    ) -> Result<Option<behavior_store::recovery::RecoveryRecord>, BackendError> {
        Ok(self.support.borrow().get(id).cloned())
    }
}
use behavior_store::documents::{
    EntityKey, EntityVersion, Genesis, Head, RefChange, TransitionRecord,
};
use behavior_store::{BackendError, CasOutcome, RefEdge};
macro_rules! shared_reads {
    ($(fn $name:ident(&self $(,$arg:ident:$ty:ty)*) -> $ret:ty;)*) => {
        $(fn $name(&self $(,$arg:$ty)*) -> $ret {self.inner.borrow().$name($($arg),*)})*
    }
}
impl Backend for Shared {
    shared_reads! {
        fn genesis(&self)->Result<Option<Genesis>,BackendError>;
        fn head(&self)->Result<Option<Head>,BackendError>;
        fn version_at(&self,k:&EntityKey,p:u64)->Result<Option<EntityVersion>,BackendError>;
        fn version(&self,k:&EntityKey,r:u64)->Result<Option<EntityVersion>,BackendError>;
        fn record(&self,p:u64)->Result<Option<TransitionRecord>,BackendError>;
        fn removed_at(&self,k:&EntityKey)->Result<Option<u64>,BackendError>;
        fn incoming_at(&self,k:&EntityKey,p:u64)->Result<Vec<RefEdge>,BackendError>;
        fn keys_at(&self,t:&str,p:u64)->Result<Vec<EntityKey>,BackendError>;
        fn keys_by_field_at(&self,t:&str,f:&str,v:&serde_json::Value,p:u64)->Result<Option<Vec<EntityKey>>,BackendError>;
    }
    fn create(
        &mut self,
        g: &Genesis,
        h: &Head,
        v: &[EntityVersion],
        r: &[RefChange],
    ) -> Result<(), BackendError> {
        self.inner.borrow_mut().create(g, h, v, r)
    }
    fn commit(
        &mut self,
        e: &str,
        v: &[EntityVersion],
        r: &[EntityKey],
        f: &[RefChange],
        t: &TransitionRecord,
        h: &Head,
    ) -> Result<CasOutcome, BackendError> {
        self.calls.set(self.calls.get() + 1);
        let fault = self.fault.take();
        if fault == Some(Fault::BeforeWrite) {
            return Err(BackendError("before write".into()));
        }
        let result = self.inner.borrow_mut().commit(e, v, r, f, t, h)?;
        if fault == Some(Fault::AfterWrite) && result == CasOutcome::Applied {
            return Err(BackendError("lost acknowledgement".into()));
        }
        Ok(result)
    }
}
#[test]
fn later_writer_does_not_hide_original_acceptance_or_allow_stale_continuation() {
    let m = common::accounts();
    let backend = Shared::new();
    let alias = backend.clone();
    let mut a = Store::create(
        backend,
        &m,
        behavior_store::store::genesis_for(&m, EvidencePolicy::none(), common::accounts_seed()),
    )
    .unwrap();
    let mut b = Store::open(alias.clone()).unwrap();
    let origin = a.history_at(0).unwrap();
    let req = request(&m, "a1");
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    let mut session = Session::open(
        &mut a,
        &m,
        establishment(&origin, &origin, &m, &modules, &migrations),
    )
    .unwrap();
    let original = session
        .prepare(&req, common::T0, None)
        .unwrap()
        .to_json_string();
    alias.fault.set(Some(Fault::AfterWrite));
    assert!(session.commit().is_err());
    let next = b
        .invoke(&m, &req, common::T0, None, None)
        .unwrap()
        .bundle
        .unwrap();
    b.commit(&m, &next.evaluated_state, &next).unwrap();
    assert_eq!(b.current().unwrap().position, 2);
    let before = alias.calls.get();
    let recovered = session.retry_pending().unwrap();
    assert!(recovered.publication.already);
    assert_eq!(recovered.history.position, 1);
    assert!(!recovered.continuation_current);
    assert_eq!(alias.calls.get(), before);
    let mut output = Vec::new();
    session.deliver(&mut output).unwrap();
    assert_eq!(output, original.as_bytes());
    assert_eq!(session.status(), SessionStatus::Quarantined);
    assert!(session.prepare(&req, common::T0, None).is_err());
}
#[test]
fn changed_parent_before_first_commit_never_publishes_the_prepared_candidate() {
    let m = common::accounts();
    let backend = Shared::new();
    let alias = backend.clone();
    let mut a = Store::create(
        backend,
        &m,
        behavior_store::store::genesis_for(&m, EvidencePolicy::none(), common::accounts_seed()),
    )
    .unwrap();
    let mut b = Store::open(alias.clone()).unwrap();
    let origin = a.history_at(0).unwrap();
    let req = request(&m, "a1");
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    let mut session = Session::open(
        &mut a,
        &m,
        establishment(&origin, &origin, &m, &modules, &migrations),
    )
    .unwrap();
    session.prepare(&req, common::T0, None).unwrap();
    let next = b
        .invoke(&m, &req, common::T0, None, None)
        .unwrap()
        .bundle
        .unwrap();
    b.commit(&m, &next.evaluated_state, &next).unwrap();
    let before = alias.calls.get();
    assert!(session.commit().is_err());
    assert_eq!(alias.calls.get(), before);
    assert_eq!(session.status(), SessionStatus::Quarantined);
    assert!(session.retry_pending().is_err());
    assert_eq!(b.current().unwrap().position, 1);
}
struct PartialSink {
    prefix: Vec<u8>,
}
impl Write for PartialSink {
    fn write(&mut self, bytes: &[u8]) -> io::Result<usize> {
        if self.prefix.is_empty() {
            let n = bytes.len().min(3);
            self.prefix.extend_from_slice(&bytes[..n]);
            Ok(n)
        } else {
            Err(io::Error::other("partial output fault"))
        }
    }
    fn flush(&mut self) -> io::Result<()> {
        Ok(())
    }
}
#[test]
fn partial_output_can_be_retried_on_a_fresh_sink_without_another_commit() {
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
        let original = session
            .prepare(&req, common::T0, None)
            .unwrap()
            .to_json_string();
        let accepted = session.commit().unwrap();
        let mut partial = PartialSink { prefix: Vec::new() };
        let failure = session.deliver(&mut partial).unwrap_err();
        assert_eq!(partial.prefix, &original.as_bytes()[..3]);
        assert_eq!(failure.confirmed.unwrap().history, accepted.history);
        let mut fresh = Vec::new();
        session.deliver(&mut fresh).unwrap();
        assert_eq!(fresh, original.as_bytes());
    }
    assert_eq!(s.current().unwrap().position, 1);
    assert!(s.backend().record(2).unwrap().is_none());
}

// Same structural legacy evidence shape as the historical migration contract.
// This fixture is not an authenticated v2 proof or a source certificate.
fn migration_history(
    with_evidence: bool,
) -> (
    Store<InMemoryBackend>,
    Module,
    Module,
    behavior_core::migration::Migration,
    Option<behavior_store::documents::Evidence>,
    HistoryRef,
) {
    use behavior_verify::governance::authorize_migration;
    use behavior_verify::hashing::{TAG_VERIFICATION, document_hash};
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
        behavior_store::documents::SeedEntity {
            entity: "Customer".into(),
            value: json!({"id":"c1","name":"Ada","email":"a@x"}),
        },
        behavior_store::documents::SeedEntity {
            entity: "Culture".into(),
            value: json!({"id":"k1","medium":"WPM","status":"ACTIVE","ph":7,"legacy_code":"L1","price":"1.50","fee":"0.1235"}),
        },
    ];
    let mut store = Store::create(
        InMemoryBackend::new(),
        &source,
        behavior_store::store::genesis_for(&source, EvidencePolicy::none(), seed),
    )
    .unwrap();
    let origin = store.history_at(0).unwrap();
    let evidence=with_evidence.then(|| {
        let mut att=json!({"attestation_version":"1","subject":"migration","migration_hash":migration.hash(),
            "source":migration.source_schema(),"target":migration.target_schema(),"profile":{"hash":"sha256:00"},
            "verifier_version":behavior_verify::VERIFIER_VERSION,"result":"verified","checks":[],"findings":[]});
        att["hash"]=json!(document_hash(TAG_VERIFICATION,&att).unwrap());
        let policy=common::read(&common::fixtures().join("governance/require_verified.json"));
        let auth=authorize_migration(&policy,&migration,&behavior_store::documents::data_version(&store.store_id().unwrap(),&store.current().unwrap()),
            Some(&att.to_string()),&[],&[],"2026-10-02T10:00:00Z").unwrap();
        assert_eq!(auth.decision,"allow");
        behavior_store::documents::Evidence{authorization:auth.value,execution_policy:None,attestation:Some(att),waivers:vec![]}
    });
    store
        .migrate(
            &migration,
            &source,
            &target,
            "2026-10-02T10:00:00Z",
            evidence.clone(),
        )
        .unwrap();
    (store, source, target, migration, evidence, origin)
}
#[test]
fn legacy_authorized_migration_needs_external_support_without_changing_its_identity() {
    let (mut store, source, target, migration, evidence, origin) = migration_history(true);
    let head = store.current_history().unwrap();
    let event = store.backend().record(1).unwrap().unwrap();
    assert!(event.migration.as_ref().unwrap().evidence.is_none());
    let modules = BTreeMap::new();
    let migrations = BTreeMap::from([(
        migration.hash().to_string(),
        (migration, source.clone(), target.clone()),
    )]);
    // Ordinary historical execution is readable, but the stronger audit must
    // distinguish evidence absent from the archive from evidence checked.
    assert!(
        behavior_store::replay::replay_behavior_with(
            &store,
            &modules,
            &migrations,
            &origin.state_ref(),
            &head.state_ref()
        )
        .ok
    );
    let error = Session::open(
        &mut store,
        &target,
        establishment(&origin, &head, &source, &modules, &migrations),
    )
    .err()
    .unwrap();
    assert_eq!(error.code(), "SESSION_ARCHIVED_EVIDENCE_REQUIRED");
    let packages = BTreeMap::from([(event.hash().unwrap(), evidence.unwrap())]);
    let mut inputs = establishment(&origin, &head, &source, &modules, &migrations);
    inputs.legacy_migration_evidence = Some(&packages);
    let session = Session::open(&mut store, &target, inputs).unwrap();
    assert_eq!(session.history(), &head);
    drop(session);
    assert_eq!(store.backend().record(1).unwrap().unwrap(), event);
}
#[test]
fn wrong_event_key_or_corrupt_legacy_support_cannot_establish_authority() {
    let (mut store, source, target, migration, evidence, origin) = migration_history(true);
    let head = store.current_history().unwrap();
    let hash = store.backend().record(1).unwrap().unwrap().hash().unwrap();
    let modules = BTreeMap::new();
    let migrations = BTreeMap::from([(
        migration.hash().to_string(),
        (migration, source.clone(), target.clone()),
    )]);
    let wrong = BTreeMap::from([("unrelated-event".into(), evidence.clone().unwrap())]);
    let mut inputs = establishment(&origin, &head, &source, &modules, &migrations);
    inputs.legacy_migration_evidence = Some(&wrong);
    assert_eq!(
        Session::open(&mut store, &target, inputs)
            .err()
            .unwrap()
            .code(),
        "SESSION_ARCHIVED_EVIDENCE_REQUIRED"
    );
    let mut corrupt = evidence.unwrap();
    corrupt.authorization["data_version"] = json!("another-parent");
    let packages = BTreeMap::from([(hash, corrupt)]);
    let mut inputs = establishment(&origin, &head, &source, &modules, &migrations);
    inputs.legacy_migration_evidence = Some(&packages);
    assert!(Session::open(&mut store, &target, inputs).is_err());
    assert_eq!(store.current_history().unwrap(), head);
}
#[test]
fn unsigned_legacy_migration_under_none_policy_needs_no_invented_evidence() {
    let (mut store, source, target, migration, _, origin) = migration_history(false);
    let head = store.current_history().unwrap();
    let modules = BTreeMap::new();
    let migrations = BTreeMap::from([(
        migration.hash().to_string(),
        (migration, source.clone(), target.clone()),
    )]);
    let session = Session::open(
        &mut store,
        &target,
        establishment(&origin, &head, &source, &modules, &migrations),
    )
    .unwrap();
    assert_eq!(session.history(), &head);
}

use behavior_verify::governance::trusted::{
    AuthorizationContextV2, EvidencePolicyV2, EvidenceV2, ExecutionPolicyV2, GovernanceCandidate,
    GovernanceSubject, authorize_trusted, sign_authorization,
};
struct Authority {
    execution: ExecutionPolicyV2,
    policy: EvidencePolicyV2,
    context: AuthorizationContextV2,
}
impl Authority {
    fn new() -> Self {
        let fixture =
            |name: &str| common::read(&common::fixtures().join("governance-v2").join(name));
        let execution = ExecutionPolicyV2::from_json(&fixture("policy-none.json")).unwrap();
        let mut raw: serde_json::Value =
            serde_json::from_str(&fixture("evidence-policy.json")).unwrap();
        raw["execution_policies"] = json!([execution.hash()]);
        let policy = EvidencePolicyV2::from_json(&raw.to_string()).unwrap();
        let context =
            AuthorizationContextV2::from_json(&fixture("context-unbound.json"), &execution)
                .unwrap();
        Self {
            execution,
            policy,
            context,
        }
    }
    fn sign(&self, module: &Module, candidate: &GovernanceCandidate) -> EvidenceV2 {
        let seed = common::read(&common::fixtures().join("governance-v2/authorizer.seed"));
        let issuer = behavior_verify::governance::trusted::signing_key_id(seed.trim()).unwrap();
        let authorization = authorize_trusted(
            &GovernanceSubject::Module(module),
            candidate,
            &self.policy,
            &self.execution,
            &[],
            &issuer,
            &self.context,
        )
        .unwrap();
        let signed = sign_authorization(&authorization, seed.trim()).unwrap();
        EvidenceV2::from_json(
            &json!({"format":"behavior.evidence.v2",
            "execution_policy":self.execution.as_json(),"authorization":signed.as_json(),
            "verifications":[],"waivers":[],"waiver_signatures":[]})
            .to_string(),
        )
        .unwrap()
    }
}
fn command_request(recipient: &str) -> RequestedInvocation {
    let (request, errors) = RequestedInvocation::decode(
        &json!({
            "format":"behavior.invocation.v1", "capability":"receipt", "bindings":{},
            "input":{"recipient":recipient}, "context":{}
        })
        .to_string(),
    )
    .unwrap();
    assert!(errors.is_empty());
    request.unwrap()
}
fn authorized_store(module: &Module, authority: &Authority) -> (Store<Shared>, Shared) {
    let backend = Shared::new();
    let alias = backend.clone();
    let store = Store::create(
        backend,
        module,
        behavior_store::store::genesis_v2_for(module, authority.policy.clone(), vec![]).unwrap(),
    )
    .unwrap();
    (store, alias)
}
#[test]
fn required_trusted_authority_is_not_bypassed_by_session() {
    let m = commands::module(true, true);
    let authority = Authority::new();
    let (mut store, alias) = authorized_store(&m, &authority);
    let origin = store.current_history().unwrap();
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    let mut session = Session::open(
        &mut store,
        &m,
        establishment(&origin, &origin, &m, &modules, &migrations),
    )
    .unwrap();
    session
        .prepare(&command_request("same"), commands::NOW, None)
        .unwrap();
    assert!(session.commit().is_err());
    assert_eq!(session.status(), SessionStatus::Quarantined);
    assert_eq!(alias.calls.get(), 0);
    assert_eq!(alias.head().unwrap().unwrap().state_ref.position, 0);
}
#[test]
fn signed_candidate_rejects_other_payload_and_preserves_duplicate_occurrences() {
    let m = commands::module(true, true);
    let authority = Authority::new();
    let (mut store, _) = authorized_store(&m, &authority);
    let origin = store.current_history().unwrap();
    let other = store
        .invoke(&m, &command_request("different"), commands::NOW, None, None)
        .unwrap()
        .bundle
        .unwrap();
    let wrong = authority.sign(&m, &other.governance_candidate().unwrap());
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    {
        let mut session = Session::open(
            &mut store,
            &m,
            establishment(&origin, &origin, &m, &modules, &migrations),
        )
        .unwrap();
        let original = session
            .prepare(&command_request("same"), commands::NOW, None)
            .unwrap()
            .to_json_string();
        assert!(
            session
                .attach_authorization(&wrong, &authority.context)
                .is_err()
        );
        assert_eq!(session.status(), SessionStatus::Prepared);
        let evidence = authority.sign(&m, &session.pending_candidate().unwrap());
        session
            .attach_authorization(&evidence, &authority.context)
            .unwrap();
        session.commit().unwrap();
        let mut bytes = Vec::new();
        session.deliver(&mut bytes).unwrap();
        assert_eq!(bytes, original.as_bytes());
    }
    let head = store.current_history().unwrap();
    assert_eq!(head.state, origin.state);
    assert_ne!(head.record, origin.record);
    let page = store
        .commands_since(&commands::request(&origin, Some(&head), 256))
        .unwrap();
    assert_eq!(page.items().len(), 3);
    let ids: std::collections::BTreeSet<_> = page
        .items()
        .iter()
        .map(|item| item.command_occurrence_id())
        .collect();
    assert_eq!(ids.len(), 3);
    let modules = BTreeMap::from([(m.behavior_version(), m.clone())]);
    assert!(
        Session::open(
            &mut store,
            &m,
            establishment(&origin, &head, &m, &modules, &migrations)
        )
        .is_ok()
    );
}
#[test]
fn trusted_original_is_frozen_across_prewrite_and_lost_ack_recovery() {
    for fault in [Fault::BeforeWrite, Fault::AfterWrite] {
        let m = commands::module(true, true);
        let authority = Authority::new();
        let (mut store, alias) = authorized_store(&m, &authority);
        let origin = store.current_history().unwrap();
        let modules = BTreeMap::new();
        let migrations = BTreeMap::new();
        {
            let mut session = Session::open(
                &mut store,
                &m,
                establishment(&origin, &origin, &m, &modules, &migrations),
            )
            .unwrap();
            session
                .prepare(&command_request("same"), commands::NOW, None)
                .unwrap();
            let evidence = authority.sign(&m, &session.pending_candidate().unwrap());
            session
                .attach_authorization(&evidence, &authority.context)
                .unwrap();
            alias.fault.set(Some(fault));
            assert!(session.commit().is_err());
            assert!(
                session
                    .attach_authorization(&evidence, &authority.context)
                    .is_err()
            );
            assert!(
                session
                    .prepare(&command_request("different"), commands::NOW, None)
                    .is_err()
            );
            let recovered = session.retry_pending().unwrap();
            assert_eq!(recovered.publication.already, fault == Fault::AfterWrite);
            session.deliver(&mut Vec::new()).unwrap();
        }
        assert_eq!(store.current().unwrap().position, 1);
        assert_eq!(
            store
                .commands_since(&commands::request(&origin, None, 256))
                .unwrap()
                .items()
                .len(),
            3
        );
        assert!(store.backend().record(2).unwrap().is_none());
    }
}

#[test]
fn uncertain_support_publication_blocks_all_commits_until_the_same_record_is_durable() {
    for fault in [Fault::BeforeWrite, Fault::AfterWrite] {
        let m = commands::module(true, true);
        let authority = Authority::new();
        let (mut store, alias) = authorized_store(&m, &authority);
        let origin = store.current_history().unwrap();
        let modules = BTreeMap::new();
        let migrations = BTreeMap::new();
        let mut session = Session::open(
            &mut store,
            &m,
            establishment(&origin, &origin, &m, &modules, &migrations),
        )
        .unwrap();
        session
            .prepare(&command_request("same"), commands::NOW, None)
            .unwrap();
        let evidence = authority.sign(&m, &session.pending_candidate().unwrap());
        session
            .attach_authorization(&evidence, &authority.context)
            .unwrap();
        alias.support_fault.set(Some(fault));
        assert!(session.commit_with_recovery("frozen").is_err());
        assert_eq!(session.status(), SessionStatus::Quarantined);
        assert_eq!(alias.calls.get(), 0);
        assert!(
            session
                .attach_authorization(&evidence, &authority.context)
                .is_err()
        );
        assert!(session.commit().is_err());
        assert!(session.retry_pending().is_err());
        assert!(session.commit_with_recovery("replacement").is_err());
        session.commit_with_recovery("frozen").unwrap();
        assert_eq!(alias.calls.get(), 1);
        session.deliver(&mut Vec::new()).unwrap();
    }
}
#[test]
fn signed_support_recovers_the_original_context_and_duplicate_commands() {
    let m = commands::module(true, true);
    let authority = Authority::new();
    let (mut store, alias) = authorized_store(&m, &authority);
    let origin = store.current_history().unwrap();
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    let (original, accepted) = {
        let mut session = Session::open(
            &mut store,
            &m,
            establishment(&origin, &origin, &m, &modules, &migrations),
        )
        .unwrap();
        let original = session
            .prepare(&command_request("same"), commands::NOW, None)
            .unwrap()
            .to_json_string();
        let evidence = authority.sign(&m, &session.pending_candidate().unwrap());
        session
            .attach_authorization(&evidence, &authority.context)
            .unwrap();
        (original, session.commit_with_recovery("signed").unwrap())
    };
    drop(store);
    let mut store = Store::open(alias.clone()).unwrap();
    let modules = BTreeMap::from([(m.behavior_version(), m.clone())]);
    let calls = alias.calls.get();
    {
        let mut session = Session::recover(
            &mut store,
            &m,
            establishment(&origin, &accepted.history, &m, &modules, &migrations),
            "signed",
        )
        .unwrap();
        assert_eq!(
            session.confirmed().unwrap().publication.evidence_trust,
            Some("authenticated")
        );
        let mut bytes = Vec::new();
        session.deliver(&mut bytes).unwrap();
        assert_eq!(bytes, original.as_bytes());
    }
    assert_eq!(alias.calls.get(), calls);
    assert_eq!(
        store
            .commands_since(&commands::request(&origin, None, 256))
            .unwrap()
            .items()
            .len(),
        3
    );
}

#[test]
fn noncommitting_support_uncertainty_freezes_original_without_acceptance() {
    for support_fault in [Fault::BeforeWrite, Fault::AfterWrite] {
        for denied_action in [false, true] {
            let m = common::accounts();
            let backend = Shared::new();
            let alias = backend.clone();
            let mut store = Store::create(
                backend,
                &m,
                behavior_store::store::genesis_for(
                    &m,
                    EvidencePolicy::none(),
                    common::accounts_seed(),
                ),
            )
            .unwrap();
            let origin = store.current_history().unwrap();
            let mut raw = request(&m, if denied_action { "a1" } else { "missing" }).as_json();
            if denied_action {
                raw["input"]["amount"] = json!("-1.00");
            }
            let requested = RequestedInvocation::decode(&raw.to_string())
                .unwrap()
                .0
                .unwrap();
            let modules = BTreeMap::new();
            let migrations = BTreeMap::new();
            {
                let mut session = Session::open(
                    &mut store,
                    &m,
                    establishment(&origin, &origin, &m, &modules, &migrations),
                )
                .unwrap();
                let record = session.prepare(&requested, common::T0, None).unwrap();
                if denied_action {
                    assert_eq!(record.inner_record().unwrap()["result"], "DENY");
                }
                let bytes = record.to_json_string();
                alias.support_fault.set(Some(support_fault));
                assert!(session.retain_observation("frozen-observation").is_err());
                assert_eq!(session.status(), SessionStatus::Quarantined);
                assert!(session.confirmed().is_none());
                assert!(session.prepare(&requested, common::T0, None).is_err());
                assert!(session.commit().is_err());
                assert!(session.retry_pending().is_err());
                assert!(session.retain_observation("different-id").is_err());
                session.retain_observation("frozen-observation").unwrap();
                assert_eq!(session.status(), SessionStatus::ObservationUndelivered);
                assert!(session.prepare(&requested, common::T0, None).is_err());
                assert!(
                    session
                        .deliver(&mut Vec::new())
                        .unwrap_err()
                        .confirmed
                        .is_none()
                );
                for flush in [false, true] {
                    let error = session
                        .deliver_observation(&mut FailingSink { flush })
                        .unwrap_err();
                    assert!(error.confirmed.is_none());
                    assert_eq!(session.status(), SessionStatus::ObservationUndelivered);
                    assert_eq!(session.observation().unwrap().to_json_string(), bytes);
                }
                let mut delivered = Vec::new();
                session.deliver_observation(&mut delivered).unwrap();
                assert_eq!(delivered, bytes.as_bytes());
                assert_eq!(session.status(), SessionStatus::Ready);
                assert!(session.confirmed().is_none());
                assert!(session.retain_observation("delivered-again").is_err());
            }
            assert_eq!(alias.calls.get(), 0);
            assert_eq!(alias.support.borrow().len(), 1);
            assert_eq!(store.current_history().unwrap(), origin);
            assert!(store.backend().record(1).unwrap().is_none());
        }
    }
}

#[test]
fn allowed_actions_and_noncommitting_support_keep_separate_authority_in_one_namespace() {
    let m = common::accounts();
    let backend = Shared::new();
    let alias = backend.clone();
    let mut store = Store::create(
        backend,
        &m,
        behavior_store::store::genesis_for(&m, EvidencePolicy::none(), common::accounts_seed()),
    )
    .unwrap();
    let origin = store.current_history().unwrap();
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    {
        let mut session = Session::open(
            &mut store,
            &m,
            establishment(&origin, &origin, &m, &modules, &migrations),
        )
        .unwrap();
        session
            .prepare(&request(&m, "missing"), common::T0, None)
            .unwrap();
        session.retain_observation("shared-id").unwrap();
        session.deliver_observation(&mut Vec::new()).unwrap();
        session
            .prepare(&request(&m, "a1"), common::T0, None)
            .unwrap();
        assert_eq!(session.status(), SessionStatus::Prepared);
        assert!(
            session
                .retain_observation("allowed-is-not-observation")
                .is_err()
        );
        assert!(session.deliver_observation(&mut Vec::new()).is_err());
        assert_eq!(session.status(), SessionStatus::Prepared);
        assert!(session.commit_with_recovery("shared-id").is_err());
        assert_eq!(session.status(), SessionStatus::Quarantined);
        assert!(session.retry_pending().is_err());
    }
    assert_eq!(alias.calls.get(), 0);
    assert_eq!(alias.support.borrow().len(), 1);
    assert_eq!(store.current_history().unwrap(), origin);
}

#[test]
fn live_observation_delivery_never_continues_from_a_parent_advanced_by_another_writer() {
    let m = common::accounts();
    let backend = Shared::new();
    let alias = backend.clone();
    let mut store = Store::create(
        backend,
        &m,
        behavior_store::store::genesis_for(&m, EvidencePolicy::none(), common::accounts_seed()),
    )
    .unwrap();
    let mut other = Store::open(alias.clone()).unwrap();
    let origin = store.current_history().unwrap();
    let modules = BTreeMap::new();
    let migrations = BTreeMap::new();
    {
        let mut session = Session::open(
            &mut store,
            &m,
            establishment(&origin, &origin, &m, &modules, &migrations),
        )
        .unwrap();
        let original = session
            .prepare(&request(&m, "missing"), common::T0, None)
            .unwrap()
            .to_json_string();
        session.retain_observation("old-observation").unwrap();
        let bundle = other
            .invoke(&m, &request(&m, "a1"), common::T0, None, None)
            .unwrap()
            .bundle
            .unwrap();
        other.commit(&m, &bundle.evaluated_state, &bundle).unwrap();
        let before = alias.calls.get();
        let mut delivered = Vec::new();
        session.deliver_observation(&mut delivered).unwrap();
        assert_eq!(delivered, original.as_bytes());
        assert_eq!(session.status(), SessionStatus::Quarantined);
        assert!(session.confirmed().is_none());
        assert!(
            session
                .prepare(&request(&m, "a1"), common::T0, None)
                .is_err()
        );
        assert_eq!(alias.calls.get(), before);
    }
    assert_eq!(store.current().unwrap().position, 1);
    assert!(store.backend().record(2).unwrap().is_none());
}
#[test]
fn establishment_rejects_another_valid_branch_with_the_same_state_and_position() {
    let m = common::accounts();
    let mut left = common::accounts_store();
    let mut right = common::accounts_store();
    let origin = left.current_history().unwrap();
    assert_eq!(right.current_history().unwrap(), origin);
    let requested = request(&m, "a1");
    for (store, time) in [
        (&mut left, common::T0),
        (&mut right, "2026-09-27T12:00:01Z"),
    ] {
        let invocation = store.invoke(&m, &requested, time, None, None).unwrap();
        let bundle = invocation.bundle.unwrap();
        store.commit(&m, &bundle.evaluated_state, &bundle).unwrap();
    }
    let left_head = left.current_history().unwrap();
    let right_head = right.current_history().unwrap();
    assert_eq!(left_head.state_ref(), right_head.state_ref());
    assert_ne!(left_head.record, right_head.record);
    let modules = BTreeMap::from([(m.behavior_version(), m.clone())]);
    let migrations = BTreeMap::new();
    let error = Session::open(
        &mut left,
        &m,
        establishment(&origin, &right_head, &m, &modules, &migrations),
    )
    .err()
    .unwrap();
    assert!(matches!(
        error,
        behavior_store::documents::StoreError::Contract {
            code: "SESSION_HISTORY_MISMATCH",
            ..
        }
    ));
    assert_eq!(left.current_history().unwrap(), left_head);
    assert!(left.backend().record(2).unwrap().is_none());
    for (store, head) in [(&mut left, &left_head), (&mut right, &right_head)] {
        let session = Session::open(
            store,
            &m,
            establishment(&origin, head, &m, &modules, &migrations),
        )
        .unwrap();
        assert_eq!(session.status(), SessionStatus::Ready);
        assert_eq!(session.history(), head);
    }
}

#[test]
fn signed_recovery_requires_exact_current_source_to_retry_an_unaccepted_original() {
    use behavior_store::documents::StoreError;

    let source = commands::module(true, true);
    let mut wire: serde_json::Value =
        serde_json::from_str(&behavior_core::serialize::to_wire_json(&source)).unwrap();
    wire["actions"][0]["loc"] = json!({"file":"relocated-receipt.beh","line":71});
    let relocated = behavior_core::admit(&wire.to_string()).unwrap();
    assert_eq!(relocated.behavior_version(), source.behavior_version());
    assert_ne!(
        behavior_core::serialize::to_wire_json(&relocated),
        behavior_core::serialize::to_wire_json(&source),
    );
    let authority = Authority::new();
    let modules = BTreeMap::from([(source.behavior_version(), source.clone())]);
    let migrations = BTreeMap::new();

    for fault in [Fault::BeforeWrite, Fault::AfterWrite] {
        let (mut store, backend) = authorized_store(&source, &authority);
        let origin = store.current_history().unwrap();
        let (original, diagnostics) = {
            let mut session = Session::open(
                &mut store,
                &source,
                establishment(&origin, &origin, &source, &modules, &migrations),
            )
            .unwrap();
            let observation = session
                .prepare(&command_request("same"), commands::NOW, None)
                .unwrap();
            let original = observation.to_json_string();
            let diagnostics = observation.diagnostics().clone();
            let evidence = authority.sign(&source, &session.pending_candidate().unwrap());
            session
                .attach_authorization(&evidence, &authority.context)
                .unwrap();
            backend.fault.set(Some(fault));
            assert!(session.commit_with_recovery("source-bound").is_err());
            (original, diagnostics)
        };
        let head = store.current_history().unwrap();
        drop(store);
        let mut store = Store::open(backend.clone()).unwrap();
        let attempts = backend.calls.get();

        let recovered = Session::recover(
            &mut store,
            &relocated,
            establishment(&origin, &head, &source, &modules, &migrations),
            "source-bound",
        );
        if fault == Fault::BeforeWrite {
            match recovered {
                Err(StoreError::Contract {
                    code: "SESSION_HISTORY_MOVED",
                    ..
                }) => {}
                Err(error) => panic!("unexpected source-mismatch rejection: {error}"),
                Ok(recovered) => panic!(
                    "a relocated current source obtained retry authority: {:?}",
                    recovered.status()
                ),
            }
            assert_eq!(store.current_history().unwrap(), origin);
            assert_eq!(backend.calls.get(), attempts);

            let mut exact = Session::recover(
                &mut store,
                &source,
                establishment(&origin, &head, &source, &modules, &migrations),
                "source-bound",
            )
            .unwrap();
            let accepted = exact.retry_pending().unwrap();
            assert!(!accepted.publication.already);
            assert_eq!(accepted.publication.evidence_trust, Some("authenticated"));
            assert_eq!(exact.observation().unwrap().diagnostics(), &diagnostics);
            let mut delivered = Vec::new();
            exact.deliver(&mut delivered).unwrap();
            assert_eq!(delivered, original.as_bytes());
        } else {
            let mut exact = recovered.unwrap();
            let accepted = exact.confirmed().unwrap();
            assert_eq!(accepted.history, head);
            assert!(accepted.publication.already);
            assert_eq!(accepted.publication.evidence_trust, Some("authenticated"));
            assert_eq!(exact.observation().unwrap().diagnostics(), &diagnostics);
            let mut delivered = Vec::new();
            exact.deliver(&mut delivered).unwrap();
            assert_eq!(delivered, original.as_bytes());
            assert_eq!(backend.calls.get(), attempts);
        }
        let page = store
            .commands_since(&commands::request(&origin, None, 256))
            .unwrap();
        assert_eq!(page.items().len(), 3);
        assert_eq!(
            store.current_history().unwrap().position,
            origin.position + 1
        );
    }
}
