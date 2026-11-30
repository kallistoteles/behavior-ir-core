//! Immutable operation support. Serialized values never establish acceptance;
//! Session rechecks their relationship to actual committed history.
use crate::documents::{CommitBundle, HistoryRef};
use crate::{Backend, BackendError};
use serde::{Deserialize, Serialize};

pub(crate) const FORMAT: &str = "behavior.operation_recovery.v1";

/// An untrusted persisted envelope. Hosts may serialize/deserialize it, but its
/// private fields confer no authority. Only checked Session recovery consumes it.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct RecoveryRecord {
    pub(crate) format: String,
    pub(crate) operation_id: String,
    pub(crate) parent: HistoryRef,
    pub(crate) bundle: CommitBundle,
    pub(crate) observation: String,
    pub(crate) context: Option<serde_json::Value>,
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
