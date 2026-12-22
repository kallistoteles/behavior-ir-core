//! Checked runtime Session around the existing Store. This module does not
//! establish source certification, Q1, physical durability or latest-head authority.
use crate::documents::{CommitBundle, Evidence, HistoryRef, R, StoreError};
use crate::replay::Migrations;
use crate::{Backend, Committed, Store};
use behavior_core::invocation::{InvocationRecord, RequestedInvocation};
use behavior_core::semantic::module::Module;
use behavior_verify::governance::trusted::{
    AuthorizationContextV2, EvidenceV2, GovernanceCandidate,
};
use std::collections::BTreeMap;
use std::io::{self, Write};

mod migration;
pub use migration::MigrationSession;

pub struct Establishment<'a> {
    pub expected_origin: &'a HistoryRef,
    pub expected_head: &'a HistoryRef,
    pub origin_program: &'a Module,
    /// Modules keyed by behavior version, with optional per-event source
    /// entries as described by [`crate::replay::replay_behavior_with`].
    pub historical_modules: &'a BTreeMap<String, Module>,
    pub migrations: &'a Migrations,
    /// Legacy migration formats did not retain their complete evidence package.
    /// Supplemental packages are checked against the exact historical event.
    pub legacy_migration_evidence: Option<&'a BTreeMap<String, Evidence>>,
}
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum SessionStatus {
    Ready,
    Prepared,
    Quarantined,
    CommittedUndelivered,
    ObservationUndelivered,
}
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Confirmed {
    pub publication: Committed,
    pub history: HistoryRef,
    /// Actual stored event and current head were checked after acceptance.
    /// This is an observation, not a transferable authority token.
    pub continuation_current: bool,
}
#[derive(Debug, thiserror::Error)]
#[error("session delivery failed: {source}")]
pub struct DeliveryError {
    pub confirmed: Option<Box<Confirmed>>,
    #[source]
    pub source: io::Error,
}
struct Pending {
    parent: HistoryRef,
    bundle: CommitBundle,
    context: Option<AuthorizationContextV2>,
    frozen: bool,
    recovery_id: Option<String>,
}
pub struct Session<'s, 'p, B: Backend> {
    store: &'s mut Store<B>,
    program: &'p Module,
    history: HistoryRef,
    status: SessionStatus,
    observation: Option<InvocationRecord>,
    observation_parent: Option<HistoryRef>,
    observation_recovery_id: Option<String>,
    pending: Option<Pending>,
    confirmed: Option<Confirmed>,
}
fn contract(code: &'static str, message: impl Into<String>) -> StoreError {
    StoreError::Contract {
        code,
        message: message.into(),
    }
}
impl<'s, 'p, B: Backend> Session<'s, 'p, B> {
    pub fn open(
        store: &'s mut Store<B>,
        program: &'p Module,
        expected: Establishment<'_>,
    ) -> R<Self> {
        let _document_scope = store.document_scope();
        expected.expected_origin.validate()?;
        expected.expected_head.validate()?;
        if expected.expected_origin.position != 0
            || expected.expected_origin.store != expected.expected_head.store
        {
            return Err(contract(
                "SESSION_ORIGIN_INVALID",
                "an independently expected genesis origin is required",
            ));
        }
        if store.history_at(0)? != *expected.expected_origin
            || store.current_history()? != *expected.expected_head
        {
            return Err(contract(
                "SESSION_HISTORY_MISMATCH",
                "actual origin/head differs from the independently expected history",
            ));
        }
        // Genesis binds data/schema/policy, not an initial Behavior. This check
        // must execute even when replay has zero transitions.
        store.verify_session_origin(expected.origin_program, expected.expected_origin)?;
        let report = crate::replay::replay_behavior_with(
            store,
            expected.historical_modules,
            expected.migrations,
            &expected.expected_origin.state_ref(),
            &expected.expected_head.state_ref(),
        );
        if !report.ok {
            return Err(contract(
                "SESSION_PREFIX_INVALID",
                format!("historical reproduction failed: {:?}", report.divergence),
            ));
        }
        audit_legacy(store, &expected)?;
        // Finish at the immutable current subject so Store's private validity
        // cache is retained for that exact head, rather than the origin.
        store.export_seed_at(program, expected.expected_head)?;
        if store.current_history()? != *expected.expected_head {
            return Err(contract(
                "SESSION_HISTORY_MOVED",
                "the head changed during establishment",
            ));
        }
        Ok(Self {
            store,
            program,
            history: expected.expected_head.clone(),
            status: SessionStatus::Ready,
            observation: None,
            observation_parent: None,
            observation_recovery_id: None,
            pending: None,
            confirmed: None,
        })
    }
    pub fn status(&self) -> SessionStatus {
        self.status
    }
    pub fn history(&self) -> &HistoryRef {
        &self.history
    }
    pub fn observation(&self) -> Option<&InvocationRecord> {
        self.observation.as_ref()
    }
    pub fn confirmed(&self) -> Option<&Confirmed> {
        self.confirmed.as_ref()
    }
    /// Consumes a ready checked Session into one original migration operation.
    /// An error releases the Store borrow and requires fresh establishment.
    pub fn prepare_migration(
        self,
        target: &Module,
        migration: &behavior_core::migration::Migration,
        commit_time: &str,
    ) -> R<MigrationSession<'s, 'p, B>> {
        MigrationSession::prepare(self, target, migration, commit_time)
    }
    fn require_current(&mut self) -> R<()> {
        match self.store.current_history() {
            Ok(actual) if actual == self.history => Ok(()),
            Ok(_) => {
                self.status = SessionStatus::Quarantined;
                Err(contract(
                    "SESSION_HISTORY_MOVED",
                    "the established exact parent is no longer current",
                ))
            }
            Err(error) => {
                self.status = SessionStatus::Quarantined;
                Err(error)
            }
        }
    }
    fn begin_prepare(&mut self) -> R<HistoryRef> {
        if self.status != SessionStatus::Ready {
            return Err(contract(
                "SESSION_NOT_READY",
                "finish or recover the pending operation first",
            ));
        }
        self.require_current()?;
        Ok(self.history.clone())
    }
    pub fn prepare(
        &mut self,
        requested: &RequestedInvocation,
        commit_time: &str,
        evidence: Option<Evidence>,
    ) -> R<&InvocationRecord> {
        let _document_scope = self.store.document_scope();
        let parent = self.begin_prepare()?;
        let invocation = self.store.invoke(
            self.program,
            requested,
            commit_time,
            evidence,
            Some(&parent.state_ref()),
        );
        self.finish_prepare(parent, invocation)
    }
    /// Prepares a raw host invocation through the existing Core decoder and
    /// the same exact-parent/status protocol as decoded requests.
    pub fn prepare_document(
        &mut self,
        text: &str,
        commit_time: &str,
        evidence: Option<Evidence>,
    ) -> R<&InvocationRecord> {
        let _document_scope = self.store.document_scope();
        let parent = self.begin_prepare()?;
        let invocation = self.store.invoke_document(
            self.program,
            text,
            commit_time,
            evidence,
            Some(&parent.state_ref()),
        );
        self.finish_prepare(parent, invocation)
    }
    /// Prepares a raw capability intent using the existing Store semantics.
    /// Context is supplied by the host; intent metadata remains in the exact
    /// response. This does not commit or change the authorization policy.
    pub fn prepare_intent(
        &mut self,
        text: &str,
        context: &serde_json::Value,
        commit_time: &str,
    ) -> R<&InvocationRecord> {
        let _document_scope = self.store.document_scope();
        let parent = self.begin_prepare()?;
        let invocation = self.store.invoke_intent(
            self.program,
            text,
            context,
            commit_time,
            Some(&parent.state_ref()),
        );
        self.finish_prepare(parent, invocation)
    }
    fn finish_prepare(
        &mut self,
        parent: HistoryRef,
        invocation: R<super::Invocation>,
    ) -> R<&InvocationRecord> {
        let invocation = match invocation {
            Ok(value) => value,
            Err(error) => {
                self.status = SessionStatus::Quarantined;
                return Err(error);
            }
        };
        self.require_current()?;
        if let Some(bundle) = &invocation.bundle
            && (bundle.evaluated_state != parent.state_ref()
                || (bundle.format == crate::documents::TAG_COMMIT_BUNDLE_V2
                    && bundle.evaluated_history.as_ref() != Some(&parent)))
        {
            self.status = SessionStatus::Quarantined;
            return Err(contract(
                "SESSION_PARENT_MISMATCH",
                "candidate differs from established exact parent",
            ));
        }
        self.confirmed = None;
        self.observation_parent = invocation.bundle.is_none().then(|| parent.clone());
        self.observation_recovery_id = None;
        self.observation = Some(invocation.record);
        self.pending = invocation.bundle.map(|bundle| Pending {
            parent,
            bundle,
            context: None,
            frozen: false,
            recovery_id: None,
        });
        self.status = if self.pending.is_some() {
            SessionStatus::Prepared
        } else {
            SessionStatus::Ready
        };
        self.observation
            .as_ref()
            .ok_or_else(|| contract("SESSION_OBSERVATION_MISSING", "no invocation observation"))
    }
    pub fn pending_candidate(&self) -> R<GovernanceCandidate> {
        let _document_scope = self.store.document_scope();
        self.pending
            .as_ref()
            .ok_or_else(|| contract("SESSION_NO_PENDING", "no prepared action"))?
            .bundle
            .governance_candidate()
    }
    pub fn attach_authorization(
        &mut self,
        evidence: &EvidenceV2,
        context: &AuthorizationContextV2,
    ) -> R<()> {
        let _document_scope = self.store.document_scope();
        if self.status != SessionStatus::Prepared {
            return Err(contract(
                "SESSION_NOT_PREPARED",
                "authorization can only attach before the first attempt",
            ));
        }
        let pending = self
            .pending
            .as_mut()
            .ok_or_else(|| contract("SESSION_NO_PENDING", "no prepared action"))?;
        if pending.frozen {
            return Err(contract(
                "SESSION_PENDING_FROZEN",
                "original commit material is frozen",
            ));
        }
        let bundle = pending.bundle.with_trusted_evidence(evidence)?;
        pending.bundle = bundle;
        pending.context = Some(context.clone());
        Ok(())
    }
    pub fn commit(&mut self) -> R<Confirmed> {
        let _document_scope = self.store.document_scope();
        if self.status != SessionStatus::Prepared {
            return Err(contract(
                "SESSION_NOT_PREPARED",
                "no unattempted prepared action",
            ));
        }
        self.require_current()?;
        self.attempt()
    }
    pub fn retry_pending(&mut self) -> R<Confirmed> {
        let _document_scope = self.store.document_scope();
        if self.status != SessionStatus::Quarantined
            || self.confirmed.is_some()
            || self.pending.as_ref().is_none_or(|p| !p.frozen)
        {
            return Err(contract(
                "SESSION_NO_RETRY",
                "no uncertain frozen original commit",
            ));
        }
        // Store's exact original idempotency check precedes current-head conflict.
        // A later writer must not prevent recovery of an already accepted event.
        self.attempt()
    }
    fn attempt(&mut self) -> R<Confirmed> {
        self.status = SessionStatus::Quarantined;
        let pending = self
            .pending
            .as_mut()
            .ok_or_else(|| contract("SESSION_NO_PENDING", "no prepared action"))?;
        pending.frozen = true;
        let publication = match &pending.context {
            Some(context) => self.store.commit_with_context(
                self.program,
                &pending.bundle.evaluated_state,
                &pending.bundle,
                context,
            ),
            None => self.store.commit(
                self.program,
                &pending.bundle.evaluated_state,
                &pending.bundle,
            ),
        }?;
        let parent = pending.parent.clone();
        Ok(self.accepted(&parent, publication))
    }
    fn accepted(&mut self, parent: &HistoryRef, publication: Committed) -> Confirmed {
        let history = HistoryRef {
            format: "behavior.history_ref.v1".into(),
            store: parent.store.clone(),
            state: publication.result_state.state.clone(),
            position: publication.result_state.position,
            record: publication.record_id.clone(),
        };
        // Acceptance remains known even if later reads fail or another writer advances.
        let event_matches = self
            .store
            .history_at(history.position)
            .is_ok_and(|actual| actual == history);
        let continuation_current = event_matches
            && self
                .store
                .current_history()
                .is_ok_and(|actual| actual == history);
        let confirmed = Confirmed {
            publication,
            history: history.clone(),
            continuation_current,
        };
        self.history = history;
        self.confirmed = Some(confirmed.clone());
        self.status = SessionStatus::CommittedUndelivered;
        confirmed
    }
    /// Delivers a durably retained read/refusal observation. No commit or
    /// acceptance receipt is created. Retry a failed write with a fresh sink.
    pub fn deliver_observation<W: Write>(&mut self, out: &mut W) -> Result<(), DeliveryError> {
        let fail = |source| DeliveryError {
            confirmed: None,
            source,
        };
        if self.status != SessionStatus::ObservationUndelivered || self.confirmed.is_some() {
            return Err(fail(io::Error::other(
                "no retained noncommitting observation",
            )));
        }
        let observation = self
            .observation
            .as_ref()
            .ok_or_else(|| fail(io::Error::other("missing original observation")))?;
        self.deliver_observation_bytes(out, observation.to_json_string().as_bytes())
    }
    fn deliver_observation_bytes<W: Write>(
        &mut self,
        out: &mut W,
        bytes: &[u8],
    ) -> Result<(), DeliveryError> {
        let fail = |source| DeliveryError {
            confirmed: None,
            source,
        };
        if self.status != SessionStatus::ObservationUndelivered || self.confirmed.is_some() {
            return Err(fail(io::Error::other(
                "no retained noncommitting observation",
            )));
        }
        out.write_all(bytes)
            .and_then(|()| out.flush())
            .map_err(fail)?;
        self.status = SessionStatus::Quarantined;
        if self.require_current().is_ok() {
            self.observation_parent = None;
            self.observation_recovery_id = None;
            self.status = SessionStatus::Ready;
        }
        Ok(())
    }

    /// Writes the original invocation bytes without a newline. Each retry needs
    /// a fresh message/sink: a failed sink may retain a partial prefix. Flush
    /// acknowledges the supplied sink, not filesystem durability or business I/O.
    pub fn deliver<W: Write>(&mut self, out: &mut W) -> Result<Confirmed, DeliveryError> {
        let fail = |confirmed: Option<Confirmed>, source: io::Error| DeliveryError {
            confirmed: confirmed.map(Box::new),
            source,
        };
        if self.status != SessionStatus::CommittedUndelivered {
            return Err(fail(
                self.confirmed.clone(),
                io::Error::other("no committed undelivered result"),
            ));
        }
        let confirmed = self
            .confirmed
            .clone()
            .ok_or_else(|| fail(None, io::Error::other("missing acceptance")))?;
        let observation = self.observation.as_ref().ok_or_else(|| {
            fail(
                Some(confirmed.clone()),
                io::Error::other("missing original observation"),
            )
        })?;
        let bytes = observation.to_json_string();
        self.deliver_committed_bytes(out, bytes.as_bytes())
    }
    fn deliver_committed_bytes<W: Write>(
        &mut self,
        out: &mut W,
        bytes: &[u8],
    ) -> Result<Confirmed, DeliveryError> {
        let fail = |confirmed: Option<Confirmed>, source| DeliveryError {
            confirmed: confirmed.map(Box::new),
            source,
        };
        if self.status != SessionStatus::CommittedUndelivered {
            return Err(fail(
                self.confirmed.clone(),
                io::Error::other("no committed undelivered result"),
            ));
        }
        let confirmed = self
            .confirmed
            .clone()
            .ok_or_else(|| fail(None, io::Error::other("missing acceptance")))?;
        out.write_all(bytes)
            .and_then(|()| out.flush())
            .map_err(|source| fail(Some(confirmed.clone()), source))?;
        self.status = SessionStatus::Quarantined;
        if confirmed.continuation_current
            && self
                .store
                .current_history()
                .is_ok_and(|actual| actual == self.history)
        {
            self.pending = None;
            self.status = SessionStatus::Ready;
        }
        Ok(confirmed)
    }
}

impl<'s, 'p, B: crate::recovery::RecoveryBackend> Session<'s, 'p, B> {
    /// Retains the exact prepared noncommitting response under an immutable ID.
    /// A support error freezes that response/ID; retry this method with the same
    /// ID. This method never publishes a Core event or establishes acceptance.
    pub fn retain_observation(&mut self, operation_id: &str) -> R<()> {
        let _document_scope = self.store.document_scope();
        crate::recovery::validate_id(operation_id)
            .map_err(|error| contract("SESSION_OPERATION_ID_INVALID", error.0))?;
        if self.pending.is_some()
            || self.confirmed.is_some()
            || !(self.status == SessionStatus::Ready
                || (self.status == SessionStatus::Quarantined
                    && self.observation_recovery_id.is_some()))
        {
            return Err(contract(
                "SESSION_NO_OBSERVATION",
                "no unattempted or uncertain noncommitting response",
            ));
        }
        if self
            .observation_recovery_id
            .as_deref()
            .is_some_and(|id| id != operation_id)
        {
            return Err(contract(
                "SESSION_OPERATION_ID_MISMATCH",
                "original operation ID is frozen",
            ));
        }
        let parent = self
            .observation_parent
            .as_ref()
            .ok_or_else(|| contract("SESSION_NO_OBSERVATION", "no noncommitting parent"))?
            .clone();
        if self.store.history_at(parent.position)? != parent {
            self.status = SessionStatus::Quarantined;
            return Err(contract(
                "SESSION_OPERATION_MISMATCH",
                "original observation parent differs",
            ));
        }
        let observation = self.observation.as_ref().ok_or_else(|| {
            contract(
                "SESSION_OBSERVATION_MISSING",
                "missing original observation",
            )
        })?;
        let (text, provenance) =
            self.store
                .capture_invocation_provenance(self.program, &parent, observation)?;
        let record = crate::recovery::RecoveryRecord {
            format: crate::recovery::OBSERVATION_FORMAT.into(),
            operation_id: operation_id.into(),
            parent,
            bundle: None,
            observation: text,
            context: None,
            provenance: Some(provenance),
        };
        self.observation_recovery_id = Some(operation_id.into());
        self.status = SessionStatus::Quarantined;
        self.store
            .backend()
            .save_operation(operation_id, &record)
            .map_err(super::backend_err)?;
        self.status = SessionStatus::ObservationUndelivered;
        Ok(())
    }

    /// Durably retains the original response and frozen commit support before
    /// any Store attempt. On support error, repeat this method with the same ID.
    /// Once Store was attempted, use retry_pending for that exact original.
    pub fn commit_with_recovery(&mut self, operation_id: &str) -> R<Confirmed> {
        let _document_scope = self.store.document_scope();
        crate::recovery::validate_id(operation_id)
            .map_err(|error| contract("SESSION_OPERATION_ID_INVALID", error.0))?;
        let pending = self
            .pending
            .as_mut()
            .ok_or_else(|| contract("SESSION_NO_PENDING", "no prepared action"))?;
        if pending.frozen
            || !matches!(
                self.status,
                SessionStatus::Prepared | SessionStatus::Quarantined
            )
            || (self.status == SessionStatus::Quarantined && pending.recovery_id.is_none())
        {
            return Err(contract(
                "SESSION_NOT_PREPARED",
                "no unattempted recoverable action",
            ));
        }
        if pending
            .recovery_id
            .as_deref()
            .is_some_and(|id| id != operation_id)
        {
            return Err(contract(
                "SESSION_OPERATION_ID_MISMATCH",
                "original operation ID is frozen",
            ));
        }
        // Refuse an unreconstructable response before freezing support or
        // publishing anything. Builder programs need not fit the wire parser.
        let observation = self.observation.as_ref().ok_or_else(|| {
            contract(
                "SESSION_OBSERVATION_MISSING",
                "missing original observation",
            )
        })?;
        let (original_text, provenance) =
            self.store
                .capture_invocation_provenance(self.program, &pending.parent, observation)?;
        pending.recovery_id = Some(operation_id.into());
        self.status = SessionStatus::Quarantined;
        let record = crate::recovery::RecoveryRecord {
            format: crate::recovery::FORMAT.into(),
            operation_id: operation_id.into(),
            parent: pending.parent.clone(),
            bundle: Some(pending.bundle.clone()),
            observation: original_text,
            context: pending
                .context
                .as_ref()
                .map(AuthorizationContextV2::as_json),
            provenance: Some(provenance),
        };
        self.store
            .backend()
            .save_operation(operation_id, &record)
            .map_err(super::backend_err)?;
        self.status = SessionStatus::Prepared;
        self.commit()
    }

    /// Reestablishes the expected prefix and checks original operation support.
    /// No persisted acceptance/validity flag is accepted. An accepted old result
    /// can be delivered even after later writers; an unaccepted retry needs its
    /// exact parent and current program. Historical programs are explicit inputs.
    pub fn recover(
        store: &'s mut Store<B>,
        program: &'p Module,
        expected: Establishment<'_>,
        operation_id: &str,
    ) -> R<Self> {
        crate::recovery::validate_id(operation_id)
            .map_err(|error| contract("SESSION_OPERATION_ID_INVALID", error.0))?;
        let original = store
            .backend()
            .load_operation(operation_id)
            .map_err(super::backend_err)?
            .ok_or_else(|| {
                contract(
                    "SESSION_OPERATION_MISSING",
                    "no retained original operation",
                )
            })?;
        if original.format == crate::recovery::OBSERVATION_FORMAT {
            return Self::recover_observation(store, program, expected, operation_id, original);
        }
        let bundle = original.bundle.ok_or_else(|| {
            contract(
                "SESSION_OPERATION_MISMATCH",
                "action recovery requires its original bundle",
            )
        })?;
        let operation_program = if program.behavior_version() == bundle.behavior_version {
            program
        } else {
            expected
                .historical_modules
                .get(&bundle.behavior_version)
                .ok_or_else(|| {
                    contract(
                        "SESSION_PROGRAM_MISSING",
                        "original operation program is required",
                    )
                })?
        };
        let provenance_candidates = [
            Some(operation_program),
            expected.historical_modules.get(&bundle.behavior_version),
            Some(expected.origin_program),
        ]
        .into_iter()
        .flatten()
        .collect::<Vec<_>>();
        let mut session = Self::open(store, program, expected)?;
        if original.operation_id != operation_id
            || original.parent.store != session.history.store
            || original.parent.position > session.history.position
            || session.store.history_at(original.parent.position)? != original.parent
            || bundle.evaluated_state != original.parent.state_ref()
            || bundle.store != original.parent.store
            || bundle.behavior_version != operation_program.behavior_version()
            || (bundle.format == crate::documents::TAG_COMMIT_BUNDLE_V2
                && bundle.evaluated_history.as_ref() != Some(&original.parent))
        {
            return Err(contract(
                "SESSION_OPERATION_MISMATCH",
                "retained operation subject/history differs",
            ));
        }
        let provenance = match (original.format.as_str(), original.provenance.as_ref()) {
            (crate::recovery::FORMAT, Some(provenance)) => Some(provenance),
            (crate::recovery::LEGACY_FORMAT, None) => None,
            _ => {
                return Err(contract(
                    "SESSION_OPERATION_PROVENANCE_INVALID",
                    "invalid recovery format/provenance",
                ));
            }
        };
        let retained_program = provenance
            .map(|provenance| provenance.restore(&provenance_candidates))
            .transpose()?;
        let replay_program = retained_program.as_deref().unwrap_or(operation_program);
        if replay_program.behavior_version() != operation_program.behavior_version()
            || replay_program.semantic_profile() != operation_program.semantic_profile()
            || behavior_core::schema(replay_program).hash
                != behavior_core::schema(operation_program).hash
        {
            return Err(contract(
                "SESSION_OPERATION_PROVENANCE_INVALID",
                "retained program subject differs",
            ));
        }
        bundle.hash()?;
        let observation = InvocationRecord::from_replay(replay_program, &original.observation)
            .map_err(|error| {
                contract("SESSION_OPERATION_OBSERVATION_INVALID", error.to_string())
            })?;
        if provenance.is_some_and(|saved| &saved.diagnostics != observation.diagnostics()) {
            return Err(contract(
                "SESSION_OPERATION_PROVENANCE_INVALID",
                "retained diagnostics differ from reproduction",
            ));
        }
        if observation.to_json_string() != original.observation
            || observation.inner_record() != Some(&bundle.record)
            || observation.as_json()["data_version"]
                != crate::documents::data_version(
                    &original.parent.store,
                    &original.parent.state_ref(),
                )
            || !session
                .store
                .replay_invocation(operation_program, &original.observation)?
                .matches
        {
            return Err(contract(
                "SESSION_OPERATION_OBSERVATION_INVALID",
                "original response is not exact historical evidence",
            ));
        }
        let context = original
            .context
            .as_ref()
            .map(|raw| {
                let evidence = bundle
                    .evidence
                    .as_ref()
                    .and_then(|e| e.as_trusted())
                    .ok_or_else(|| {
                        contract(
                            "SESSION_OPERATION_CONTEXT_INVALID",
                            "context has no trusted policy",
                        )
                    })?;
                AuthorizationContextV2::from_json(&raw.to_string(), evidence.execution_policy())
                    .map_err(|error| {
                        contract("SESSION_OPERATION_CONTEXT_INVALID", error.to_string())
                    })
            })
            .transpose()?;
        let next = original
            .parent
            .position
            .checked_add(1)
            .ok_or_else(|| contract("HISTORY_POSITION_EXHAUSTED", "history cannot advance"))?;
        session.observation = Some(observation);
        if let Some(event) = session
            .store
            .backend()
            .record_shared(next)
            .map_err(super::backend_err)?
        {
            let mut archived = bundle.clone();
            archived.authorization_context = original.context.clone();
            if event.bundle.as_ref() != Some(&archived)
                || event.committed_on != original.parent.state_ref()
                || event.previous_record != original.parent.record
            {
                return Err(contract(
                    "SESSION_OPERATION_CONFLICT",
                    "a different event follows the original parent",
                ));
            }
            // Actual Store idempotency verifies the complete original event;
            // the existing immutable event prevents any new publication here.
            let publication = match &context {
                Some(context) => session.store.commit_with_context(
                    operation_program,
                    &bundle.evaluated_state,
                    &bundle,
                    context,
                ),
                None => session
                    .store
                    .commit(operation_program, &bundle.evaluated_state, &bundle),
            }?;
            if !publication.already {
                return Err(contract(
                    "SESSION_OPERATION_INVALID",
                    "recovery did not recognize its original event",
                ));
            }
            session.accepted(&original.parent, publication);
        } else {
            // Retained provenance can reproduce a historical response, but only
            // the exact current source can retry an event that never committed.
            if session.history != original.parent
                || program.behavior_version() != bundle.behavior_version
                || provenance.is_some_and(|saved| {
                    saved.program != behavior_core::serialize::to_wire_json(program)
                })
            {
                return Err(contract(
                    "SESSION_HISTORY_MOVED",
                    "unaccepted original cannot extend this current subject",
                ));
            }
            session.pending = Some(Pending {
                parent: original.parent,
                bundle,
                context,
                frozen: true,
                recovery_id: Some(operation_id.into()),
            });
            session.status = SessionStatus::Quarantined;
        }
        Ok(session)
    }
    fn recover_observation(
        store: &'s mut Store<B>,
        program: &'p Module,
        expected: Establishment<'_>,
        operation_id: &str,
        original: crate::recovery::RecoveryRecord,
    ) -> R<Self> {
        if original.operation_id != operation_id
            || original.bundle.is_some()
            || original.context.is_some()
        {
            return Err(contract(
                "SESSION_OPERATION_MISMATCH",
                "invalid noncommitting recovery envelope",
            ));
        }
        original.parent.validate()?;
        let provenance = original.provenance.as_ref().ok_or_else(|| {
            contract(
                "SESSION_OPERATION_PROVENANCE_INVALID",
                "noncommitting recovery requires original provenance",
            )
        })?;
        let provenance_candidates = std::iter::once(program)
            .chain(expected.historical_modules.values())
            .chain(std::iter::once(expected.origin_program))
            .collect::<Vec<_>>();
        let retained_program = provenance.restore(&provenance_candidates)?;
        let operation_program = if program.behavior_version() == retained_program.behavior_version()
        {
            program
        } else {
            expected
                .historical_modules
                .get(&retained_program.behavior_version())
                .ok_or_else(|| {
                    contract(
                        "SESSION_PROGRAM_MISSING",
                        "original observation program is required",
                    )
                })?
        };
        if retained_program.behavior_version() != operation_program.behavior_version()
            || retained_program.semantic_profile() != operation_program.semantic_profile()
            || behavior_core::schema(&retained_program).hash
                != behavior_core::schema(operation_program).hash
        {
            return Err(contract(
                "SESSION_OPERATION_PROVENANCE_INVALID",
                "retained program subject differs",
            ));
        }
        let mut session = Self::open(store, program, expected)?;
        if original.parent.store != session.history.store
            || original.parent.position > session.history.position
            || session.store.history_at(original.parent.position)? != original.parent
        {
            return Err(contract(
                "SESSION_OPERATION_MISMATCH",
                "observation parent differs from established history",
            ));
        }
        let observation = InvocationRecord::from_replay(&retained_program, &original.observation)
            .map_err(|error| {
            contract("SESSION_OPERATION_OBSERVATION_INVALID", error.to_string())
        })?;
        if observation.as_json()["kind"] == "action"
            && observation
                .inner_record()
                .is_some_and(|inner| inner["result"] == "ALLOW")
        {
            return Err(contract(
                "SESSION_OPERATION_OBSERVATION_INVALID",
                "an allowed action requires commit recovery",
            ));
        }
        if observation.to_json_string() != original.observation
            || &provenance.diagnostics != observation.diagnostics()
            || observation.as_json()["data_version"]
                != crate::documents::data_version(
                    &original.parent.store,
                    &original.parent.state_ref(),
                )
            || !session
                .store
                .replay_invocation(operation_program, &original.observation)?
                .matches
        {
            return Err(contract(
                "SESSION_OPERATION_OBSERVATION_INVALID",
                "noncommitting response is not exact historical evidence",
            ));
        }
        session.observation = Some(observation);
        session.observation_parent = Some(original.parent);
        session.observation_recovery_id = Some(operation_id.into());
        session.status = SessionStatus::ObservationUndelivered;
        Ok(session)
    }
}

/// Stronger than legacy behavior replay: v1 evidence remains structural and
/// externally retained migration packages are never inserted into old bundles.
fn audit_legacy<B: Backend>(store: &Store<B>, expected: &Establishment<'_>) -> R<()> {
    let genesis = store.genesis()?;
    if genesis.evidence_policy.as_legacy().is_none() {
        return Ok(());
    }
    for event in store.transitions(
        &expected.expected_origin.state_ref(),
        &expected.expected_head.state_ref(),
    )? {
        let authorization = if let Some(bundle) = &event.bundle {
            super::check_evidence(&genesis, bundle)?
        } else if let Some(bundle) = &event.migration {
            let (migration, _, _) =
                expected
                    .migrations
                    .get(&bundle.migration_hash)
                    .ok_or_else(|| {
                        contract("SESSION_MIGRATION_MISSING", "missing historical migration")
                    })?;
            let hash = event.hash()?;
            let evidence = expected
                .legacy_migration_evidence
                .and_then(|archives| archives.get(&hash));
            if evidence.is_none()
                && (event.authorization.is_some()
                    || bundle.verification.is_some()
                    || genesis.evidence_policy.for_migration().0
                        == crate::documents::Require::CommitAuthorization)
            {
                return Err(contract(
                    "SESSION_ARCHIVED_EVIDENCE_REQUIRED",
                    format!("legacy migration evidence was not retained for event {hash}"),
                ));
            }
            let authorization =
                store.migration_evidence(evidence, migration, &event.committed_on)?;
            let verification = evidence
                .and_then(|e| e.authorization.get("verification"))
                .filter(|value| !value.is_null())
                .cloned();
            if verification != bundle.verification {
                return Err(StoreError::EvidenceMismatch(
                    "archived migration verification summary differs".into(),
                ));
            }
            authorization
        } else {
            return Err(contract(
                "SESSION_EVENT_INVALID",
                "historical event has no action or migration",
            ));
        };
        if authorization != event.authorization {
            return Err(StoreError::EvidenceMismatch(
                "archived legacy authorization reference differs".into(),
            ));
        }
    }
    Ok(())
}
