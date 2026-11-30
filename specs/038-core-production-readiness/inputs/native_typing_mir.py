"""Actual native owner MIR diagnostic; generated MIR is not a checked theorem."""
import hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
R=Path(__file__).absolute().parents[3]
sys.path.insert(0,str(R/"experiments/kernel037"))
from runner import guarded,read
F=R/"specs/038-core-production-readiness";P=Path("/var/tmp/behavior-ir-core036-v2/w039")
sys.path.insert(0,str(F/"inputs"))
from endpoint_baseline import command,environment
PLAN="1a12036e35dc756f452222011d089d31e7bbbb347500eb81f9f6ffc1402ad436"
def sha(data):return hashlib.sha256(data).hexdigest()
def main():
 raw=read(guarded(F/"inputs/native-typing-mir-plan001.json"))
 if sha(raw)!=PLAN:raise ValueError("NativeMirPlan")
 plan=json.loads(raw)
 if sha(read(guarded(R/plan["owner"])))!=plan["owner_sha256"] or sha(read(guarded(Path(plan["manifest"]))))!=plan["manifest_sha256"]:raise ValueError("NativeMirSource")
 work=guarded(P/"native-typing-mir001");work.mkdir(mode=0o700,exist_ok=False)
 guarded(work/"controller.py").write_bytes(read(Path(__file__)));guarded(work/"plan.json").write_bytes(raw);guarded(work/"command-controller.py").write_bytes(read(F/"inputs/endpoint_baseline.py"))
 tool=json.loads(read(F/"inputs/tools.json"))["native"]["cargo"]["path"]
 output=guarded(work/"core.mir")
 command(work,"compile",[tool,"rustc","--manifest-path",plan["manifest"],"--package","behavior-core","--release","--offline","--locked","-vv","--","--emit=mir="+str(output)],900)
 if output.stat().st_size>plan["max_mir_bytes"]:raise ValueError("NativeMirBound")
 data=read(output)
 if sha(read(guarded(R/plan["owner"])))!=plan["owner_sha256"]:raise ValueError("NativeMirOwnerChanged")
 declarations=[line for line in data.decode().splitlines() if line.startswith("fn ") and ("semantic::types" in line or "semantic/types.rs" in line)]
 result={"format":"core038.native-typing-mir-result.v1","plan_sha256":sha(raw),"mir_sha256":sha(data),"mir_bytes":len(data),"typing_declarations":declarations,"explicit_release_environment":{k:v for k,v in environment().items() if k.startswith("CARGO_PROFILE_RELEASE") or k=="RUSTFLAGS"},"native_adequacy_proved":False,"whole_product_complete":False}
 guarded(work/"result.json").write_text(json.dumps(result,indent=2)+"\n")
 print(json.dumps({"mir_bytes":len(data),"typing_declarations":len(declarations),"native_adequacy_proved":False}))
if __name__=="__main__":main()
