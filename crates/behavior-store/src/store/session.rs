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

pub struct Establishment<'a> {
    pub expected_origin: &'a HistoryRef,
    pub expected_head: &'a HistoryRef,
    pub origin_program: &'a Module,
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
}
pub struct Session<'s, 'p, B: Backend> {
    store: &'s mut Store<B>,
    program: &'p Module,
    history: HistoryRef,
    status: SessionStatus,
    observation: Option<InvocationRecord>,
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
        store.export_seed_at(expected.origin_program, expected.expected_origin)?;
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
    pub fn prepare(
        &mut self,
        requested: &RequestedInvocation,
        commit_time: &str,
        evidence: Option<Evidence>,
    ) -> R<&InvocationRecord> {
        if self.status != SessionStatus::Ready {
            return Err(contract(
                "SESSION_NOT_READY",
                "finish or recover the pending operation first",
            ));
        }
        self.require_current()?;
        let parent = self.history.clone();
        let invocation = match self.store.invoke(
            self.program,
            requested,
            commit_time,
            evidence,
            Some(&parent.state_ref()),
        ) {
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
        self.observation = Some(invocation.record);
        self.pending = invocation.bundle.map(|bundle| Pending {
            parent,
            bundle,
            context: None,
            frozen: false,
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
        let history = HistoryRef {
            format: "behavior.history_ref.v1".into(),
            store: pending.parent.store.clone(),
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
        Ok(confirmed)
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
        out.write_all(bytes.as_bytes())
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
