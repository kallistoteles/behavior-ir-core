"""Development elaboration only; final acceptance requires the full proof engine."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3]
sys.path.insert(0,str(R/"experiments/kernel037"))
from runner import guarded,read
F=R/"specs/038-core-production-readiness";P=Path("/var/tmp/behavior-ir-core036-v2/w039")
sys.path.insert(0,str(F/"inputs"))
from model_gate import tools
from nonpos_lean_probe_v2 import dependency_library_paths

def sha(data):return hashlib.sha256(data).hexdigest()
def main():
 name=sys.argv[1]
 if not name.isalnum():raise ValueError("DispatchProbeName")
 prior=guarded(P/"typing-proofs/operandsbaseline005")
 receipt=json.loads(read(F/"evidence/typing-operands-baseline005/receipt.json"));after=json.loads(read(F/"evidence/typing-operands-baseline005-source-after.json"))
 if receipt["exit_code"]!=0 or not receipt["tree_empty"] or not receipt["group_empty"] or not after["source_unchanged"]:raise ValueError("DispatchProbeUnclosedBase")
 result=json.loads(read(prior/"check/result.json"));subject=json.loads(read(prior/"subject.json"))
 for module,digest in result["source_sha256"].items():
  if sha(read(prior/"project"/(module.replace(".","/")+".lean")))!=digest:raise ValueError("DispatchProbeBaseSource")
 bindings=[]
 for item in subject["application_imports"]["entries"]:
  data=read(guarded(prior/"imports"/item["path"]))
  if len(data)!=item["bytes"] or sha(data)!=item["sha256"]:raise ValueError("DispatchProbeBaseImport")
  bindings.append({"root":"imports",**item})
 for p in sorted(guarded(prior/"compiled").rglob("*")):
  p=guarded(p)
  if p.is_file() and any(s in p.name for s in [".olean",".ilean",".ir"]):
   data=read(p);bindings.append({"root":"compiled","path":str(p.relative_to(prior/"compiled")),"bytes":len(data),"sha256":sha(data)})
 config=tools();backend=Path(json.loads(read(F/"inputs/tools.json"))["backend"])
 work=guarded(P/"typing-dispatch-probes"/name);work.mkdir(parents=True,exist_ok=False)
 guarded(work/"controller.py").write_bytes(read(Path(__file__)))
 project=guarded(work/"project");compiled=guarded(work/"compiled");project.mkdir();compiled.mkdir()
 for entry in bindings:
  if entry["root"]=="compiled":
   target=guarded(compiled/entry["path"]);target.parent.mkdir(parents=True,exist_ok=True)
   target.write_bytes(read(guarded(prior/"compiled"/entry["path"])))
 modules=[("Core038.UnaryDispatch",F/"model/Core038/UnaryDispatch.lean"),("Core038.TypingDispatch",F/"model/TypingPrimitives/Dispatch.lean")]
 sources={}
 for module,source in modules:
  data=read(guarded(source));target=guarded(project/(module.replace(".","/")+".lean"));target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data);sources[module]=sha(data)
 guarded(work/"subject.json").write_text(json.dumps({"format":"core038.typing-dispatch-development.v1","base":str(prior),"base_result_sha256":sha(read(prior/"check/result.json")),"imports":bindings,"sources":sources,"proof_acceptance":False},sort_keys=True)+"\n")
 env={**os.environ,**config["environment"],"LEAN_NUM_THREADS":"1","LEAN_PATH":os.pathsep.join(map(str,[compiled,prior/"compiled",prior/"imports",*dependency_library_paths(backend)]))}
 for module,_ in modules:
  target=guarded(compiled/(module.replace(".","/")+".olean"));target.parent.mkdir(parents=True,exist_ok=True)
  command=[str(Path(config["sdk"])/"bin/lean"),"-j1","-s131072","-M4096","-R",str(project),"-o",str(target),str(project/(module.replace(".","/")+".lean"))]
  child=subprocess.run(command,capture_output=True,env=env,timeout=180)
  stem=module.replace(".","-");guarded(work/(stem+".stdout.txt")).write_bytes(child.stdout);guarded(work/(stem+".stderr.txt")).write_bytes(child.stderr)
  guarded(work/(stem+".result.json")).write_text(json.dumps({"argv":command,"exit_code":child.returncode})+"\n")
  if child.returncode:raise ValueError("DispatchDevelopmentElaboration:"+module)
 for entry in bindings:
  data=read(guarded(prior/entry["root"]/entry["path"]))
  if len(data)!=entry["bytes"] or sha(data)!=entry["sha256"]:raise ValueError("DispatchProbeBaseImportAfter")
 guarded(work/"result.json").write_text(json.dumps({"status":"elaborated_only","proof_acceptance":False,"whole_product_complete":False})+"\n")
 print("Development modules elaborated; no proof acceptance")
if __name__=="__main__":main()
