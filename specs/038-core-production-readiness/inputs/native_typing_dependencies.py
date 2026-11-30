"""Freeze selected dependencies; no transitive-library or binary attestation claim."""
import hashlib,json,sys,urllib.request
from pathlib import Path
sys.dont_write_bytecode=True
R=Path(__file__).absolute().parents[3]
sys.path.insert(0,str(R/"experiments/kernel037"))
from runner import guarded,read
F=R/"specs/038-core-production-readiness";P=Path("/var/tmp/behavior-ir-core036-v2/w039")
PLAN="0e9e38a95dfdde8747a81c40d82115fe658053c02484c84b6089133b9130652e"
def sha(data):return hashlib.sha256(data).hexdigest()
def main():
 raw=read(guarded(F/"inputs/native-typing-dependency-plan001.json"))
 if sha(raw)!=PLAN:raise ValueError("NativeDependencyPlan")
 plan=json.loads(raw)
 if sha(read(guarded(P/"native-typing-library001/manifest.json")))!=plan["parent_manifest_sha256"]:raise ValueError("NativeDependencyParent")
 if sha(read(guarded(R/"crates/behavior-core/src/semantic/types.rs")))!=plan["actual_typing_owner_sha256"]:raise ValueError("NativeDependencyOwner")
 root=guarded(P/"native-typing-dependencies001");root.mkdir(mode=0o700,exist_ok=False)
 guarded(root/"controller.py").write_bytes(read(Path(__file__)));guarded(root/"plan.json").write_bytes(raw)
 total=0;rows=[]
 for path in plan["paths"]:
  url=plan["source_origin"]+path
  with urllib.request.urlopen(url,timeout=30) as response:
   if response.status!=200 or response.geturl()!=url:raise ValueError("NativeDependencyRedirect")
   data=response.read(plan["max_file_bytes"]+1)
  total+=len(data)
  if len(data)>plan["max_file_bytes"] or total>plan["max_total_bytes"]:raise ValueError("NativeDependencyBound")
  out=guarded(root/path);out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(data)
  rows.append({"path":path,"origin":url,"bytes":len(data),"sha256":sha(data)})
 result={"format":"core038.native-typing-dependencies.v1","files":rows,"plan_sha256":sha(raw),"controller_sha256":sha(read(Path(__file__))),"native_adequacy_proved":False,"compiler_build_attested":False,"transitive_closure_complete":False,"whole_product_complete":False}
 guarded(root/"result.json").write_text(json.dumps(result,indent=2)+"\n")
 print(json.dumps({"files":len(rows),"bytes":total,"native_adequacy_proved":False}))
if __name__=="__main__":main()
