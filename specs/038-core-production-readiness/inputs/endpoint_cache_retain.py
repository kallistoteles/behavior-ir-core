"""Lossless standard archive of closed endpoint sources, builds and all cell artifacts."""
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
def main():
 mode=sys.argv[1];stage=guarded(P/"endpoint-cache-retention001")
 if mode=="pack":
  for case in CASES:
   closed("endpoint-cache-cell-"+case+"-001")
   closed("endpoint-cache-restart-"+case+"-001")
   closed("endpoint-cache-compare-"+case+"-001")
  closed("endpoint-cache-build001")
  stage.mkdir(mode=0o700,exist_ok=False);guarded(stage/"controller.py").write_bytes(read(Path(__file__)))
  rows=[];unique={}
  roots=[P/"endpoint-projects/endpoint003",P/"endpoint-comparisons",P/"history-reuse-attempts/head001"]+[P/"tmp"/("endpoint-endpoint003-"+case) for case in CASES]
  for root in roots:
   for path in walk(root):
    size,dig=digest(path);row={"private_path":str(path.relative_to(P)),"bytes":size,"sha256":dig,"mode":stat.S_IMODE(path.stat().st_mode),"archive_member":dig+".payload"}
    rows.append(row);unique.setdefault(dig,row)
  members=[];archive_path=guarded(stage/"inputs.tar.xz")
  with tarfile.open(archive_path,"w:xz",preset=6) as archive:
   for dig,row in sorted(unique.items(),key=lambda pair:pair[1]["private_path"]):
    path=guarded(P/row["private_path"])
    if digest(path)!=(row["bytes"],dig):raise ValueError("EndpointRetentionInputChanged")
    info=tarfile.TarInfo(row["archive_member"]);info.size=row["bytes"];info.mode=0o600;info.mtime=0
    with path.open("rb") as source:archive.addfile(info,source)
    members.append({"name":info.name,"bytes":row["bytes"],"sha256":dig})
  size,dig=digest(archive_path)
  manifest={"format":"core038.endpoint-cache-retention.v1","entries":rows,"members":members,"controller_sha256":sha(read(Path(__file__))),"archive_bytes":size,"archive_sha256":dig,"whole_product_complete":False,"candidate_status":"rejected","rejection":"canonical014: three actual-header/error-order regressions","scope":"Rejected whole-Head cache: exact native source/tests/old contract and endpoint003 source/build/executable, cross-binary comparisons and all four closed candidate cell journals/support/responses/results and restart artifacts. Standard tar/xz content-addressed duplicate members. No samples omitted or replaced. Build caches excluded."}
  guarded(stage/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
 elif mode=="publish":
  closed("endpoint-cache-retain001");manifest=json.loads(read(guarded(stage/"manifest.json")))
  if manifest["controller_sha256"]!=sha(read(Path(__file__))):raise ValueError("EndpointRetentionControllerChanged")
 else:raise ValueError("EndpointRetentionMode")
 verify(stage,manifest)
 if mode=="publish":
  seen=set();size=0
  for path in walk(F):
   st=path.stat();identity=(st.st_dev,st.st_ino)
   if identity not in seen:seen.add(identity);size+=st.st_size
  needed=sum(guarded(stage/name).stat().st_size for name in ["inputs.tar.xz","manifest.json","controller.py"])
  if size+needed+2*1024**2>64*1024**2:raise ValueError("EndpointRetentionEvidenceHeadroom")
  target=guarded(E/"endpoint-head-cache-rejected-001");target.mkdir(exist_ok=False)
  for name in ["inputs.tar.xz","manifest.json","controller.py"]:
   data=read(guarded(stage/name));out=guarded(target/name);out.write_bytes(data)
   if read(out)!=data:raise ValueError("EndpointRetentionPublication")
  verify(target,manifest)
 print(json.dumps({"mode":mode,"files":len(manifest["entries"]),"members":len(manifest["members"]),"archive_bytes":manifest["archive_bytes"],"whole_product_complete":False}))
if __name__=="__main__":main()
