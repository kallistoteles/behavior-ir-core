"""Inject timing probes into separate, source-pinned release sources."""
STORE='crates/behavior-store/src/'

HUNK={
'store/session.rs':[
 ('pub fn commit_with_recovery(&mut self, operation_id: &str) -> R<Confirmed> {','commit_with_recovery'),
 ('fn accepted(&mut self, parent: &HistoryRef, publication: Committed) -> Confirmed {','session_accepted'),
],
'store.rs':[
 ('fn retained_record_hash(&self, record: Arc<TransitionRecord>) -> R<String> {','store_record_hash'),
 ('let mut archived_bundle = bundle.clone();','store_commit'),
 ('let behavior = behavior_core::serialize::to_wire_json(module);','store_provenance', 'fn capture_invocation_provenance('),
 ('if schema(module).hash != at_schema.hash {','store_rederive','fn rederive_for('),
],
'documents.rs':[
 ('if self.format != TAG_COMMIT_BUNDLE_V2 {','bundle_candidate','fn governance_candidate_shared('),
 ('self.check_kind()?;','event_hash','impl TransitionRecord {'),
],
'documents/candidate_memo.rs':[
 ('pub(super) fn normalize(content: &Json) -> R<Arc<GovernanceCandidate>> {','candidate_normalize'),
 ('fn compute(content: &Json) -> R<Arc<GovernanceCandidate>> {','candidate_compute'),
],
'recovery.rs':[
 ('let invalid = || crate::documents::StoreError::Contract {','provenance_capture','fn capture_with('),
],
'journal.rs':[
 ('let mut cache = self.cache.lock().map_err(error)?;','journal_access','fn with_cache<T>('),
 ('let value = serde_json::to_value(entry).map_err(error)?;',None,'fn publish_document<T: Serialize>('),
],
}

REPLACE={
'journal.rs':[
 ('let value = serde_json::to_value(entry).map_err(error)?;',
  'let value = { let _span = crate::Trace131::open("journal_serde"); serde_json::to_value(entry).map_err(error)? };'),
 ('let bytes = behavior_core::canonical::to_canonical_string(&value).map_err(error)?;',
  'let bytes = { let _span = crate::Trace131::open("journal_canonical"); behavior_core::canonical::to_canonical_string(&value).map_err(error)? };'),
 ('            file.sync_all().map_err(error)?;\n            boundary("after-file-sync", filename)?;',
  '            { let _span = crate::Trace131::open("journal_file_sync"); file.sync_all().map_err(error)?; }\n            boundary("after-file-sync", filename)?;'),
 ('            self.directory.sync_all().map_err(error)?;\n            boundary("after-directory-sync", filename)',
  '            { let _span = crate::Trace131::open("journal_directory_sync"); self.directory.sync_all().map_err(error)?; }\n            boundary("after-directory-sync", filename)'),
],
'recovery.rs':[
 ('let program = behavior_core::serialize::to_wire_json(module);',
  'let program = { let _span = crate::Trace131::open("provenance_program"); behavior_core::serialize::to_wire_json(module) };'),
 ('        let reproduced = match retained {',
  '        let reproduced = { let _span = crate::Trace131::open("provenance_replay"); match retained {'),
 ('        .map_err(|_| invalid())?;\n        if reproduced.to_json_string() != observation || reproduced.diagnostics() != diagnostics {',
  '        .map_err(|_| invalid())? };\n        let same_bytes = { let _span = crate::Trace131::open("provenance_response_encode"); reproduced.to_json_string() == observation };\n        if !same_bytes || reproduced.diagnostics() != diagnostics {'),
],
}
REVERSED={'store_commit','store_provenance','store_rederive','bundle_candidate','event_hash','provenance_capture','journal_access'}

TRACE='''
struct Trace131 {
    phase: &'static str,
    start: std::time::Instant,
    restore: Option<bool>,
}
static TRACE131_ORIGIN: std::sync::OnceLock<std::time::Instant> = std::sync::OnceLock::new();
thread_local! {
    static TRACE131_ACTIVE: std::cell::Cell<bool> = const { std::cell::Cell::new(false) };
}
impl Trace131 {
    fn begin() -> Self {
        TRACE131_ORIGIN.get_or_init(std::time::Instant::now);
        let previous = TRACE131_ACTIVE.with(|flag| flag.replace(true));
        Self { phase: "commit_with_recovery", start: std::time::Instant::now(), restore: Some(previous) }
    }
    fn open(phase: &'static str) -> Option<Self> {
        TRACE131_ACTIVE.with(|flag| flag.get())
            .then(|| Self { phase, start: std::time::Instant::now(), restore: None })
    }
}
impl Drop for Trace131 {
    fn drop(&mut self) {
        use std::io::Write;
        let end = std::time::Instant::now();
        if let Some(previous) = self.restore {
            TRACE131_ACTIVE.with(|flag| flag.set(previous));
        }
        if let Some(origin) = TRACE131_ORIGIN.get() {
            let _ = writeln!(
                std::io::stderr().lock(),
                "trace131 {} {} {}", self.phase, (self.start - *origin).as_nanos(),
                (end - *origin).as_nanos()
            );
        }
    }
}
'''

def instrumentation(relative, body):
    assert relative.startswith(STORE)
    name=relative.removeprefix(STORE)
    if name not in HUNK and name!='lib.rs':
        return body
    s=body.decode()
    if name=='lib.rs':
        return (s+'\n'+TRACE).encode()
    for marker, phase, *scope in HUNK[name]:
        start=s.index(scope[0]) if scope else 0
        target=s.index(marker,start)
        if not scope:
            assert s.count(marker)==1,(name,marker)
        begin=s.rfind('\n',0,target)+1
        end=s.index('\n',target)
        if phase is None:
            span='        let _span = crate::Trace131::open(if filename.starts_with("operation-") { "support_publish" } else { "event_publish" });\n'
            s=s[:begin]+span+s[begin:]
        elif phase in REVERSED:
            span=f'        let _span = crate::Trace131::open("{phase}");\n'
            s=s[:begin]+span+s[begin:]
        else:
            assert s[begin:end].endswith('{'),(name,marker)
            call='begin()' if phase=='commit_with_recovery' else f'open("{phase}")'
            span=f'\n        let _span = crate::Trace131::{call};'
            s=s[:end]+span+s[end:]
    for old,new in REPLACE.get(name,[]):
        assert s.count(old)==1,(name,old)
        s=s.replace(old,new)
    return s.encode()
