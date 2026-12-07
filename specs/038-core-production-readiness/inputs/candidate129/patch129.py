"""Frame the candidate outside the production checkout."""


def patch(source):
    text = source.decode()
    frames = [
        (
            "        Self::from_decoded(claim)\n    }\n\n    /// Validate a materialized claim",
            "        Self::from_decoded(claim, None)\n    }\n\n    /// Validate a materialized claim",
        ),
        (
            '''        let claim =
            behavior_core::canonical::strict_value(value).map_err(|error| TrustedError {
                code: "INVALID_GOVERNANCE_DOCUMENT",
                message: error.to_string(),
            })?;
        Self::from_decoded(claim)
    }

    fn from_decoded(claim: Json) -> R<Self> {''',
            '''        Self::from_decoded(Self::strict_claim(value)?, None)
    }

    /// Construct a claim from exact transition content using the same preliminary
    /// identity calculation and error messages as Store normalization.
    #[doc(hidden)]
    pub fn from_transition_content(content: &Json) -> Result<Self, String> {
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
    }

    fn strict_claim(value: Json) -> R<Json> {
        behavior_core::canonical::strict_value(value).map_err(|error| TrustedError {
            code: "INVALID_GOVERNANCE_DOCUMENT",
            message: error.to_string(),
        })
    }

    fn from_decoded(claim: Json, hashed_content: Option<(&Json, String)>) -> R<Self> {''',
        ),
        (
            '''        let identity = content_hash(TAG_CANDIDATE_TRANSITION_V2, content)?;
        if identity != body.transition_hash {''',
            '''        let identity = match hashed_content {
            Some((hashed, identity)) if same_json_order(content, hashed) => identity,
            _ => content_hash(TAG_CANDIDATE_TRANSITION_V2, content)?,
        };
        if identity != body.transition_hash {''',
        ),
        (
            '''#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct CandidateRead {''',
            '''// Compare the values' serialization order as well as their leaves.
fn same_json_order(left: &Json, right: &Json) -> bool {
    match (left, right) {
        (Json::Object(left), Json::Object(right)) => {
            left.len() == right.len()
                && left.iter().zip(right).all(|((key, value), (other_key, other_value))| {
                    key == other_key && same_json_order(value, other_value)
                })
        }
        (Json::Array(left), Json::Array(right)) => {
            left.len() == right.len()
                && left.iter().zip(right).all(|(value, other)| same_json_order(value, other))
        }
        _ => left == right,
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct CandidateRead {''',
        ),
    ]
    edited = text
    for before, after in frames:
        assert edited.count(before) == 1
        edited = edited.replace(before, after)
    inverse = edited
    for before, after in reversed(frames):
        assert inverse.count(after) == 1
        inverse = inverse.replace(after, before)
    assert inverse == text
    return edited.encode()
