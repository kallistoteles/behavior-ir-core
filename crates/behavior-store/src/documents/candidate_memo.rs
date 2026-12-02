//! Bounded reuse of successful pure normalization, owned by one Store.
//! No entry establishes current state, authorization, semantic validity or acceptance.
use super::{Json, R, StoreError, hash_of};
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
    content: Json,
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
fn eligible(content: &Json, candidate: &GovernanceCandidate) -> bool {
    let mut budget = Budget(0);
    serde_json::to_writer(&mut budget, content).is_ok()
        && serde_json::to_writer(&mut budget, &candidate.as_json()).is_ok()
}
fn compute(content: &Json) -> R<Arc<GovernanceCandidate>> {
    #[cfg(all(test, feature = "validation-work"))]
    NORMALIZATION_WORK.with(|count| count.set(count.get().saturating_add(1)));
    let transition = hash_of(
        behavior_verify::hashing::TAG_CANDIDATE_TRANSITION_V2,
        content,
    )?;
    GovernanceCandidate::from_value(
        serde_json::json!({"format":"behavior.governance_candidate.v2",
        "content":content,"transition_hash":transition}),
    )
    .map(Arc::new)
    .map_err(|e| StoreError::BundleInvalid(e.to_string()))
}
/// Called only after the original format/history/state/store prechecks.
/// The exact content is this pure computation's entire input; errors are never cached.
pub(super) fn normalize(content: &Json) -> R<Arc<GovernanceCandidate>> {
    let Some(memo) = ACTIVE.with(|active| active.borrow().clone()) else {
        return compute(content);
    };
    let hit = memo.lock().ok().and_then(|memo| {
        memo.entries
            .iter()
            .find(|entry| entry.content == *content)
            .map(|entry| Arc::clone(&entry.candidate))
    });
    if let Some(candidate) = hit {
        return Ok(candidate);
    }
    let candidate = compute(content)?;
    if eligible(content, &candidate) {
        // Clone before locking; computation and public-result cloning never hold the memo lock.
        let entry = Entry {
            content: content.clone(),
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
