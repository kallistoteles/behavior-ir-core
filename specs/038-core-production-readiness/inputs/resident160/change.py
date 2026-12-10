"""Use the existing serialized hash input and borrowed decision validator."""

import hashlib
import json
from pathlib import Path
import sys
import urllib.request

ROOT = Path(__file__).absolute().parent
PRIOR = Path("/dev/shm/core038-resident159")
BEFORE = Path("/dev/shm/core038-resident158")
OLDER = Path("/dev/shm/core038-resident157")
ENDPOINT = Path("/dev/shm/core038-endpoint154-inputs")
CORE = "crates/behavior-core/src/"
CANONICAL = CORE + "canonical.rs"
RECORD = CORE + "record.rs"
VERIFY = "crates/behavior-verify/src/governance/trusted.rs"
MEMO = "crates/behavior-store/src/documents/candidate_memo.rs"
AFFECTED = (CANONICAL, RECORD, VERIFY, MEMO)
sys.path.insert(0, str(ENDPOINT))
from build_pair import file_ref


def once(text, original, changed):
    assert text.count(original) == 1, original
    return text.replace(original, changed)


def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def fetch(path):
    request = urllib.request.Request(
        "https://api.github.com/repos/kallistoteles/behavior-ir-core/" + path,
        headers={"User-Agent": "core-qualification"},
    )
    with urllib.request.urlopen(request, timeout=15) as result:
        body = result.read(1024**2 + 1)
    assert len(body) <= 1024**2
    return json.loads(body)


def baseline():
    profile = json.loads((ROOT / "profile.json").read_bytes())
    native = fetch("git/commits/" + profile["base_commit"])
    assert native["sha"] == profile["base_commit"] and native["tree"]["sha"] == profile["base_tree"]
    return native


def edit(rel, text):
    if rel == CANONICAL:
        text = once(text, """pub fn tagged_hash(tag: &str, doc: &Value) -> Result<String, CanonicalError> {
    let text""", """pub fn tagged_hash(tag: &str, doc: &Value) -> Result<String, CanonicalError> {
    tagged_hash_with_len(tag, doc).map(|(hash, _)| hash)
}

/// Return the tagged identity and encoded size of its JSON input.
/// The size excludes a top-level hash field when the algorithm omits it.
#[doc(hidden)]
pub fn tagged_hash_with_len(tag: &str, doc: &Value) -> Result<(String, usize), CanonicalError> {
    let text""")
        return once(text, "    Ok(tagged_hash_canonical_text(tag, &text))",
                    "    Ok((tagged_hash_canonical_text(tag, &text), text.len()))")
    if rel == RECORD:
        return once(text, "    fn from_decoded(json: Json) -> Result<Self, RecordError> {",
                    """    /// Check the same value and errors as from_value without taking a copy.
    #[doc(hidden)]
    pub fn validate_value(value: &Json) -> Result<(), RecordError> {
        if let Some(strict) = crate::canonical::borrow_strict_value(value) {
            Self::validate_decoded(strict)?;
        } else {
            let strict = crate::canonical::decode_strict(&value.to_string())
                .map_err(|error| record_error(error.to_string()))?;
            Self::validate_decoded(&strict)?;
        }
        Ok(())
    }

    fn from_decoded(json: Json) -> Result<Self, RecordError> {""")
    if rel == VERIFY:
        text = once(text, """pub struct GovernanceCandidate {
    claim: Json,
    identity: String,
}""", """pub struct GovernanceCandidate {
    claim: Json,
    identity: String,
    memo_encoded_len: Option<usize>,
}""")
        a = text.index("    fn from_shallow_content(")
        b = text.index("    fn from_other_content(", a)
        text = text[:a] + """    fn from_shallow_content(content: Json) -> Result<Self, CandidateConstructionError> {
        // The enclosing claim adds one object and two ordinary strings.
        // The exact value used for the hash becomes the claim's content.
        let (identity, content_len) = behavior_core::canonical::tagged_hash_with_len(
            TAG_CANDIDATE_TRANSITION_V2,
            &content,
        )?;
        let mut claim = serde_json::json!({
            "format": "behavior.governance_candidate.v2",
            "content": null,
            "transition_hash": identity,
        });
        // Replace the JSON null token with the exact encoding used for hashing.
        // Charge both the original content and the full claim under the memo's old limit.
        let memo_encoded_len = if content.get("hash").is_none() {
            content_len.checked_mul(2).and_then(|payload| {
                let wrapper = serde_json::to_string(&claim).ok()?.len().checked_sub("null".len())?;
                payload.checked_add(wrapper)
            })
        } else {
            None
        };
        claim["content"] = content;
        let mut result = Self::from_decoded(claim, CandidateHash::Constructed(identity))?;
        result.memo_encoded_len = memo_encoded_len;
        Ok(result)
    }

""" + text[b:]
        text = once(text, "behavior_core::DecisionRecord::from_value(record.clone()).map_err(|e| {",
                    "behavior_core::DecisionRecord::validate_value(record).map_err(|e| {")
        end = text.index("    pub fn subject(&self) -> Json {")
        head = once(text[:end], "        Ok(Self { claim, identity })",
                    """        Ok(Self { claim, identity, memo_encoded_len: None })""")
        head = once(head, "    pub fn hash(&self) -> &str {",
                    """    /// Exact combined encoded size for the memo when the owned content was moved unchanged.
    #[doc(hidden)]
    pub fn memo_encoded_len(&self) -> Option<usize> {
        self.memo_encoded_len
    }
    pub fn hash(&self) -> &str {""")
        return head + text[end:]
    assert rel == MEMO
    text = once(text, """fn eligible(content: &Json, candidate: &GovernanceCandidate) -> bool {
    let mut budget = Budget(0);""",
                """fn eligible(pre_codec_content: Option<&Json>, candidate: &GovernanceCandidate) -> bool {
    if pre_codec_content.is_none()
        && let Some(bytes) = candidate.memo_encoded_len()
    {
        return bytes <= MAX_ENCODED_BYTES;
    }
    let content = pre_codec_content.unwrap_or_else(|| candidate.content());
    let mut budget = Budget(0);""")
    return once(text, """        && eligible(
            pre_codec_content
                .as_ref()
                .unwrap_or_else(|| candidate.content()),
            &candidate,
        )""", """        && eligible(pre_codec_content.as_ref(), &candidate)""")


def main():
    native = baseline()
    compiler = json.loads((PRIOR / "build.json").read_bytes())
    fields = []
    for rel in AFFECTED:
        path = (OLDER if rel in (CANONICAL, RECORD) else BEFORE) / "candidate" / rel
        data = path.read_bytes()
        blob = git_blob(data)
        exact = fetch("contents/" + rel + "?ref=" + native["sha"])
        assert exact["sha"] == blob and exact["size"] == len(data)
        compiled_path = PRIOR / "sources" / rel
        assert file_ref(compiled_path) == compiler["input_compiler_sources"][rel]
        if rel == MEMO:
            compiled = compiled_path.read_text()
            for name in ("candidate_budget", "candidate_compute", "candidate_memo"):
                compiled = once(compiled, '    let _trace = crate::trace156::time("' + name + '");\n', "")
            assert compiled.encode() == data
        else:
            assert compiled_path.read_bytes() == data
        output = ROOT / "candidate" / rel
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(edit(rel, data.decode()))
        fields.append({"path": rel, "base_blob": blob})
    (ROOT / "initial-binding.json").write_text(json.dumps({
        "base_commit": native["sha"], "base_tree": native["tree"]["sha"], "files": fields,
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
