"""Frame the existing Store normalization call through candidate129."""


def patch_store(source):
    text=source.decode()
    original_import="use super::{Json, R, StoreError, hash_of};"
    new_import="use super::{Json, R, StoreError};"
    old='''    let transition = hash_of(
        behavior_verify::hashing::TAG_CANDIDATE_TRANSITION_V2,
        content,
    )?;
    GovernanceCandidate::from_value(
        serde_json::json!({"format":"behavior.governance_candidate.v2",
        "content":content,"transition_hash":transition}),
    )
    .map(Arc::new)
    .map_err(|e| StoreError::BundleInvalid(e.to_string()))'''
    changed='''    #[cfg(feature = "validation-work")]
    behavior_core::eval::work::note(|work| {
        work.document_hash_calls += 1;
        work.hash_document_json_bytes += content.to_string().len();
    });
    GovernanceCandidate::from_transition_content(content)
        .map(Arc::new)
        .map_err(StoreError::BundleInvalid)'''
    assert text.count(original_import)==text.count(old)==1
    updated=text.replace(original_import,new_import).replace(old,changed)
    assert updated.replace(new_import,original_import).replace(changed,old)==text
    return updated.encode()
