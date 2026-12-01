//! Immutable operation support. Serialized values never establish acceptance;
//! Session rechecks their relationship to actual committed history.
use crate::documents::{CommitBundle, HistoryRef};
use crate::{Backend, BackendError};
use serde::{Deserialize, Serialize};

pub(crate) const FORMAT: &str = "behavior.operation_recovery.v2";
pub(crate) const OBSERVATION_FORMAT: &str = "behavior.operation_recovery.v3";
pub(crate) const LEGACY_FORMAT: &str = "behavior.operation_recovery.v1";

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct RecoveryProvenance {
    pub(crate) program: String,
    pub(crate) diagnostics: serde_json::Value,
}

impl RecoveryProvenance {
    /// Reuse only a complete source match from explicitly supplied admitted
    /// programs. A semantic ID or persisted flag alone never takes this branch.
    /// Callers still bind subject/profile/schema and reproduce the full response
    /// and actual historical Store evidence after choosing the program.
    pub(crate) fn restore<'a>(
        &self,
        candidates: &[&'a behavior_core::semantic::module::Module],
    ) -> crate::documents::R<std::borrow::Cow<'a, behavior_core::semantic::module::Module>> {
        for &module in candidates {
            if behavior_core::serialize::to_wire_json(module) == self.program {
                return Ok(std::borrow::Cow::Borrowed(module));
            }
        }
        behavior_core::admit(&self.program)
            .map(std::borrow::Cow::Owned)
            .map_err(|_| crate::documents::StoreError::Contract {
                code: "SESSION_OPERATION_PROVENANCE_INVALID",
                message:
                    "retained program cannot be admitted or matched to an exact supplied source"
                        .into(),
            })
    }

    pub(crate) fn capture(
        module: &behavior_core::semantic::module::Module,
        observation: &str,
        diagnostics: &serde_json::Value,
    ) -> crate::documents::R<Self> {
        Self::capture_with(module, observation, diagnostics, None)
    }

    pub(crate) fn capture_retained(
        module: &behavior_core::semantic::module::Module,
        observation: &str,
        diagnostics: &serde_json::Value,
        parent: &behavior_core::eval::prepared::PreparedSnapshot,
        hint: &behavior_core::eval::prepared::CheckedEvaluation,
    ) -> crate::documents::R<Self> {
        Self::capture_with(module, observation, diagnostics, Some((parent, hint)))
    }

    fn capture_with(
        module: &behavior_core::semantic::module::Module,
        observation: &str,
        diagnostics: &serde_json::Value,
        retained: Option<(
            &behavior_core::eval::prepared::PreparedSnapshot,
            &behavior_core::eval::prepared::CheckedEvaluation,
        )>,
    ) -> crate::documents::R<Self> {
        let invalid = || crate::documents::StoreError::Contract {
            code: "SESSION_OPERATION_PROVENANCE_INVALID",
            message: "original program/diagnostics cannot be restored exactly".into(),
        };
        let program = behavior_core::serialize::to_wire_json(module);
        // The caller already holds an admitted program. Replay against that
        // actual object; wire-parser limits do not invalidate its semantics.
        let reproduced = match retained {
            Some((parent, hint)) => {
                behavior_core::invocation::InvocationRecord::from_replay_retained(
                    module,
                    observation,
                    parent,
                    hint,
                )
            }
            None => behavior_core::invocation::InvocationRecord::from_replay(module, observation),
        }
        .map_err(|_| invalid())?;
        if reproduced.to_json_string() != observation || reproduced.diagnostics() != diagnostics {
            return Err(invalid());
        }
        Ok(Self {
            program,
            diagnostics: diagnostics.clone(),
        })
    }
}

/// An untrusted persisted envelope. Hosts may serialize/deserialize it, but its
/// private fields confer no authority. Only checked Session recovery consumes it.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct RecoveryRecord {
    pub(crate) format: String,
    pub(crate) operation_id: String,
    pub(crate) parent: HistoryRef,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub(crate) bundle: Option<CommitBundle>,
    pub(crate) observation: String,
    pub(crate) context: Option<serde_json::Value>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub(crate) provenance: Option<RecoveryProvenance>,
}

/// Additional physical capability, separate from the unchanged Backend trait.
/// Each ID names one immutable original record. Equal retry completes its
/// persistence barrier; a conflicting record must fail without replacement.
/// Success means record bytes and the namespace entry meet the host's disclosed
/// durability barrier. Errors may be uncertain. Data must outlive accepted events.
/// IDs are 1..128 ASCII letters, digits, '_' or '-'; they are not Core identities.
/// Support publication never changes Core state/history or establishes validity.
pub trait RecoveryBackend: Backend {
    fn save_operation(&self, id: &str, record: &RecoveryRecord) -> Result<(), BackendError>;
    fn load_operation(&self, id: &str) -> Result<Option<RecoveryRecord>, BackendError>;
}

pub(crate) const MIGRATION_FORMAT: &str = "behavior.migration_operation_recovery.v1";

/// Untrusted original migration support. Its private fields confer no prepared
/// or accepted authority; checked migration recovery reproduces every outcome.
/// Existing action/read RecoveryRecord encoding and strictness are unchanged.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct MigrationRecoveryRecord {
    pub(crate) format: String,
    pub(crate) operation_id: String,
    pub(crate) parent: HistoryRef,
    pub(crate) source_program: String,
    pub(crate) target_program: String,
    pub(crate) migration: String,
    pub(crate) commit_time: String,
    pub(crate) observation: String,
    pub(crate) candidate: Option<serde_json::Value>,
    pub(crate) evidence: Option<serde_json::Value>,
    pub(crate) context: Option<serde_json::Value>,
    pub(crate) binding: String,
}

impl MigrationRecoveryRecord {
    fn binding_digest(&self) -> crate::documents::R<String> {
        let mut content = serde_json::to_value(self)
            .map_err(|e| crate::documents::StoreError::BundleInvalid(e.to_string()))?;
        content
            .as_object_mut()
            .ok_or_else(|| {
                crate::documents::StoreError::BundleInvalid(
                    "migration support is not an object".into(),
                )
            })?
            .remove("binding");
        crate::documents::hash_of(MIGRATION_FORMAT, &content)
    }
    pub(crate) fn seal(&mut self) -> crate::documents::R<()> {
        self.binding = self.binding_digest()?;
        Ok(())
    }
    pub(crate) fn verify_binding(&self) -> crate::documents::R<()> {
        if self.binding_digest()? != self.binding {
            return Err(crate::documents::StoreError::BundleInvalid(
                "retained migration support binding differs".into(),
            ));
        }
        Ok(())
    }
}

/// Optional migration support capability. IDs share the same immutable namespace
/// as RecoveryBackend when both capabilities exist. Another operation kind is
/// a conflict. Equal retry and successful read complete the declared persistence
/// barrier; no record establishes semantic validity or storage acceptance.
pub trait MigrationRecoveryBackend: Backend {
    fn save_migration_operation(
        &self,
        id: &str,
        record: &MigrationRecoveryRecord,
    ) -> Result<(), BackendError>;
    fn load_migration_operation(
        &self,
        id: &str,
    ) -> Result<Option<MigrationRecoveryRecord>, BackendError>;
}

pub(crate) fn validate_id(id: &str) -> Result<(), BackendError> {
    if id.is_empty()
        || id.len() > 128
        || !id
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || b == b'_' || b == b'-')
    {
        return Err(BackendError("invalid recovery operation ID".into()));
    }
    Ok(())
}
