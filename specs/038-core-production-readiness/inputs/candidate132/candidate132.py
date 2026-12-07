"""Stage borrowed candidate content reuse while preserving cold normalization."""

PREVIOUS_HEADER='''        let content = serde_json::json!({"kind":"action","store":self.store,"evaluated_history":history,"behavior_version":self.behavior_version,"record":self.record,
            "entity_declarations":self.entity_declarations,"read_set":self.read_set,"read_facts":if self.read_facts.is_null(){serde_json::json!({})}else{self.read_facts.clone()},"write_set":self.write_set,"write_lifecycle":self.write_lifecycle});
        candidate_memo::normalize(&content)'''
BORROWED_HEADER='''        let empty_facts = Json::Object(serde_json::Map::new());
        let facts = if self.read_facts.is_null() {
            &empty_facts
        } else {
            &self.read_facts
        };
        let Json::Object(header) = serde_json::json!({
            "kind": "action",
            "store": self.store,
            "evaluated_history": history,
            "behavior_version": self.behavior_version,
            "record": null,
            "entity_declarations": self.entity_declarations,
            "read_set": self.read_set,
            "read_facts": null,
            "write_set": self.write_set,
            "write_lifecycle": self.write_lifecycle,
        }) else {
            unreachable!("candidate header is a JSON object");
        };
        candidate_memo::normalize(header, &self.record, facts)'''

PREVIOUS_MEMO='''/// Called only after the original format/history/state/store prechecks.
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
}'''
BORROWED_MEMO='''/// Called only after the original format/history/state/store prechecks.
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
            let content = entry.content.as_object()?;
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
    let content = Json::Object(header);
    let candidate = compute(&content)?;
    if let Some(memo) = memo
        && eligible(&content, &candidate)
    {
        let entry = Entry {
            content,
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
}'''

PROBE_API='''
#[cfg(probe132)]
pub fn probe132_memo<T>(operation: impl FnOnce() -> T) -> T {
    let memo = candidate_memo::new();
    let _scope = candidate_memo::scope(Some(&memo));
    operation()
}

#[cfg(probe132)]
pub fn probe132_candidate(
    bundle: &CommitBundle,
) -> R<std::sync::Arc<behavior_verify::governance::trusted::GovernanceCandidate>> {
    bundle.governance_candidate_shared()
}
'''

TARGETS={
    'crates/behavior-store/src/documents.rs':(PREVIOUS_HEADER, BORROWED_HEADER),
    'crates/behavior-store/src/documents/candidate_memo.rs':(PREVIOUS_MEMO, BORROWED_MEMO),
}

def patch(path, data):
    text=data.decode()
    previous, changed=TARGETS[path]
    assert text.count(previous)==1 and changed not in text
    replaced=text.replace(previous,changed)
    assert replaced.replace(changed,previous)==text
    return replaced.encode()
