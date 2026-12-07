"""Preserve errors as typed values until the original Store error boundary."""
from patch129 import patch
from store_patch129 import patch_store


def verify_typed(source):
    text=patch(source).decode()
    start='pub type R<T> = Result<T, TrustedError>;'
    typed='''pub type R<T> = Result<T, TrustedError>;

#[derive(Debug, thiserror::Error)]
#[doc(hidden)]
pub enum CandidateConstructionError {
    #[error(transparent)]
    Serialization(#[from] serde_json::Error),
    #[error(transparent)]
    Hash(#[from] behavior_core::canonical::CanonicalError),
    #[error(transparent)]
    Claim(#[from] TrustedError),
}'''
    old='''    pub fn from_transition_content(content: &Json) -> Result<Self, String> {
        let hash_input = serde_json::to_value(content).map_err(|error| error.to_string())?;
        let identity = document_hash(TAG_CANDIDATE_TRANSITION_V2, &hash_input)
            .map_err(|error| error.to_string())?;
        let claim = Self::strict_claim(serde_json::json!({
            "format": "behavior.governance_candidate.v2",
            "content": content,
            "transition_hash": identity,
        }))
        .map_err(|error| error.to_string())?;
        Self::from_decoded(claim, Some((&hash_input, identity))).map_err(|error| error.to_string())
    }'''
    new='''    pub fn from_transition_content(content: &Json) -> Result<Self, CandidateConstructionError> {
        let hash_input = serde_json::to_value(content)?;
        let identity = document_hash(TAG_CANDIDATE_TRANSITION_V2, &hash_input)?;
        let claim = Self::strict_claim(serde_json::json!({
            "format": "behavior.governance_candidate.v2",
            "content": content,
            "transition_hash": identity,
        }))?;
        Ok(Self::from_decoded(claim, Some((&hash_input, identity)))?)
    }'''
    assert text.count(start)==text.count(old)==1
    updated=text.replace(start,typed).replace(old,new)
    assert updated.replace(new,old).replace(typed,start)==text
    return updated.encode()


def store_typed(source):
    text=patch_store(source).decode()
    old='.map_err(StoreError::BundleInvalid)'
    new='.map_err(|error| StoreError::BundleInvalid(error.to_string()))'
    assert text.count(old)==1
    updated=text.replace(old,new)
    assert updated.replace(new,old)==text
    return updated.encode()
