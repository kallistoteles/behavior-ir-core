"""Lossless retention of both invocation pilots, including the no-gain result.
Publication uses the prospectively declared gates40 96MiB evidence cap.
No historical retention controller or profile is changed.
"""
import hashlib,json,os,stat,sys,tarfile
from pathlib import Path
sys.dont_write_bytecode=True
R=Path(__file__).absolute().parents[3]
sys.path.insert(0,str(R/"experiments/kernel037"))
from runner import guarded,read
F=R/"specs/038-core-production-readiness";E=F/"evidence";P=Path("/var/tmp/behavior-ir-core036-v2/w039")
CASES=["n2-h8","n256-h8","n2-h128","n256-h128"]
def sha(data):return hashlib.sha256(data).hexdigest()
def digest(path):
 path=guarded(path);limit=512*1024**2 if path.name=="endpoint.exe" else 32*1024**2
 size=path.stat().st_size
 if size>limit:raise ValueError("EndpointRetentionFileBound")
 h=hashlib.sha256()
 with path.open("rb") as stream:
  for block in iter(lambda:stream.read(65536),b""):h.update(block)
 return size,h.hexdigest()
def walk(path):
 path=guarded(path)
 if path.is_symlink():raise ValueError("EndpointRetentionSymlink")
 if path.is_dir():
  for child in sorted(path.iterdir()):yield from walk(guarded(child))
 elif path.is_file():yield path
 else:raise ValueError("EndpointRetentionSpecialFile")
def closed(run):
 value=json.loads(read(guarded(E/run/"receipt.json")));after=json.loads(read(guarded(E/(run+"-source-after.json"))))
 if value["exit_code"]!=0 or not value["tree_empty"] or not value["group_empty"] or not after["source_unchanged"]:raise ValueError("EndpointRetentionUnclosed")
def verify(stage,manifest):
 archive_path=guarded(stage/"inputs.tar.xz")
 if digest(archive_path)!=(manifest["archive_bytes"],manifest["archive_sha256"]):raise ValueError("EndpointRetentionArchiveHash")
 with tarfile.open(archive_path,"r:xz") as archive:
  if archive.getnames()!=[row["name"] for row in manifest["members"]]:raise ValueError("EndpointRetentionInventory")
  for row in manifest["members"]:
   h=hashlib.sha256();size=0
   with archive.extractfile(row["name"]) as source:
    for block in iter(lambda:source.read(65536),b""):h.update(block);size+=len(block)
   if size!=row["bytes"] or h.hexdigest()!=row["sha256"]:raise ValueError("EndpointRetentionRoundtrip")
 for row in manifest["entries"]:
  path=guarded(P/row["private_path"])
  if digest(path)!=(row["bytes"],row["sha256"]) or stat.S_IMODE(path.stat().st_mode)!=row["mode"]:raise ValueError("EndpointRetentionPrivateChanged")

from invocation_hash_endpoint_compare import strict_closed
closed=strict_closed
RUNS=["invocation-endpoint"+project+suffix for project in ["030","031"] for suffix in ["-build001","-cell-n256-h8","-restart-n256-h8","-compare001"]]
def capture_sources(stage,project):
 run="invocation-endpoint"+project+"-build001"
 after_data=read(E/(run+"-source-after.json"));after=json.loads(after_data)
 manifest_data=read(E/after["manifest"]["path"])
 if sha(manifest_data)!=after["manifest"]["sha256"]:raise ValueError("InvocationSourceManifestHash")
 root=guarded(stage/("native-source"+project));root.mkdir(mode=0o700)
 guarded(root/"source-after.json").write_bytes(after_data)
 guarded(root/"source-inputs.json").write_bytes(manifest_data)
 for row in json.loads(manifest_data):
  relative=Path(row["path"])
  if relative.is_absolute() or ".." in relative.parts:raise ValueError("InvocationSourceEscape")
  data=read(R/relative)
  # Restore earlier bytes only when their independently recorded build hash agrees.
  if project=="030" and row["path"]=="crates/behavior-store/src/store.rs":
   data=data.replace(b"            // The complete record was freshly read and its position/state were\n            // checked above. Reuse only an equal complete record's successful\n            // pure hash; required reads and their error order remain unchanged.\n            self.retained_record_hash(record)?",b"            record.hash()?")
  if project=="030" and row["path"]=="crates/behavior-store/src/store/incremental/workload_tests.rs":
   data=data.split(b'#[path = "../../../tests/support/ld8_fixture.rs"]')[0].rstrip()+b"\n"
  if len(data)!=row["bytes"] or sha(data)!=row["sha256"]:raise ValueError("InvocationSourceReconstructionMismatch:"+row["path"])
  target=guarded(root/"files"/relative);target.parent.mkdir(mode=0o700,parents=True,exist_ok=True);target.write_bytes(data);target.chmod(0o600)
 return root

def main():
 mode=sys.argv[1];stage=guarded(P/"invocation-pilots-retention001")
 if mode=="pack":
  for run in RUNS:closed(run)
  stage.mkdir(mode=0o700,exist_ok=False);guarded(stage/"controller.py").write_bytes(read(Path(__file__)))
  roots=[]
  for project in ["030","031"]:
   roots.extend([P/("endpoint-projects/endpoint"+project),P/("tmp/endpoint-endpoint"+project+"-n256-h8"),P/("invocation-endpoint"+project+"-comparison"),capture_sources(stage,project)])
  context=guarded(stage/"pilot-inputs");context.mkdir(mode=0o700)
  for rel in ["inputs/performance-invocation-pilot-001.json","inputs/performance-invocation-pilot-002.json","inputs/invocation_endpoint_compare.py","inputs/invocation_hash_endpoint_compare.py","inputs/endpoint_baseline.py","inputs/endpoint_hash_compare.py","inputs/endpoint_retain.py","inputs/performance-baseline-001.json","contracts/invocation-reuse.md"]:
   target=guarded(context/rel);target.parent.mkdir(mode=0o700,parents=True,exist_ok=True);target.write_bytes(read(F/rel));target.chmod(0o600)
  roots.append(context);rows=[];unique={}
  for root in roots:
   for path in walk(root):
    size,dig=digest(path);row={"private_path":str(path.relative_to(P)),"bytes":size,"sha256":dig,"mode":stat.S_IMODE(path.stat().st_mode),"archive_member":dig+".payload"};rows.append(row);unique.setdefault(dig,row)
  members=[];archive_path=guarded(stage/"inputs.tar.xz")
  with tarfile.open(archive_path,"w:xz",preset=6) as archive:
   for dig,row in sorted(unique.items(),key=lambda pair:pair[1]["private_path"]):
    path=guarded(P/row["private_path"])
    if digest(path)!=(row["bytes"],dig):raise ValueError("InvocationRetentionInputChanged")
    info=tarfile.TarInfo(row["archive_member"]);info.size=row["bytes"];info.mode=0o600;info.mtime=0
    with path.open("rb") as source:archive.addfile(info,source)
    members.append({"name":info.name,"bytes":row["bytes"],"sha256":dig})
  size,dig=digest(archive_path)
  manifest={"format":"core038.invocation-pilots-retention.v1","entries":rows,"members":members,"controller_sha256":sha(read(Path(__file__))),"archive_bytes":size,"archive_sha256":dig,"whole_product_complete":False,"scope":"Both unchanged one-cell endpoint pilots, including initial no-gain timing: all128 samples, warmup artifacts, complete journals/support/responses/restarts/comparisons, actual distinct executables/builds/frozen workers and every source input from each closed build manifest. Earlier source bytes reconstructed only when they match every independently recorded original build hash. Standard tar/xz with content-addressed duplicate members; compiled dependency caches excluded; historical baseline004 retained separately."}
  guarded(stage/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
 elif mode=="publish":
  closed("invocation-pilots-retain001");manifest=json.loads(read(stage/"manifest.json"))
  if manifest["controller_sha256"]!=sha(read(Path(__file__))):raise ValueError("InvocationRetentionControllerChanged")
 else:raise ValueError("InvocationRetentionMode")
 verify(stage,manifest)
 if mode=="publish":
  seen=set();size=0
  for path in walk(F):
   st=path.stat();identity=(st.st_dev,st.st_ino)
   if identity not in seen:seen.add(identity);size+=st.st_size
  needed=sum(guarded(stage/name).stat().st_size for name in ["inputs.tar.xz","manifest.json","controller.py"])
  if size+needed+2*1024**2>96*1024**2:raise ValueError("InvocationRetentionEvidenceHeadroom")
  target=guarded(E/"invocation-pilots-001");target.mkdir(exist_ok=False)
  for name in ["inputs.tar.xz","manifest.json","controller.py"]:
   data=read(stage/name);out=guarded(target/name);out.write_bytes(data)
   if read(out)!=data:raise ValueError("InvocationRetentionPublication")
  verify(target,manifest)
 print(json.dumps({"mode":mode,"files":len(manifest["entries"]),"members":len(manifest["members"]),"archive_bytes":manifest["archive_bytes"],"whole_product_complete":False}))
if __name__=="__main__":main()
