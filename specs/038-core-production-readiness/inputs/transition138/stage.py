"""Stage the Store-to-backend immutable transition handoff on the composed source."""
import difflib
import hashlib
import json
from pathlib import Path
import subprocess
import sys

F = Path(__file__).absolute().parents[2]
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
STORE = 'crates/behavior-store/src/'
BASE = E / 'recovery133/result.json'
GUARD = E / 'codec136-green/result.json'
PUBLICATION = E / 'research-status136-publication001.json'

TYPE = r'''/// An immutable record paired with the result of its successful hash check.
/// Only Store constructs this value. It conveys no authority to publish.
#[doc(hidden)]
pub struct HashedTransition {
    record: Arc<TransitionRecord>,
    hash: String,
}

impl HashedTransition {
    pub fn record(&self) -> &TransitionRecord {
        &self.record
    }

    pub fn hash(&self) -> &str {
        &self.hash
    }

    pub(crate) fn shared_record(&self) -> Arc<TransitionRecord> {
        Arc::clone(&self.record)
    }
}

'''
BACKEND_METHOD = r'''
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
'''
RECORD_INPUT = r'''#[derive(Clone, Copy)]
pub(crate) enum CommitRecord<'a> {
    Borrowed(&'a TransitionRecord),
    Hashed(&'a HashedTransition),
}

impl<'a> CommitRecord<'a> {
    pub(crate) fn record(self) -> &'a TransitionRecord {
        match self {
            Self::Borrowed(record) => record,
            Self::Hashed(record) => record.record(),
        }
    }

    fn digest(self) -> crate::documents::R<Cow<'a, str>> {
        match self {
            Self::Borrowed(record) => record.hash().map(Cow::Owned),
            Self::Hashed(record) => Ok(Cow::Borrowed(record.hash())),
        }
    }

    fn shared(self) -> Arc<TransitionRecord> {
        match self {
            Self::Borrowed(record) => Arc::new(record.clone()),
            Self::Hashed(record) => record.shared_record(),
        }
    }
}

'''

def once(text, anchor, replacement):
    assert text.count(anchor) == 1, (anchor, text.count(anchor))
    return text.replace(anchor, replacement, 1)

def replace_store(text):
    anchor = '    pub(crate) fn history_with_head('
    text = once(text, anchor, r'''    pub(crate) fn hash_transition(&self, record: TransitionRecord) -> R<HashedTransition> {
        let record = Arc::new(record);
        let hash = self.retained_record_hash(Arc::clone(&record))?;
        Ok(HashedTransition { record, hash })
    }

''' + anchor)
    header = '    fn commit_impl('
    migration = '    /// Applies `migration`'
    start, body = text.split(header)
    action, tail = body.split(migration, 1)
    action = once(action, '        let record = TransitionRecord {',
                  '        let bundle_hash = archived_bundle.hash()?;\n        let record = TransitionRecord {')
    action = once(action, '            bundle: Some(archived_bundle.clone()),',
                  '            bundle: Some(archived_bundle),')
    action = once(action, '            bundle_hash: archived_bundle.hash()?,', '            bundle_hash,')
    action = once(action, '        let record_id = self.retained_record_hash(Arc::new(record.clone()))?;',
                  '        let record = self.hash_transition(record)?;\n        let record_id = record.hash().to_owned();')
    action = once(action, '            &record,\n            Some((&head.last_record, &record_id)),',
                  '            record.record(),\n            Some((&head.last_record, &record_id)),')
    action = once(action, '            .commit(\n', '            .commit_hashed(\n')
    action = once(action, 'record\n                        .authorization',
                  'record\n                        .record()\n                        .authorization')
    text = start + header + action + migration + tail
    anchor = '/// Engine-owned store semantics over any [`Backend`].'
    return once(text, anchor, TYPE + anchor)

def replace_lib(text):
    suffix = '    ) -> Result<CasOutcome, BackendError>;\n}\n'
    return once(text, suffix, suffix[:-2] + BACKEND_METHOD + '}\n')

def replace_memory(text):
    anchor = 'use std::'
    first = text.index(anchor)
    text = text[:first] + 'use crate::store::HashedTransition;\nuse std::borrow::Cow;\n' + text[first:]
    anchor = 'impl InMemoryBackend {'
    text = once(text, anchor, RECORD_INPUT + anchor)
    text = once(text, '    pub(crate) fn check_commit_product(', '    fn check_commit_product(')
    head, tail = text.split('    fn commit(\n')
    head = head.replace('        record: &TransitionRecord,\n', "        input: CommitRecord<'_>,\n")
    head = once(head, '        let mut expected_versions = record.new_versions.clone();',
                '        let record = input.record();\n        let mut expected_versions = record.new_versions.clone();')
    head = once(head, '        let hash = record.hash().map_err(|e| BackendError(e.to_string()))?;',
                '        let hash = input.digest().map_err(|e| BackendError(e.to_string()))?;')
    head = once(head, '            || new_head.last_record != hash', '            || new_head.last_record != hash.as_ref()')
    head = once(head, '                migration_record: hash,', '                migration_record: hash.into_owned(),')
    head = once(head, '            record,\n            new_head,', '            input,\n            new_head,')
    head = once(head, '        self.records.push(Arc::new(record.clone()));', '        self.records.push(input.shared());')
    tail = once(tail, '            record,\n            new_head,',
                '            CommitRecord::Borrowed(record),\n            new_head,')
    assert tail.endswith('    }\n}\n')
    hashed = r'''
    fn commit_hashed(
        &mut self,
        expected_last_record: &str,
        versions: &[EntityVersion],
        removals: &[EntityKey],
        ref_changes: &[RefChange],
        record: &HashedTransition,
        new_head: &Head,
    ) -> Result<CasOutcome, BackendError> {
        #[cfg(feature = "validation-work")]
        behavior_core::eval::work::note(|w| w.backend_commits += 1);
        self.commit_with_publication(
            expected_last_record,
            versions,
            removals,
            ref_changes,
            CommitRecord::Hashed(record),
            new_head,
            || Ok(()),
        )
    }
'''
    return head + '    fn commit(\n' + tail[:-2] + hashed + '}\n'

def replace_journal(text):
    text = once(text, 'use serde::{Deserialize, Serialize};',
                'use crate::memory::CommitRecord;\nuse crate::store::HashedTransition;\n'
                'use serde::{Deserialize, Serialize};\nuse std::borrow::Cow;')
    text = once(text, 'enum Entry {', "enum Entry<'a> {")
    text = once(text, '        record: Box<TransitionRecord>,', "        record: Cow<'a, TransitionRecord>,")
    text = once(text, 'Result<Option<Entry>, BackendError>', "Result<Option<Entry<'static>>, BackendError>")
    text = once(text, 'entry: &Entry)', "entry: &Entry<'_>)")
    start = text.index('    fn commit(\n')
    end = text.index('\n}\n', start)
    method = text[start:end]
    assert method.count('        self.with_cache(|cache| {') == 1
    old_sig, original = method.split('        self.with_cache(|cache| {', 1)
    helper = once(old_sig, '    fn commit(\n', '    #[allow(clippy::too_many_arguments)]\n    fn commit_record(\n')
    helper = once(helper, '        &mut self,', '        &self,')
    helper = once(helper, '        record: &TransitionRecord,', "        input: CommitRecord<'_>,")
    original = once(original, 'expected, versions, removals, refs, record, head,', 'expected, versions, removals, refs, input, head,')
    original = once(original, '                    record.position,', '                    input.record().position,')
    original = once(original, '                        record: Box::new(record.clone()),',
                    '                        record: Cow::Borrowed(input.record()),')
    helper += '        self.with_cache(|cache| {' + original
    fallback = old_sig + r'''        self.commit_record(expected, versions, removals, refs, CommitRecord::Borrowed(record), head)
    }'''
    hashed = once(old_sig, '    fn commit(\n', '    fn commit_hashed(\n')
    hashed = once(hashed, '        record: &TransitionRecord,', '        record: &HashedTransition,')
    hashed += r'''        self.commit_record(expected, versions, removals, refs, CommitRecord::Hashed(record), head)
    }'''
    text = text[:start] + fallback + '\n' + hashed + text[end:]
    insertion = '    fn publish(&self,'
    text = once(text, insertion, helper + '\n' + insertion)
    text = once(text, '        for mode in ["moved", "invalid", "error", "success"] {',
                '        let hashed = reference.hash_transition(record.clone()).unwrap();\n'
                '        for input in [CommitRecord::Borrowed(&record), CommitRecord::Hashed(&hashed)] {\n'
                '        for mode in ["moved", "invalid", "error", "success"] {')
    text = once(text, '                &record,\n                &supplied_head,',
                '                input,\n                &supplied_head,')
    body = '                    assert_eq!(publications.get(), 1);\n                }\n                _ => unreachable!(),'
    text = once(text, body, r'''                    assert_eq!(publications.get(), 1);
                    let shared = cache.record_shared(1).unwrap().unwrap();
                    assert_eq!(shared.as_ref(), &record);
                    let same_owner = std::sync::Arc::ptr_eq(&shared, &hashed.shared_record());
                    assert_eq!(same_owner, matches!(input, CommitRecord::Hashed(_)));
                }
                _ => unreachable!(),''')
    marker = '    // This runs normally as a no-op in the suite.'
    before, after = text.split(marker)
    index = before.rfind('        }\n    }\n\n')
    assert index > 0
    before = before[:index] + '        }\n' + before[index:]
    return before + marker + after

PATCHES = {'lib.rs': replace_lib, 'memory.rs': replace_memory,
           'journal.rs': replace_journal, 'store.rs': replace_store}

def main():
    directory = Path(sys.argv[1])
    assert len(sys.argv) == 2 and directory.parent == Path('/dev/shm')
    old = json.loads(BASE.read_bytes())
    guard = json.loads(GUARD.read_bytes())
    publication = json.loads(PUBLICATION.read_bytes())
    assert old['source_unchanged'] and old['exact_unchanged_products'] == 22
    assert old['native_source_manifest'] == guard['source_manifest']
    assert publication['branch_head_verified']
    rustfmt = json.loads((F / 'inputs/tools.json').read_bytes())['native']['rustfmt']
    assert hashlib.sha256(Path(rustfmt['path']).read_bytes()).hexdigest() == rustfmt['sha256']
    directory.mkdir(mode=0o700)
    changes = []
    patch = []
    for leaf, edit in PATCHES.items():
        name = STORE + leaf
        ref = (guard if leaf == 'journal.rs' else old)['staged'][name]
        original = Path(ref['path']).read_bytes()
        digest = hashlib.sha256(original).hexdigest()
        assert digest == ref['sha256']
        if leaf == 'journal.rs':
            published, = (x for x in publication['files'] if x['path'] == name)
            assert published['sha256'] == digest
        candidate = directory / leaf
        candidate.write_text(edit(original.decode()))
        subprocess.run([rustfmt['path'], '--edition', '2024', '--config', 'skip_children=true',
                        str(candidate)], check=True)
        formatted = candidate.read_bytes()
        assert original != formatted
        patch.extend(difflib.unified_diff(original.decode().splitlines(keepends=True),
                                         formatted.decode().splitlines(keepends=True),
                                         fromfile='a/' + name, tofile='b/' + name))
        changes.append(dict(path=name, baseline_sha256=digest, sha256=hashlib.sha256(formatted).hexdigest(),
                            bytes=len(formatted)))
    (directory / 'candidate.patch').write_text(''.join(patch))
    print(json.dumps(dict(format='core038.transition-handoff138-source.v1', paths=changes,
                          compiled=False, runtime_tested=False, whole_product_complete=False), indent=2))

if __name__ == '__main__':
    main()
