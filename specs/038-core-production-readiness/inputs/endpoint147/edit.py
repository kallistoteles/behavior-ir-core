"""Generate the candidate from its content, reusing only an internally computed digest."""
VERIFY = 'crates/behavior-verify/src/governance/trusted.rs'
STORE = 'crates/behavior-store/src/documents/candidate_memo.rs'

def replace(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)

def edit(path, text):
    if path == VERIFY:
        text=replace(text, 'use behavior_core::migration::Migration;',
            'use behavior_core::canonical::CanonicalError;\nuse behavior_core::migration::Migration;')
        text=replace(text, '''pub type R<T> = Result<T, TrustedError>;''', '''pub type R<T> = Result<T, TrustedError>;

/// Failure to derive a candidate from content before a caller claim exists.
#[derive(Debug, Clone, PartialEq, Eq, thiserror::Error)]
pub enum CandidateContentError {
    #[error(transparent)]
    Hash(#[from] CanonicalError),
    #[error(transparent)]
    Validation(#[from] TrustedError),
}''')
        text=text.replace('Self::from_decoded(claim)', 'Self::from_decoded(claim, None)')
        text=replace(text, '    fn from_decoded(claim: Json) -> R<Self> {',
            '''    /// Derive the closed candidate envelope and its identity from content.
    /// The caller supplies no digest and receives no live commitment authority.
    pub fn from_content(content: &Json) -> Result<Self, CandidateContentError> {
        let hash = document_hash(TAG_CANDIDATE_TRANSITION_V2, content)?;
        let claim = serde_json::json!({
            "format": "behavior.governance_candidate.v2",
            "content": content,
            "transition_hash": hash,
        });
        let claim =
            behavior_core::canonical::strict_value(claim).map_err(|error| TrustedError {
                code: "INVALID_GOVERNANCE_DOCUMENT",
                message: error.to_string(),
            })?;
        // The entire content must survive strict decoding unchanged. The hash
        // belongs only to the exact content seen above, never to a caller claim.
        let derived = (claim.get("content") == Some(content)).then_some(hash);
        Ok(Self::from_decoded(claim, derived)?)
    }

    fn from_decoded(claim: Json, derived: Option<String>) -> R<Self> {''')
        text=replace(text, '        let identity = content_hash(TAG_CANDIDATE_TRANSITION_V2, content)?;',
             '''        let identity = match derived {
            Some(hash) => hash,
            None => content_hash(TAG_CANDIDATE_TRANSITION_V2, content)?,
        };''')
    if path == STORE:
        text=replace(text,'use super::{Json, R, StoreError, hash_of};','use super::{Json, R, StoreError};')
        text=replace(text, '''    let transition = hash_of(
        behavior_verify::hashing::TAG_CANDIDATE_TRANSITION_V2,
        content,
    )?;
    GovernanceCandidate::from_value(
        serde_json::json!({"format":"behavior.governance_candidate.v2",
        "content":content,"transition_hash":transition}),
    )
    .map(Arc::new)
    .map_err(|e| StoreError::BundleInvalid(e.to_string()))''', '''    #[cfg(feature = "validation-work")]
    behavior_core::eval::work::note(|w| {
        w.document_hash_calls += 1;
        w.hash_document_json_bytes += content.to_string().len();
    });
    GovernanceCandidate::from_content(content)
        .map(Arc::new)
        .map_err(|error| StoreError::BundleInvalid(error.to_string()))''')
    return text
