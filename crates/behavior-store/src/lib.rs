//! The persistence contract (feature 005): canonical state, transition and commit documents, a
//! content-addressed state identity, and the store semantics over a host-provided backend.
//!
//! The engine defines what must be preserved for behavior to be reproducible; hosts choose how it
//! is stored (specs/005-persistence-contract).

#![forbid(unsafe_code)]

pub mod commands;
pub mod conformance;
pub mod documents;
#[cfg(target_os = "linux")]
pub mod journal;
pub mod memory;
pub mod muhash;
pub mod recovery;
pub mod replay;
pub mod store;

use documents::{EntityKey, EntityVersion, Genesis, Head, RefChange, TransitionRecord};

pub use behavior_core::RefEdge;

pub use documents::StoreError;
pub use memory::InMemoryBackend;
pub use store::{Committed, Evaluation, Store};

/// A failure of the host's storage.
#[derive(Debug, Clone, PartialEq, Eq, thiserror::Error)]
#[error("{0}")]
pub struct BackendError(pub String);

/// The result of the atomic commit primitive.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum CasOutcome {
    /// Everything was written and the head moved.
    Applied,
    /// The head was not the expected one; nothing was written.
    HeadMoved,
}

/// Host-implemented persistence primitives (research R2). Stored versions and records never
/// change; `commit` is the only write after `create`, and it is atomic and crash-safe: it writes
/// the versions, the record (with its idempotency information) and the new head as one unit,
/// only if the head's last record is still `expected_last_record`.
/// Creation has one current contract, independent of host implementation: public
/// storage is absent or complete. Compiling against this trait does not establish
/// semantic conformance. See `docs/backend-creation-migration.md` and the shared
/// creation conformance cases for implementation obligations and evidence limits.
pub trait Backend {
    fn genesis(&self) -> Result<Option<Genesis>, BackendError>;
    fn head(&self) -> Result<Option<Head>, BackendError>;
    /// Atomically publishes a legal Core-derived initialization: immutable genesis,
    /// original seed versions, initial head and coherent reference views at position zero.
    /// Private staging is never observable as a Store. Same-target creation and commits
    /// must be serialized at the host publication boundary.
    ///
    /// An equivalent retry checks the exact original creation/product and succeeds
    /// without rewriting the current head, history, original lifetimes or views.
    /// A different creation is refused; equal current state or target name is insufficient.
    /// Success meets the host's disclosed persistence barrier. An operational error,
    /// interruption or lost acknowledgment may leave publication uncertain; it does
    /// not imply rollback. Reopen/retry must establish the expected complete lineage.
    /// Partial authoritative data is an integrity failure, never an absent target.
    fn create(
        &mut self,
        genesis: &Genesis,
        head: &Head,
        seed: &[EntityVersion],
        seed_refs: &[RefChange],
    ) -> Result<(), BackendError>;
    /// The version of `key` with the newest `created_at <= position` (an as-of read: reads at one
    /// position form a consistent snapshot even while commits land).
    fn version_at(
        &self,
        key: &EntityKey,
        position: u64,
    ) -> Result<Option<EntityVersion>, BackendError>;
    fn version(
        &self,
        key: &EntityKey,
        revision: u64,
    ) -> Result<Option<EntityVersion>, BackendError>;
    fn record(&self, position: u64) -> Result<Option<TransitionRecord>, BackendError>;
    /// Reads the same complete immutable record with shared ownership. Each
    /// invocation is still a backend read and grants no validity or acceptance
    /// authority. The default preserves existing hosts' record/error behavior.
    /// Consumers needing mutation must create an independent value.
    fn record_shared(
        &self,
        position: u64,
    ) -> Result<Option<std::sync::Arc<TransitionRecord>>, BackendError> {
        self.record(position)
            .map(|record| record.map(std::sync::Arc::new))
    }
    /// Internal history replay read. The default retains the original
    /// `record` call, including an adapter's error behavior. The native
    /// immutable backends can keep the exact owned record alive across reads.
    #[doc(hidden)]
    fn record_for_data_replay(
        &self,
        position: u64,
    ) -> Result<Option<std::sync::Arc<TransitionRecord>>, BackendError> {
        self.record(position)
            .map(|record| record.map(std::sync::Arc::new))
    }
    /// The position at which `key` was removed, if it was (feature 006). Set once, inside the
    /// commit that removes it, and never changed; versions of a removed entity are kept.
    fn removed_at(&self, key: &EntityKey) -> Result<Option<u64>, BackendError>;
    /// The surviving references to `target` as of `position` (feature 006): the derived
    /// reverse-reference index, folded from its edge events (`added_at <= position` and not
    /// dropped at or before `position`).
    fn incoming_at(&self, target: &EntityKey, position: u64) -> Result<Vec<RefEdge>, BackendError>;
    /// Every entity of `entity_type` that exists at `position`, in any order (feature 007: a derived
    /// type index; never part of the state identity).
    fn keys_at(&self, entity_type: &str, position: u64) -> Result<Vec<EntityKey>, BackendError>;
    /// The entities of `entity_type` whose `field` equals `value` at `position`, in any order, or
    /// `None` if the backend keeps no index for it (feature 007). An index only saves work: the
    /// store re-checks every candidate.
    fn keys_by_field_at(
        &self,
        entity_type: &str,
        field: &str,
        value: &serde_json::Value,
        position: u64,
    ) -> Result<Option<Vec<EntityKey>>, BackendError> {
        let _ = (entity_type, field, value, position);
        Ok(None)
    }
    /// Whether the store has used `key` as of `position` (an identity names one lifetime,
    /// feature 006): some version of it exists at or before `position`.
    fn used_at(&self, key: &EntityKey, position: u64) -> Result<bool, BackendError> {
        Ok(self.version_at(key, position)?.is_some())
    }
    /// The atomic compare-and-set: versions (updates and creations), removals (`removed_at` =
    /// the new head's position), index changes, the record and the head, as one unit.
    #[allow(clippy::too_many_arguments)]
    fn commit(
        &mut self,
        expected_last_record: &str,
        versions: &[EntityVersion],
        removals: &[EntityKey],
        ref_changes: &[RefChange],
        record: &TransitionRecord,
        new_head: &Head,
    ) -> Result<CasOutcome, BackendError>;

    /// The same compare-and-set with a freshly constructed record and its
    /// checked digest. Existing hosts receive the original complete call.
    #[doc(hidden)]
    #[allow(clippy::too_many_arguments)]
    fn commit_hashed(
        &mut self,
        expected_last_record: &str,
        versions: &[EntityVersion],
        removals: &[EntityKey],
        ref_changes: &[RefChange],
        record: &store::HashedTransition,
        new_head: &Head,
    ) -> Result<CasOutcome, BackendError> {
        self.commit(
            expected_last_record,
            versions,
            removals,
            ref_changes,
            record.record(),
            new_head,
        )
    }
}
