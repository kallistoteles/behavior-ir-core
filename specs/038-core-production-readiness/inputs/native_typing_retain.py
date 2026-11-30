"""Lossless retention of native primitive evidence; oversized rejected MIR stays unadmitted."""
import hashlib,json,os,stat,sys,tarfile
from pathlib import Path
sys.dont_write_bytecode=True
R=Path(__file__).absolute().parents[3]
sys.path.insert(0,str(R/"experiments/kernel037"))
from runner import guarded,read
F=R/"specs/038-core-production-readiness";E=F/"evidence";P=Path("/var/tmp/behavior-ir-core036-v2/w039")
RUNS=["native-typing-library-collect001","native-typing-library-controls001","native-typing-primitive-probe001","native-typing-dependencies001","native-typing-ranges001","native-typing-mir001"]
ROOTS=["native-typing-library001","native-typing-probe001","native-typing-dependencies001","native-typing-ranges001","native-typing-mir001"]
def sha(data):return hashlib.sha256(data).hexdigest()
def digest(path):
 data=read(guarded(path));return len(data),sha(data)
def walk(path):
 path=guarded(path)
 if path.is_symlink():raise ValueError("NativeRetentionSymlink")
 if path.is_dir():
  for child in sorted(path.iterdir()):
   if child.name in ("parameters.bin","compression_prover_key.bin"):raise ValueError("NativeRetentionProtectedComponent")
   if child==P/"native-typing-mir001/core.mir":continue
   yield from walk(child)
 elif path.is_file():yield path
 else:raise ValueError("NativeRetentionSpecialFile")
def closed(name,expected=0):
 d=json.loads(read(guarded(E/name/"receipt.json")));a=json.loads(read(guarded(E/(name+"-source-after.json"))))
 if d["exit_code"]!=expected or not d["tree_empty"] or not d["group_empty"] or not a["source_unchanged"]:raise ValueError("NativeRetentionUnclosed")
def verify(root,manifest):
 if digest(root/"inputs.tar.xz")!=(manifest["archive_bytes"],manifest["archive_sha256"]):raise ValueError("NativeRetentionArchive")
 with tarfile.open(guarded(root/"inputs.tar.xz"),"r:xz") as archive:
  if archive.getnames()!=[r["name"] for r in manifest["members"]]:raise ValueError("NativeRetentionInventory")
  for row in manifest["members"]:
   with archive.extractfile(row["name"]) as source:data=source.read(32*1024**2+1)
   if (len(data),sha(data))!=(row["bytes"],row["sha256"]):raise ValueError("NativeRetentionRoundtrip")
 for row in manifest["entries"]:
  p=guarded(P/row["private_path"])
  if digest(p)!=(row["bytes"],row["sha256"]) or stat.S_IMODE(p.stat().st_mode)!=row["mode"]:raise ValueError("NativeRetentionPrivateChanged")
def main():
 mode=sys.argv[1];stage=guarded(P/"native-typing-retention001")
 if mode=="pack":
  for run in RUNS:closed(run,1 if run=="native-typing-mir001" else 0)
  if json.loads(read(guarded(P/"native-typing-mir001/compile.command.json")))["exit_code"]!=0 or "NativeMirBound" not in read(guarded(E/"native-typing-mir001/stderr.txt")).decode():raise ValueError("NativeRetentionMirStatus")
  stage.mkdir(mode=0o700,exist_ok=False);guarded(stage/"controller.py").write_bytes(read(Path(__file__)))
  rows=[];unique={}
  for name in ROOTS:
   for p in walk(P/name):
    size,dig=digest(p);row={"private_path":str(p.relative_to(P)),"bytes":size,"sha256":dig,"mode":stat.S_IMODE(p.stat().st_mode),"archive_member":dig+".payload"};rows.append(row);unique.setdefault(dig,row)
  members=[]
  with tarfile.open(guarded(stage/"inputs.tar.xz"),"w:xz",preset=6) as archive:
   for dig,row in sorted(unique.items(),key=lambda x:x[1]["private_path"]):
    p=guarded(P/row["private_path"])
    if digest(p)!=(row["bytes"],dig):raise ValueError("NativeRetentionInputChanged")
    info=tarfile.TarInfo(row["archive_member"]);info.size=row["bytes"];info.mode=0o600;info.mtime=0
    with p.open("rb") as source:archive.addfile(info,source)
    members.append({"name":info.name,"bytes":row["bytes"],"sha256":dig})
  size,dig=digest(stage/"inputs.tar.xz")
  manifest={"format":"core038.native-typing-retention.v1","entries":rows,"members":members,"archive_bytes":size,"archive_sha256":dig,"controller_sha256":sha(read(Path(__file__))),"native_adequacy_proved":False,"whole_product_complete":False,"omissions":[{"private_path":"native-typing-mir001/core.mir","status":"rejected_oversized_unadmitted_output","observed_bytes":50023034,"declared_max_bytes":33554432,"sha256":None,"retained_private":True,"reason":"The full native crate MIR exceeded the prospectively declared32MiB artifact bound. Compiler exit0 is retained, controller/run exit1 remains failure; no output bytes were admitted or inspected. The unique file is not deleted or claimed publicly retained."}],"scope":"Exact native/analysis source files, root MIT/Apache licenses, cfg/version/provenance, controls, actual native probe source/lock/build/binary/observations, selected ranges and the failed MIR diagnostic controller/config/complete logs. Ordinary compiler assumptions remain explicit; no full transitive library, native theorem or production acceptance."}
  guarded(stage/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
 elif mode=="publish":
  closed("native-typing-retain001");manifest=json.loads(read(guarded(stage/"manifest.json")))
  if manifest["controller_sha256"]!=sha(read(Path(__file__))):raise ValueError("NativeRetentionController")
 else:raise ValueError("NativeRetentionMode")
 verify(stage,manifest)
 if mode=="publish":
  seen=set();size=0
  for p in walk(F):
   st=p.stat();key=(st.st_dev,st.st_ino)
   if key not in seen:seen.add(key);size+=st.st_size
  needed=sum(guarded(stage/name).stat().st_size for name in ["inputs.tar.xz","manifest.json","controller.py"])
  if size+needed+256*1024>64*1024**2:raise ValueError("NativeRetentionEvidenceHeadroom")
  target=guarded(E/"native-typing-001");target.mkdir(exist_ok=False)
  for name in ["inputs.tar.xz","manifest.json","controller.py"]:
   data=read(guarded(stage/name));out=guarded(target/name);out.write_bytes(data)
   if read(out)!=data:raise ValueError("NativeRetentionPublication")
  verify(target,manifest)
 print(json.dumps({"mode":mode,"files":len(manifest["entries"]),"members":len(manifest["members"]),"archive_bytes":manifest["archive_bytes"],"native_adequacy_proved":False}))
if __name__=="__main__":main()
