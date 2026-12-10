"""Build an independently measurable participant with an exact owned claim."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).absolute().parent
PRIOR = Path("/dev/shm/core038-resident157")
ENDPOINT = Path("/dev/shm/core038-endpoint154-inputs")
VERIFY = "crates/behavior-verify/src/governance/trusted.rs"
MEMO = "crates/behavior-store/src/documents/candidate_memo.rs"
AFFECTED = (VERIFY, MEMO)
sys.path.insert(0, str(ENDPOINT))
from build_pair import file_ref


def once(text, original, changed):
    assert text.count(original) == 1, original
    return text.replace(original, changed)


def update_verify(text):
    text = once(text, "#[derive(Debug, Clone)]\npub struct GovernanceCandidate {",
                """enum CandidateHash<'a> {
    Compute,
    Constructed(String),
    BeforeStrictCodec(&'a Json, String),
}

#[derive(Debug, Clone)]
pub struct GovernanceCandidate {""")
    text = once(text, "Self::from_decoded(claim, None)", "Self::from_decoded(claim, CandidateHash::Compute)")
    text = once(text, "Self::from_decoded(Self::strict_claim(value)?, None)",
                "Self::from_decoded(Self::strict_claim(value)?, CandidateHash::Compute)")
    start = text.index("        // The enclosing claim adds one object and two ordinary strings.")
    end = text.index("    fn strict_claim", start)
    text = text[:start] + """        if behavior_core::canonical::reusable_strict_value_inside(content, 1) {
            Self::from_shallow_content(content.clone())
        } else {
            Self::from_other_content(content)
        }
    }

    /// Build a candidate from owned content. A returned input supplies the exact
    /// pre-codec memo key. Shallow input is moved directly into the claim.
    #[doc(hidden)]
    pub fn from_owned_transition_content(
        content: Json,
    ) -> Result<(Self, Option<Json>), CandidateConstructionError> {
        if behavior_core::canonical::reusable_strict_value_inside(&content, 1) {
            Ok((Self::from_shallow_content(content)?, None))
        } else {
            Ok((Self::from_other_content(&content)?, Some(content)))
        }
    }

    fn from_shallow_content(content: Json) -> Result<Self, CandidateConstructionError> {
        // The enclosing claim adds one object and two ordinary strings.
        // The exact value used for the hash becomes the claim's content.
        let identity = document_hash(TAG_CANDIDATE_TRANSITION_V2, &content)?;
        let mut claim = serde_json::json!({
            "format": "behavior.governance_candidate.v2",
            "content": null,
            "transition_hash": identity,
        });
        claim["content"] = content;
        Ok(Self::from_decoded(claim, CandidateHash::Constructed(identity))?)
    }

    fn from_other_content(content: &Json) -> Result<Self, CandidateConstructionError> {
        let hash_input = serde_json::to_value(content)?;
        let identity = document_hash(TAG_CANDIDATE_TRANSITION_V2, &hash_input)?;
        let claim = serde_json::json!({
            "format": "behavior.governance_candidate.v2",
            "content": content,
            "transition_hash": identity,
        });
        Ok(Self::from_decoded(
            Self::strict_claim(claim)?,
            CandidateHash::BeforeStrictCodec(&hash_input, identity),
        )?)
    }

""" + text[end:]
    text = once(text, "hashed_content: Option<(&Json, String)>", "hashed_content: CandidateHash<'_>")
    text = once(text, """            Some((hashed, identity))
                if behavior_core::canonical::same_json_order(content, hashed) =>""",
                """            CandidateHash::Constructed(identity) => identity,
            CandidateHash::BeforeStrictCodec(hashed, identity)
                if behavior_core::canonical::same_json_order(content, hashed) =>""")
    end = text.index("    pub fn subject(&self) -> Json {")
    head = once(text[:end], """    pub fn as_json(&self) -> Json {
        self.claim.clone()
    }
    pub fn hash(&self) -> &str {
""", """    pub fn as_json(&self) -> Json {
        self.claim.clone()
    }
    #[doc(hidden)]
    pub fn as_json_ref(&self) -> &Json {
        &self.claim
    }
    pub fn hash(&self) -> &str {
""")
    return head + text[end:]


def update_memo(text):
    text = once(text, "    content: Json,\n    candidate: Arc<GovernanceCandidate>,",
                "    pre_codec_content: Option<Json>,\n    candidate: Arc<GovernanceCandidate>,")
    text = once(text, "&candidate.as_json()", "candidate.as_json_ref()")
    text = once(text, "fn compute(content: &Json) -> R<Arc<GovernanceCandidate>> {",
                "fn compute(content: Json) -> R<(GovernanceCandidate, Option<Json>)> {")
    text = once(text, """    GovernanceCandidate::from_transition_content(content)
        .map(Arc::new)
""", """    GovernanceCandidate::from_owned_transition_content(content)
""")
    text = once(text, "            let content = entry.content.as_object()?;",
                """            let content = entry
                .pre_codec_content
                .as_ref()
                .unwrap_or_else(|| entry.candidate.content())
                .as_object()?;""")
    text = once(text, """    let content = Json::Object(header);
    let candidate = compute(&content)?;
    if let Some(memo) = memo
        && eligible(&content, &candidate)
    {
        let entry = Entry {
            content,
""", """    let (candidate, pre_codec_content) = compute(Json::Object(header))?;
    let candidate = Arc::new(candidate);
    if let Some(memo) = memo
        && eligible(pre_codec_content.as_ref().unwrap_or_else(|| candidate.content()), &candidate)
    {
        let entry = Entry {
            pre_codec_content,
""")
    return text


def main():
    source = json.loads((PRIOR / "source-commit.json").read_bytes())
    refs = {row["path"]: row for row in source["files"]}
    origin = json.loads((ENDPOINT / "source-pair.json").read_bytes())["source_arms"]["journal"]["files"]
    for rel, change in ((VERIFY, update_verify), (MEMO, update_memo)):
        base = (PRIOR / ("candidate" if rel == VERIFY else "sources")) / rel
        if rel == VERIFY:
            row = refs[rel]
            assert file_ref(base) == {key: row[key] for key in ("bytes", "sha256")}
        else:
            reference = ENDPOINT / "sources/journal" / rel
            assert file_ref(reference) == {key: origin[rel][key] for key in ("bytes", "sha256")}
            # The prior compiler input differs only by these three private timers.
            clean_text = once(base.read_text(), '        let _trace = crate::trace156::time("candidate_budget");\n', "")
            clean_text = once(clean_text, '        let _trace = crate::trace156::time("candidate_compute");\n', "")
            clean_text = once(clean_text, '        let _trace = crate::trace156::time("candidate_memo");\n', "")
            assert clean_text == reference.read_text()
        dst = ROOT / "candidate" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(change(base.read_text() if rel == VERIFY else clean_text))


if __name__ == "__main__":
    main()
