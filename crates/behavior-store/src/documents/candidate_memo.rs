//! Bounded reuse of successful pure normalization, owned by one Store.
//! No entry establishes current state, authorization, semantic validity or acceptance.
use super::{Json, R, StoreError};
use behavior_verify::governance::trusted::GovernanceCandidate;
use std::{
    cell::RefCell,
    io::Write,
    marker::PhantomData,
    rc::Rc,
    sync::{Arc, Mutex},
};

#[cfg(all(test, feature = "validation-work"))]
thread_local! {
    static NORMALIZATION_WORK: std::cell::Cell<usize> = const { std::cell::Cell::new(0) };
}
#[cfg(all(test, feature = "validation-work"))]
pub(crate) fn reset_normalization_work() {
    NORMALIZATION_WORK.with(|count| count.set(0));
}
#[cfg(all(test, feature = "validation-work"))]
pub(crate) fn normalization_work() -> usize {
    NORMALIZATION_WORK.with(std::cell::Cell::get)
}

const MAX_ENTRIES: usize = 2;
const MAX_ENCODED_BYTES: usize = 1024 * 1024;
struct Entry {
    pre_codec_content: Option<Json>,
    candidate: Arc<GovernanceCandidate>,
}
#[derive(Default)]
pub(crate) struct Memo {
    entries: Vec<Entry>,
}
pub(crate) type Shared = Arc<Mutex<Memo>>;
pub(crate) fn new() -> Shared {
    Arc::new(Mutex::new(Memo::default()))
}
thread_local! { static ACTIVE: RefCell<Option<Shared>> = const { RefCell::new(None) }; }
/// A synchronous, thread-bound scope. Nested/reentrant Stores restore their predecessor.
pub(crate) struct Scope {
    previous: Option<Shared>,
    thread: PhantomData<Rc<()>>,
}
pub(crate) fn scope(memo: Option<&Shared>) -> Scope {
    let previous = ACTIVE.with(|active| active.replace(memo.cloned()));
    Scope {
        previous,
        thread: PhantomData,
    }
}
impl Drop for Scope {
    fn drop(&mut self) {
        ACTIVE.with(|active| active.replace(self.previous.take()));
    }
}

struct Budget(usize);
impl Write for Budget {
    fn write(&mut self, bytes: &[u8]) -> std::io::Result<usize> {
        if bytes.len() > MAX_ENCODED_BYTES - self.0 {
            return Err(std::io::Error::other("candidate memo budget"));
        }
        self.0 += bytes.len();
        Ok(bytes.len())
    }
    fn flush(&mut self) -> std::io::Result<()> {
        Ok(())
    }
}
fn eligible(pre_codec_content: Option<&Json>, candidate: &GovernanceCandidate) -> bool {
    if pre_codec_content.is_none()
        && let Some(bytes) = candidate.memo_encoded_len()
    {
        return bytes <= MAX_ENCODED_BYTES;
    }
    let content = pre_codec_content.unwrap_or_else(|| candidate.content());
    let mut budget = Budget(0);
    serde_json::to_writer(&mut budget, content).is_ok()
        && serde_json::to_writer(&mut budget, candidate.as_json_ref()).is_ok()
}
fn compute(content: Json) -> R<(GovernanceCandidate, Option<Json>)> {
    #[cfg(all(test, feature = "validation-work"))]
    NORMALIZATION_WORK.with(|count| count.set(count.get().saturating_add(1)));
    #[cfg(feature = "validation-work")]
    behavior_core::eval::work::note(|work| {
        work.document_hash_calls += 1;
        work.hash_document_json_bytes += content.to_string().len();
    });
    GovernanceCandidate::from_owned_transition_content(content)
        .map_err(|error| StoreError::BundleInvalid(error.to_string()))
}
/// Called only after the original format/history/state/store prechecks.
/// The complete content determines normalization. A hit compares every field
/// while borrowing the two potentially large JSON values.
pub(super) fn normalize(
    mut header: serde_json::Map<String, Json>,
    record: &Json,
    read_facts: &Json,
) -> R<Arc<GovernanceCandidate>> {
    let memo = ACTIVE.with(|active| active.borrow().clone());
    let hit = memo.as_ref().and_then(|memo| {
        let memo = memo.lock().ok()?;
        memo.entries.iter().find_map(|entry| {
            let content = entry
                .pre_codec_content
                .as_ref()
                .unwrap_or_else(|| entry.candidate.content())
                .as_object()?;
            (content.len() == header.len()
                && content.get("record") == Some(record)
                && content.get("read_facts") == Some(read_facts)
                && header
                    .iter()
                    .filter(|(key, _)| !matches!(key.as_str(), "record" | "read_facts"))
                    .all(|(key, value)| content.get(key) == Some(value)))
            .then(|| Arc::clone(&entry.candidate))
        })
    });
    if let Some(candidate) = hit {
        return Ok(candidate);
    }

    header.insert("record".into(), serde_json::json!(record));
    header.insert("read_facts".into(), serde_json::json!(read_facts));
    let (candidate, pre_codec_content) = compute(Json::Object(header))?;
    let candidate = Arc::new(candidate);
    if let Some(memo) = memo
        && eligible(pre_codec_content.as_ref(), &candidate)
    {
        let entry = Entry {
            pre_codec_content,
            candidate: Arc::clone(&candidate),
        };
        if let Ok(mut memo) = memo.lock() {
            if memo.entries.len() == MAX_ENTRIES {
                memo.entries.remove(0);
            }
            memo.entries.push(entry);
        }
    }
    Ok(candidate)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn encoded_budget_stops_without_an_unbounded_output_buffer() {
        let mut budget = Budget(0);
        assert!(serde_json::to_writer(&mut budget, &serde_json::json!({"x":"ok"})).is_ok());
        assert!(budget.0 <= MAX_ENCODED_BYTES);
        let mut budget = Budget(MAX_ENCODED_BYTES);
        assert!(budget.write_all(b"x").is_err());
        assert_eq!(budget.0, MAX_ENCODED_BYTES);
    }
}
