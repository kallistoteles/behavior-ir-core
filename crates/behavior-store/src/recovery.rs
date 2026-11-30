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
    pub(crate) fn capture(
        module: &behavior_core::semantic::module::Module,
        observation: &str,
        diagnostics: &serde_json::Value,
    ) -> crate::documents::R<Self> {
        let invalid = || crate::documents::StoreError::Contract {
            code: "SESSION_OPERATION_PROVENANCE_INVALID",
            message: "original program/diagnostics cannot be restored exactly".into(),
        };
        let program = behavior_core::serialize::to_wire_json(module);
        let restored = behavior_core::admit(&program).map_err(|_| invalid())?;
        if restored.behavior_version() != module.behavior_version()
            || restored.semantic_profile() != module.semantic_profile()
            || behavior_core::schema(&restored).hash != behavior_core::schema(module).hash
        {
            return Err(invalid());
        }
        let reproduced =
            behavior_core::invocation::InvocationRecord::from_replay(&restored, observation)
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
