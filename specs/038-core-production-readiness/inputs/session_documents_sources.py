"""Retain exact new source bytes and check every full document-attempt input list.
Unchanged bytes are in the earlier verified standard tar/xz archives.
This establishes source retention, not native adequacy or semantic acceptance.
"""
import gzip,hashlib,io,json,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):
 p=guarded(p);raw=read(p)
 if p.suffix=='.gz':
  with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:raw=stream.read(32*1024**2+1)
 if len(raw)>32*1024**2:raise ValueError('DocumentSourceDecodeBound')
 return raw,json.loads(raw)
known=set();archives=[]
for name in ['invocation-pilots-001','recovery-pilots-001']:
 p=guarded(E/name/'manifest.json.gz');raw,manifest=load(p)
 known.update((r['bytes'],r['sha256']) for r in manifest['entries'])
 archives.append({'manifest':str(p.relative_to(F)),'decoded_manifest_sha256':sha(raw),
  'archive_bytes':manifest['archive_bytes'],'archive_sha256':manifest['archive_sha256']})
out=guarded(E/'session-documents-sources-001');out.mkdir(exist_ok=False)
sources=[]
paths=[R/p for p in ['crates/behavior-core/src/invocation.rs','crates/behavior-store/src/store.rs',
 'crates/behavior-store/src/store/session.rs','crates/behavior-store/tests/session_documents.rs','consumer/tests/session.rs']]
paths += [P/p for p in ['session-documents-red001/session_documents.rs','session-documents-green001/session_documents.rs',
 'session-documents-scoped001/session_documents.rs','session-documents-scoped002/session_documents.rs','session-documents-consumer001/session.rs']]
for p in paths:
 raw=read(guarded(p));dig=sha(raw);key=(len(raw),dig)
 if key in known:continue
 target=guarded(out/(dig+'.rs'));target.write_bytes(raw);assert read(target)==raw
 sources.append({'retained_path':target.name,'original_path':str(p),'bytes':len(raw),'sha256':dig})
 known.add(key)
runs=[]
for run in ['session-documents-red001','session-documents-green001','session-documents-scoped001',
 'session-documents-scoped002','session-documents-scoped003','session-documents-clippy001',
 'session-documents-clippy002','documents-consumer-prepare001','session-documents-consumer001',
 'session-documents-consumer002','session-documents-consumer003']:
 after_raw,after=load(E/(run+'-source-after.json'));manifest_raw,refs=load(E/after['manifest']['path'])
 receipt_raw,receipt=load(E/run/'receipt.json')
 assert sha(manifest_raw)==after['manifest']['sha256'] and after['source_unchanged']
 assert receipt['tree_empty'] and receipt['group_empty'] and not receipt['leftovers_killed']
 missing=[r for r in refs if (r['bytes'],r['sha256']) not in known]
 if missing:raise ValueError('UnretainedDocumentSource:'+str(missing))
 runs.append({'run':run,'inputs':len(refs),'all_source_bytes_retained':True,'source_manifest':after['manifest'],
  'receipt_sha256':sha(receipt_raw),'source_after_sha256':sha(after_raw),
  'exit_code':receipt['exit_code'],'stop_reason':receipt['stop_reason']})
result={'format':'core038.session-document-source-retention.v1','archives':archives,'new_sources':sources,'runs':runs,
 'controller_sha256':sha(read(guarded(Path(__file__)))),
 'scope':'Each complete native input list is matched by exact byte count/SHA256 to existing verified standard archive entries or plain complete source files retained here. Failed API/fixture/build attempts retain their failures. Consumer002 repeats the unchanged bad fixture after an edit command failed before writing. Current public fixture is the existing complete invocation corpus. No native adequacy or whole-product completion follows.',
 'whole_product_complete':False}
guarded(out/'index.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'runs':len(runs),'additional_exact_source_files':len(sources),'all_source_bytes_retained':True}))
