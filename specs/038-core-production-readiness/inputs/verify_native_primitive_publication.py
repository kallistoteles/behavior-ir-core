"""Read-only source, catalog and compiled-input fence for primitive publication."""
import gzip,hashlib,io,json,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from source_manifest import verify
from endpoint_baseline import executable_digest
from coverage_inventory import collect,compare,read_catalog
mode=sys.argv[1];assert mode in ['before','after']
check=subprocess.run([sys.executable,'-B',str(F/'inputs/native_primitive_quality.py'),'check'],cwd=R,capture_output=True,timeout=60);assert check.returncode==0,check.stderr
q=json.loads(read(E/'current-native-quality-016.json'));refs=verify(R,E,q['files_manifest'])
if mode=='before':assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip()=='12df6d8a8fca1400328574edc6a1d78fd95919c1'
original={}
base=E/'native-primitive-annotations-source-001'
for row in json.loads(read(base/'frame.json'))['files']:original[row['path']]=read(base/row['before_file'])
for row in refs:
 raw=original[row['path']]if mode=='before'and row['path']in original else read(guarded(R/row['path']))
 expected=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
 actual=subprocess.check_output(['git','rev-parse','HEAD:'+row['path']],cwd=R).decode().strip();assert expected==actual,(row['path'],mode)
catalog=read_catalog(F/'coverage.json.gz');compare(catalog,collect());count=0
def visit(value):
 global count
 if isinstance(value,dict):
  if {'path','bytes','sha256'}<=value.keys():
   path=Path(value['path']);assert not path.is_absolute()and '..'not in path.parts
   raw=read(guarded(R/path));assert (len(raw),hashlib.sha256(raw).hexdigest())==(value['bytes'],value['sha256']);count+=1
  for item in value.values():visit(item)
 elif isinstance(value,list):
  for item in value:visit(item)
visit(catalog)
for row in q['compiled_applications']:assert executable_digest(guarded(Path(row['path'])))==row['sha256']
for row in q['native_probe_libraries_rechecked']:
 raw=read(guarded(Path(row['path'])));assert (len(raw),hashlib.sha256(raw).hexdigest())==(row['bytes'],row['sha256'])
print(json.dumps({'mode':mode,'native_source_and_HEAD_blobs':len(refs),'catalog_references':count,'current_normal_applications_and_probe_libraries_match':True,'current_quality':'016','scope':'Native source/catalog/compiled identity fence only. Historical benchmark is not a new-source latency attestation; whole production acceptance remains open.'}))
