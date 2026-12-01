//! One migration operation around the existing checked Session authority.
use super::{Confirmed, DeliveryError, Establishment, Session, SessionStatus, contract};
use crate::documents::{HistoryRef, R, StoreError};
use crate::recovery::{MIGRATION_FORMAT, MigrationRecoveryBackend, MigrationRecoveryRecord};
use crate::store::PreparedMigration;
use crate::{Backend, Store};
use behavior_core::migration::{Migration, outcome_json};
use behavior_core::semantic::module::Module;
use behavior_verify::governance::trusted::{
    AuthorizationContextV2, EvidenceV2, GovernanceCandidate,
};
use serde_json::Value as Json;
use std::io::Write;

/// An opaque original migration operation. Authority belongs to its inner
/// established Session and engine-produced candidate, never serialized support.
/// The owned program pair permits exact old-response recovery after later work.
pub struct MigrationSession<'s, 'p, B: Backend> {
    inner: Session<'s, 'p, B>,
    source: Module,
    target: Module,
    migration: Migration,
    parent: HistoryRef,
    commit_time: String,
    observation: Json,
    text: String,
    prepared: Option<PreparedMigration>,
    evidence: Option<EvidenceV2>,
    context: Option<AuthorizationContextV2>,
    operation_id: Option<String>,
    frozen: bool,
}

fn candidate(prepared: &Option<PreparedMigration>) -> Option<Json> {
    prepared.as_ref().map(|p| p.candidate.as_json())
}
#[allow(clippy::too_many_arguments)]
fn original_at<B: Backend>(
    store: &Store<B>,
    source: &Module,
    target: &Module,
    migration: &Migration,
    time: &str,
    parent: &HistoryRef,
    historical: bool,
) -> R<(Option<PreparedMigration>, Json, String)> {
    let result = if historical {
        store.prepare_migration_archived(source, target, migration, time, Some(parent))
    } else {
        store.prepare_migration(source, target, migration, time, Some(parent))
    };
    let (prepared, observation) = match result {
        Ok(prepared) => {
            let observation = outcome_json(&Ok(prepared.outcome.clone()));
            (Some(prepared), observation)
        }
        Err(StoreError::Migration(refusal)) => (None, outcome_json(&Err(refusal))),
        Err(error) => return Err(error),
    };
    let mut text = behavior_core::canonical::to_canonical_string(&observation)
        .map_err(|e| contract("SESSION_OPERATION_OBSERVATION_INVALID", e.to_string()))?;
    text.push('\n');
    Ok((prepared, observation, text))
}
fn restore_program(text: &str, candidates: &[&Module]) -> R<Module> {
    for &program in candidates {
        if behavior_core::serialize::to_wire_json(program) == text {
            return Ok(program.clone());
        }
    }
    behavior_core::admit(text).map_err(|_| {
        contract(
            "SESSION_OPERATION_PROVENANCE_INVALID",
            "retained migration program cannot be restored exactly",
        )
    })
}

impl<'s, 'p, B: Backend> MigrationSession<'s, 'p, B> {
    pub(super) fn prepare(
        mut inner: Session<'s, 'p, B>,
        target: &Module,
        migration: &Migration,
        time: &str,
    ) -> R<Self> {
        let _scope = inner.store.document_scope();
        if inner.status != SessionStatus::Ready {
            return Err(contract(
                "SESSION_NOT_READY",
                "finish or recover the pending operation first",
            ));
        }
        inner.require_current()?;
        let parent = inner.history.clone();
        let source = inner.program.clone();
        let (prepared, observation, text) = original_at(
            inner.store,
            &source,
            target,
            migration,
            time,
            &parent,
            false,
        )?;
        inner.require_current()?;
        inner.confirmed = None;
        inner.pending = None;
        inner.observation = None;
        inner.observation_parent = prepared.is_none().then(|| parent.clone());
        inner.observation_recovery_id = None;
        inner.status = if prepared.is_some() {
            SessionStatus::Prepared
        } else {
            SessionStatus::Ready
        };
        Ok(Self {
            inner,
            source,
            target: target.clone(),
            migration: migration.clone(),
            parent,
            commit_time: time.into(),
            observation,
            text,
            prepared,
            evidence: None,
            context: None,
            operation_id: None,
            frozen: false,
        })
    }
    pub fn status(&self) -> SessionStatus {
        self.inner.status()
    }
    pub fn history(&self) -> &HistoryRef {
        self.inner.history()
    }
    pub fn confirmed(&self) -> Option<&Confirmed> {
        self.inner.confirmed()
    }
    pub fn observation(&self) -> &Json {
        &self.observation
    }
    /// Existing canonical migration CLI bytes, including one trailing newline.
    pub fn observation_text(&self) -> &str {
        &self.text
    }
    pub fn pending_candidate(&self) -> R<GovernanceCandidate> {
        self.prepared
            .as_ref()
            .ok_or_else(|| contract("SESSION_NO_PENDING", "no prepared migration"))?
            .governance_candidate()
    }
    pub fn attach_authorization(
        &mut self,
        evidence: &EvidenceV2,
        context: &AuthorizationContextV2,
    ) -> R<()> {
        if self.inner.status != SessionStatus::Prepared || self.frozen || self.prepared.is_none() {
            return Err(contract(
                "SESSION_PENDING_FROZEN",
                "authorization requires an unattempted prepared migration",
            ));
        }
        self.evidence = Some(evidence.clone());
        self.context = Some(context.clone());
        Ok(())
    }
    pub fn commit(&mut self) -> R<Confirmed> {
        let _scope = self.inner.store.document_scope();
        if self.inner.status != SessionStatus::Prepared || self.prepared.is_none() {
            return Err(contract(
                "SESSION_NOT_PREPARED",
                "no unattempted prepared migration",
            ));
        }
        self.inner.require_current()?;
        self.attempt()
    }
    pub fn retry_pending(&mut self) -> R<Confirmed> {
        let _scope = self.inner.store.document_scope();
        if self.inner.status != SessionStatus::Quarantined
            || !self.frozen
            || self.inner.confirmed.is_some()
        {
            return Err(contract(
                "SESSION_NO_RETRY",
                "no uncertain frozen original migration",
            ));
        }
        self.attempt()
    }
    fn attempt(&mut self) -> R<Confirmed> {
        let prepared = self
            .prepared
            .as_ref()
            .ok_or_else(|| contract("SESSION_NO_PENDING", "no prepared migration"))?;
        self.frozen = true;
        self.inner.status = SessionStatus::Quarantined;
        let publication = self.inner.store.commit_prepared_migration(
            &self.source,
            &self.target,
            &self.migration,
            prepared,
            self.evidence.as_ref(),
            self.context.as_ref(),
        )?;
        Ok(self.inner.accepted(&self.parent, publication))
    }
    pub fn deliver<W: Write>(&mut self, out: &mut W) -> Result<Confirmed, DeliveryError> {
        self.inner
            .deliver_committed_bytes(out, self.text.as_bytes())
    }
    pub fn deliver_observation<W: Write>(&mut self, out: &mut W) -> Result<(), DeliveryError> {
        self.inner
            .deliver_observation_bytes(out, self.text.as_bytes())
    }
    /// Returns continuation only after the existing delivery/current-head gate.
    /// Accepted migration continuation requires the exact original target; a
    /// refusal retains the independently established current program.
    pub fn into_session(mut self, program: &'p Module) -> R<Session<'s, 'p, B>> {
        if self.inner.status != SessionStatus::Ready {
            return Err(contract(
                "SESSION_NOT_READY",
                "migration response is not complete at a current subject",
            ));
        }
        let expected = if self.prepared.is_some() {
            &self.target
        } else {
            self.inner.program
        };
        if behavior_core::serialize::to_wire_json(program)
            != behavior_core::serialize::to_wire_json(expected)
            || program.behavior_version() != expected.behavior_version()
            || program.semantic_profile() != expected.semantic_profile()
            || behavior_core::schema(program).hash != behavior_core::schema(expected).hash
        {
            return Err(contract(
                "SESSION_PROGRAM_MISMATCH",
                "continuation program differs from the checked migration subject",
            ));
        }
        self.inner.require_current()?;
        self.inner.program = program;
        Ok(self.inner)
    }
    fn capture(&self, id: &str) -> R<MigrationRecoveryRecord> {
        if self.inner.store.history_at(self.parent.position)? != self.parent {
            return Err(contract(
                "SESSION_OPERATION_MISMATCH",
                "original migration parent differs",
            ));
        }
        let (prepared, observation, text) = original_at(
            self.inner.store,
            &self.source,
            &self.target,
            &self.migration,
            &self.commit_time,
            &self.parent,
            true,
        )?;
        if observation != self.observation
            || text != self.text
            || candidate(&prepared) != candidate(&self.prepared)
        {
            return Err(contract(
                "SESSION_OPERATION_OBSERVATION_INVALID",
                "original migration does not reproduce exactly",
            ));
        }
        let mut record = MigrationRecoveryRecord {
            format: MIGRATION_FORMAT.into(),
            operation_id: id.into(),
            parent: self.parent.clone(),
            source_program: behavior_core::serialize::to_wire_json(&self.source),
            target_program: behavior_core::serialize::to_wire_json(&self.target),
            migration: self.migration.resolved().to_string(),
            commit_time: self.commit_time.clone(),
            observation: self.text.clone(),
            candidate: candidate(&self.prepared),
            evidence: self.evidence.as_ref().map(EvidenceV2::as_json),
            context: self.context.as_ref().map(AuthorizationContextV2::as_json),
            binding: String::new(),
        };
        record.seal()?;
        Ok(record)
    }
    fn check_id(&self, id: &str) -> R<()> {
        crate::recovery::validate_id(id)
            .map_err(|e| contract("SESSION_OPERATION_ID_INVALID", e.0))?;
        if self
            .operation_id
            .as_deref()
            .is_some_and(|original| original != id)
        {
            return Err(contract(
                "SESSION_OPERATION_ID_MISMATCH",
                "original operation ID is frozen",
            ));
        }
        Ok(())
    }
}

impl<'s, 'p, B: MigrationRecoveryBackend> MigrationSession<'s, 'p, B> {
    pub fn commit_with_recovery(&mut self, id: &str) -> R<Confirmed> {
        let _scope = self.inner.store.document_scope();
        self.check_id(id)?;
        if self.prepared.is_none()
            || self.frozen
            || !matches!(
                self.inner.status,
                SessionStatus::Prepared | SessionStatus::Quarantined
            )
            || (self.inner.status == SessionStatus::Quarantined && self.operation_id.is_none())
        {
            return Err(contract(
                "SESSION_NOT_PREPARED",
                "no unattempted recoverable migration",
            ));
        }
        let record = self.capture(id)?;
        self.operation_id = Some(id.into());
        self.inner.status = SessionStatus::Quarantined;
        self.inner
            .store
            .backend()
            .save_migration_operation(id, &record)
            .map_err(super::super::backend_err)?;
        self.inner.status = SessionStatus::Prepared;
        self.commit()
    }
    pub fn retain_observation(&mut self, id: &str) -> R<()> {
        let _scope = self.inner.store.document_scope();
        self.check_id(id)?;
        if self.prepared.is_some()
            || self.inner.confirmed.is_some()
            || self.inner.observation_parent.is_none()
            || !(self.inner.status == SessionStatus::Ready
                || (self.inner.status == SessionStatus::Quarantined && self.operation_id.is_some()))
        {
            return Err(contract(
                "SESSION_NO_OBSERVATION",
                "no unattempted or uncertain migration refusal",
            ));
        }
        let record = self.capture(id)?;
        self.operation_id = Some(id.into());
        self.inner.observation_recovery_id = Some(id.into());
        self.inner.status = SessionStatus::Quarantined;
        self.inner
            .store
            .backend()
            .save_migration_operation(id, &record)
            .map_err(super::super::backend_err)?;
        self.inner.status = SessionStatus::ObservationUndelivered;
        Ok(())
    }
    pub fn recover(
        store: &'s mut Store<B>,
        program: &'p Module,
        expected: Establishment<'_>,
        id: &str,
    ) -> R<Self> {
        let _scope = store.document_scope();
        crate::recovery::validate_id(id)
            .map_err(|e| contract("SESSION_OPERATION_ID_INVALID", e.0))?;
        let original = store
            .backend()
            .load_migration_operation(id)
            .map_err(super::super::backend_err)?
            .ok_or_else(|| {
                contract(
                    "SESSION_OPERATION_MISSING",
                    "no retained original migration",
                )
            })?;
        if original.format != MIGRATION_FORMAT || original.operation_id != id {
            return Err(contract(
                "SESSION_OPERATION_MISMATCH",
                "migration support format or ID differs",
            ));
        }
        original.verify_binding()?;
        original.parent.validate()?;
        let candidates = std::iter::once(program)
            .chain(std::iter::once(expected.origin_program))
            .chain(expected.historical_modules.values())
            .chain(expected.migrations.values().flat_map(|(_, s, t)| [s, t]))
            .collect::<Vec<_>>();
        let source = restore_program(&original.source_program, &candidates)?;
        let target = restore_program(&original.target_program, &candidates)?;
        let migration = if let Some((migration, _, _)) =
            expected.migrations.values().find(|(m, s, t)| {
                {
                    let resolved_text = m.resolved().to_string();
                    resolved_text == original.migration
                }
                &&behavior_core::serialize::to_wire_json(s) == original.source_program
                    && behavior_core::serialize::to_wire_json(t) == original.target_program
            }) {
            migration.clone()
        } else {
            behavior_core::migration::admit_migration(&source, &target, &original.migration)
                .map_err(|_| {
                    contract(
                        "SESSION_OPERATION_PROVENANCE_INVALID",
                        "retained migration cannot be admitted",
                    )
                })?
        };
        if !migration.matches_behaviors(&source, &target) {
            return Err(contract(
                "SESSION_OPERATION_PROVENANCE_INVALID",
                "retained exact migration pair differs",
            ));
        }
        let inner = Session::open(store, program, expected)?;
        if original.parent.store != inner.history.store
            || original.parent.position > inner.history.position
            || inner.store.history_at(original.parent.position)? != original.parent
        {
            return Err(contract(
                "SESSION_OPERATION_MISMATCH",
                "migration parent differs from established history",
            ));
        }
        let (prepared, observation, text) = original_at(
            inner.store,
            &source,
            &target,
            &migration,
            &original.commit_time,
            &original.parent,
            true,
        )?;
        if text != original.observation || candidate(&prepared) != original.candidate {
            return Err(contract(
                "SESSION_OPERATION_OBSERVATION_INVALID",
                "original migration response or candidate differs",
            ));
        }
        let evidence = original
            .evidence
            .as_ref()
            .map(|raw| {
                EvidenceV2::from_json(&raw.to_string())
                    .map_err(|e| contract("SESSION_OPERATION_CONTEXT_INVALID", e.to_string()))
            })
            .transpose()?;
        let context = match (&evidence, &original.context) {
            (None, None) => None,
            (Some(evidence), Some(raw)) => Some(
                AuthorizationContextV2::from_json(&raw.to_string(), evidence.execution_policy())
                    .map_err(|e| contract("SESSION_OPERATION_CONTEXT_INVALID", e.to_string()))?,
            ),
            _ => {
                return Err(contract(
                    "SESSION_OPERATION_CONTEXT_INVALID",
                    "migration support evidence/context differs",
                ));
            }
        };
        let mut operation = Self {
            inner,
            source,
            target,
            migration,
            parent: original.parent,
            commit_time: original.commit_time,
            observation,
            text,
            prepared,
            evidence,
            context,
            operation_id: Some(id.into()),
            frozen: false,
        };
        if operation.prepared.is_none() {
            if operation.evidence.is_some() || operation.context.is_some() {
                return Err(contract(
                    "SESSION_OPERATION_MISMATCH",
                    "refusal has commit authorization",
                ));
            }
            operation.inner.observation_parent = Some(operation.parent.clone());
            operation.inner.observation_recovery_id = Some(id.into());
            operation.inner.status = SessionStatus::ObservationUndelivered;
            return Ok(operation);
        }
        let next = operation
            .parent
            .position
            .checked_add(1)
            .ok_or_else(|| contract("HISTORY_POSITION_EXHAUSTED", "history cannot advance"))?;
        operation.frozen = true;
        if let Some(event) = operation
            .inner
            .store
            .backend()
            .record(next)
            .map_err(super::super::backend_err)?
        {
            let bundle = event.migration.as_ref().ok_or_else(|| {
                contract(
                    "SESSION_OPERATION_CONFLICT",
                    "another event follows the original parent",
                )
            })?;
            let actual_evidence = match bundle.evidence.as_ref() {
                None => None,
                Some(e) => Some(
                    e.as_trusted()
                        .ok_or_else(|| {
                            contract(
                                "SESSION_OPERATION_CONFLICT",
                                "different migration evidence kind",
                            )
                        })?
                        .as_json(),
                ),
            };
            if actual_evidence != original.evidence
                || bundle.authorization_context != original.context
                || event.committed_on != operation.parent.state_ref()
                || event.previous_record != operation.parent.record
            {
                return Err(contract(
                    "SESSION_OPERATION_CONFLICT",
                    "accepted migration differs from retained original",
                ));
            }
            let publication = operation.inner.store.commit_prepared_migration(
                &operation.source,
                &operation.target,
                &operation.migration,
                operation.prepared.as_ref().ok_or_else(|| {
                    contract("SESSION_NO_PENDING", "missing reproduced migration")
                })?,
                operation.evidence.as_ref(),
                operation.context.as_ref(),
            )?;
            if !publication.already {
                return Err(contract(
                    "SESSION_OPERATION_INVALID",
                    "migration recovery did not recognize its actual event",
                ));
            }
            operation.inner.accepted(&operation.parent, publication);
        } else {
            if operation.inner.history != operation.parent
                || behavior_core::serialize::to_wire_json(program) != original.source_program
            {
                return Err(contract(
                    "SESSION_HISTORY_MOVED",
                    "unaccepted migration cannot extend this current subject",
                ));
            }
            operation.inner.status = SessionStatus::Quarantined;
        }
        Ok(operation)
    }
}
