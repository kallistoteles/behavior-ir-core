"""Check every input of the scoped recovery attempts against retained exact bytes."""
import gzip,hashlib,io,json,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
def sha(b):return hashlib.sha256(b).hexdigest()
def load(path):
 path=guarded(path);raw=read(path)
 if path.suffix=='.gz':
  with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:raw=stream.read(32*1024**2+1)
 if len(raw)>32*1024**2:raise ValueError('SourceVersionsDecodeBound')
 return raw,json.loads(raw)
known=set();archives=[]
for path in [E/'invocation-pilots-001/manifest.json',E/'recovery-pilots-001/manifest.json.gz']:
 raw,manifest=load(path)
 archives.append({'manifest_path':str(path.relative_to(F)),'decoded_manifest_sha256':sha(raw),
  'archive_bytes':manifest['archive_bytes'],'archive_sha256':manifest['archive_sha256']})
 known.update((row['bytes'],row['sha256']) for row in manifest['entries'])
raw=read(guarded(P/'recovery-profile032/native-baseline/crates/behavior-core/src/invocation/replay.rs'))
current=b'''    let reproduced = match retained {
        None => reproduce_record(module, &prepared.original_text)?,
        Some(retained) => {
            reproduce_record_with_retained(module, &prepared.original_text, Some(retained))?
        }
    };'''
assert raw.count(current)==1
old=raw.replace(current,b'    let reproduced = reproduce_record_with_retained(module, &prepared.original_text, retained)?;')
assert (len(old),sha(old))==(24306,'812a5a939de7b81a68d4ac1d0ad3131a9c2835b6ece61411bee329ecab5e7ee7')
known.add((len(old),sha(old)));runs=[]
for run in ['recovery-reuse-red001','recovery-reuse-green001','recovery-reuse-core001',
 'candidate-reuse-red001','candidate-reuse-green001','candidate-reuse-scoped001',
 'candidate-reuse-scoped002','candidate-reuse-scoped003','candidate-reuse-clippy001']:
 after_raw,after=load(E/(run+'-source-after.json'));p=guarded(E/after['manifest']['path'])
 if not p.is_file():p=guarded(Path(str(p)+'.gz'))
 manifest_raw,rows=load(p)
 assert sha(manifest_raw)==after['manifest']['sha256'] and after['source_unchanged']
 receipt_raw,receipt=load(E/run/'receipt.json')
 assert receipt['tree_empty'] and receipt['group_empty'] and not receipt['leftovers_killed']
 missing=[r for r in rows if (r['bytes'],r['sha256']) not in known]
 if missing:raise ValueError('UnretainedSourceVersions:'+str(missing))
 runs.append({'run':run,'inputs':len(rows),'all_input_bytes_retained':True,
  'source_manifest':after['manifest'],'source_after_sha256':sha(after_raw),
  'receipt_sha256':sha(receipt_raw),'exit_code':receipt['exit_code'],'stop_reason':receipt['stop_reason']})
out=guarded(E/'recovery-source-versions-001');out.mkdir(exist_ok=False)
guarded(out/'early-replay.rs').write_bytes(old)
result={'format':'core038.recovery-source-versions.v1','archives':archives,'runs':runs,
 'additional_exact_source':{'path':'early-replay.rs','bytes':len(old),'sha256':sha(old)},
 'controller_sha256':sha(read(guarded(Path(__file__)))),
 'reconstruction':'Early wrapper call restored from the independently retained032 source, accepted only at the independently recorded green001 input byte count/SHA256. Every full input list is checked by byte count/SHA256 against the retained standard archive manifests plus this exact source.',
 'scope':'Source retention only. Failed builds/tests remain failed; no native adequacy or production acceptance.'}
guarded(out/'index.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'runs':len(runs),'all_source_versions_retained':True,'additional_source_bytes':len(old)}))
