"""Private source probes for the same composed endpoint. No protocol changes."""
from pathlib import Path

PREFIX = 'crates/behavior-store/src/'
SPANS = {
    'store/session.rs': [
        ('pub fn prepare(', 'prepare', True),
        ('pub fn commit_with_recovery(', 'commit', True),
        ('pub fn deliver<W: Write>(', 'deliver', True),
        ('fn accepted(', 'session_acceptance', False),
        ('fn require_current(', 'session_current_check', False),
    ],
    'store.rs': [
        ('pub fn current_history(', 'current_history', False),
        ('pub fn history_at(', 'history_at', False),
        ('pub(crate) fn history_with_head(', 'history_with_head', False),
        ('pub(crate) fn hash_transition(', 'event_hash', False),
        ('fn bind_schema(', 'bind_schema', False),
        ('fn capture_invocation_provenance(', 'provenance', False),
        ('fn commit_impl(', 'store_commit', False),
        ('fn rederive_for(', 'rederive', False),
        ('fn validate_snapshot(', 'validate_snapshot', False),
        ('fn validate_snapshot_full(', 'validate_snapshot_full', False),
    ],
    'documents.rs': [
        ('pub fn hash_of<T: Serialize>', 'canonical_document_hash', False),
        ('pub(crate) fn governance_candidate_shared(', 'candidate', False),
    ],
    'recovery.rs': [
        ('pub(crate) fn capture(', 'provenance_check', False),
    ],
    'journal.rs': [
        ('fn refresh(', 'journal_refresh', False),
        ('fn with_cache<T>(', 'journal_access', False),
        ('fn commit_record(', 'journal_commit', False),
        ('fn save_operation(', 'journal_save_support', False),
    ],
    'store/incremental/mod.rs': [
        ('fn validate_incremental_child_at(', 'incremental_child', False),
        ('fn carry_incremental_child(', 'carry_incremental_child', False),
    ],
}
def replace_once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)

def expression(text, expr, phase):
    return replace_once(text, expr, '{ let _trace = crate::Trace146::open("' + phase + '"); ' + expr + ' }')

def edit(rel, text):
    name = rel.removeprefix(PREFIX)
    if name == 'lib.rs':
        return text + '\n' + Path(__file__).with_name('trace.rs').read_text()
    for marker, phase, root in SPANS.get(name, []):
        assert text.count(marker) == 1, (name, marker)
        start = text.index(marker)
        end = text.index('{', start) + 1
        method = 'begin' if root else 'open'
        text = text[:end] + f'\n        let _trace = crate::Trace146::{method}("{phase}");' + text[end:]
    if name == 'store.rs':
        start = text.index('    fn capture_invocation_provenance(')
        end = text.index('    fn retain_checked(', start)
        scope = text[start:end]
        for expr, phase in [('original.to_json_string()', 'provenance_reply_encode'),
                             ('behavior_core::serialize::to_wire_json(module)', 'provenance_module_encode')]:
            scope = expression(scope, expr, phase)
        text = text[:start]+scope+text[end:]
        start = text.index('    fn commit_impl(')
        end = text.index("    pub fn migrate(", start)
        scope = expression(text[start:end], 'archived_bundle.hash()?', 'archived_bundle_hash')
        text = text[:start]+scope+text[end:]
    if name == 'journal.rs':
        start = text.index('    fn publish_document<')
        end = text.index('\n}\nmacro_rules!', start)
        scope = text[start:end]
        scope = replace_once(scope, '        let value =', '''        let prefix = if filename.starts_with("operation-") { "support" } else { "event" };
        let _trace = crate::Trace146::open(prefix);
        let value =''')
        for expr, phase in [
            ('serde_json::to_value(entry).map_err(error)?', 'journal_serde'),
            ('behavior_core::canonical::to_canonical_string(&value).map_err(error)?', 'journal_canonical'),
            ('drop(behavior_core::canonical::strict_value(value).map_err(error)?)', 'journal_strict_guard'),
            ('file.sync_all().map_err(error)?', 'journal_file_sync'),
            ('self.directory.sync_all().map_err(error)?', 'journal_directory_sync'),
        ]:
            scope = expression(scope, expr, phase)
        text = text[:start]+scope+text[end:]
    return text
