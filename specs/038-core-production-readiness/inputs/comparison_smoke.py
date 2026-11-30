"""Elaboration-only comparison development against the closed source-bound typing context."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
R=Path(__file__).absolute().parents[3]
sys.path.insert(0,str(R/"experiments/kernel037"))
from runner import guarded,read
F=R/"specs/038-core-production-readiness";E=F/"evidence";P=Path("/var/tmp/behavior-ir-core036-v2/w039")
sys.path.insert(0,str(F/"inputs"))
from model_gate import tools
from nonpos_lean_probe_v2 import dependency_library_paths
def sha(data):return hashlib.sha256(data).hexdigest()
def main():
 name=sys.argv[1]
 if not name.isalnum():raise ValueError("ComparisonSmokeName")
 receipt=read(guarded(E/"typing-dispatch-proof001/receipt.json"));closed=json.loads(receipt);after=json.loads(read(guarded(E/"typing-dispatch-proof001-source-after.json")))
 if closed["exit_code"]!=0 or not closed["tree_empty"] or not closed["group_empty"] or not after["source_unchanged"]:raise ValueError("ComparisonSmokeParent")
 config=tools();sdk=guarded(Path(config["sdk"]));backend=guarded(Path(json.loads(read(F/"inputs/tools.json"))["backend"]))
 work=guarded(P/"comparison-smokes"/name);work.mkdir(parents=True,exist_ok=False);project=guarded(work/"project");compiled=guarded(work/"compiled");project.mkdir();compiled.mkdir()
 guarded(work/"controller.py").write_bytes(read(Path(__file__)))
 modules=[("Core038.ComparisonTyping",F/"model/Core038/ComparisonTyping.lean"),("Core038.TypingComparisons",F/"model/TypingPrimitives/Comparisons.lean")];refs=[]
 for module,source in modules:
  data=read(guarded(source));target=guarded(project/(module.replace(".","/")+".lean"));target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data);refs.append({"module":module,"sha256":sha(data)})
 parent=guarded(P/"typing-proofs/dispatch001")
 reused=[]
 for source in sorted(guarded(parent/"compiled/Core038").rglob("*")):
  source=guarded(source)
  if source.is_dir():continue
  if not source.is_file() or source.is_symlink():raise ValueError("ComparisonSmokeImportKind")
  data=read(source);relative=source.relative_to(parent/"compiled");target=guarded(compiled/relative)
  target.parent.mkdir(parents=True,exist_ok=True)
  if target.exists():raise ValueError("ComparisonSmokeImportCollision")
  os.link(source,target);reused.append({"path":str(relative),"bytes":len(data),"sha256":sha(data)})
 env={**os.environ,**config["environment"],"LEAN_NUM_THREADS":"1","LEAN_PATH":os.pathsep.join(map(str,[compiled,parent/"compiled",parent/"imports",*dependency_library_paths(backend)]))};env.pop("LD_PRELOAD",None)
 subject={"format":"core038.comparison-smoke.v1","sources":refs,"reused_owned_parent_modules":reused,"parent_receipt_sha256":sha(receipt),"parent_subject_sha256":sha(read(guarded(parent/"subject.json"))),"scope":"Elaboration only using the existing closed candidate model context; no new source closure, expected-type/axiom audit, fresh kernel replay or native proof acceptance.","whole_product_complete":False}
 guarded(work/"subject.json").write_text(json.dumps(subject,indent=2)+"\n")
 for module,_ in modules:
  output=guarded(compiled/(module.replace(".","/")+".olean"));output.parent.mkdir(parents=True,exist_ok=True)
  argv=[str(sdk/"bin/lean"),"-j1","-M3072","-s131072","-R",str(project),"-o",str(output),str(project/(module.replace(".","/")+".lean"))]
  try:child=subprocess.run(argv,env=env,capture_output=True,timeout=180)
  except subprocess.TimeoutExpired as error:
   guarded(work/(module+".timeout.stdout.txt")).write_bytes(error.stdout or b"")
   guarded(work/(module+".timeout.stderr.txt")).write_bytes(error.stderr or b"")
   guarded(work/(module+".command.json")).write_text(json.dumps({"argv":argv,"exit_code":None,"status":"timeout180_not_acceptance"})+"\n")
   raise
  guarded(work/(module+".stdout.txt")).write_bytes(child.stdout);guarded(work/(module+".stderr.txt")).write_bytes(child.stderr);guarded(work/(module+".command.json")).write_text(json.dumps({"argv":argv,"exit_code":child.returncode})+"\n")
  if child.returncode:print(child.stdout.decode(errors="replace"));raise ValueError("ComparisonSmokeElaboration:"+module)
 guarded(work/"result.json").write_text(json.dumps({"elaborated_only":True,"native_adequacy_proved":False,"whole_product_complete":False})+"\n")
 print(json.dumps({"elaborated_only":True,"whole_product_complete":False}))
if __name__=="__main__":main()
