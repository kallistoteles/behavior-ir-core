"""Bounded selected native MIR; diagnostic source evidence, never a proof claim."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/"specs/038-core-production-readiness";P=Path("/var/tmp/behavior-ir-core036-v2/w039")
sys.path[:0]=[str(R/"experiments/kernel037"),str(F/"inputs")]
from runner import guarded,read
from endpoint_baseline import environment
PLAN="26e116a494ca09ad0a8a1867d6dcbbaebf799342802a6030d315f481db18e172"
def sha(data):return hashlib.sha256(data).hexdigest()
def main():
    raw=read(guarded(F/"inputs/native-typing-target-mir-plan003.json"))
    if sha(raw)!=PLAN:raise ValueError("TargetMirPlan")
    plan=json.loads(raw)
    if sha(read(guarded(R/plan["owner"])))!=plan["owner_sha256"] or sha(read(guarded(Path(plan["manifest"]))))!=plan["manifest_sha256"]:raise ValueError("TargetMirSource")
    work=guarded(P/"native-typing-target-mir003");work.mkdir(mode=0o700,exist_ok=False)
    out=guarded(work/"dump");out.mkdir();guarded(work/"controller.py").write_bytes(read(Path(__file__)));guarded(work/"plan.json").write_bytes(raw)
    tools=json.loads(read(guarded(F/"inputs/tools.json")))["native"]
    env={**environment(),"RUSTC_BOOTSTRAP":"1"}
    def run(label,argv,seconds):
        child=subprocess.run(argv,cwd=work,env=env,capture_output=True,timeout=seconds)
        if max(len(child.stdout),len(child.stderr))>4*1024**2:raise ValueError("TargetMirCommandLogBound")
        guarded(work/(label+".stdout.txt")).write_bytes(child.stdout);guarded(work/(label+".stderr.txt")).write_bytes(child.stderr)
        guarded(work/(label+".command.json")).write_text(json.dumps({"argv":argv,"exit_code":child.returncode,"declared_diagnostic_overrides":{"RUSTC_BOOTSTRAP":"1","release_profile":"profile-endpoint-release.json","emit":plan["rustc_emit"],"filter":plan["dump_filter"]}})+"\n")
        if child.returncode:raise ValueError("TargetMirCommand:"+label)
        return child.stdout
    run("version",[tools["rustc"]["path"],"-vV"],30)
    help=run("unstable-help",[tools["rustc"]["path"],"-Zhelp"],30)
    if b"dump-mir" not in help:raise ValueError("TargetMirUnsupportedCompiler")
    run("compile",[tools["cargo"]["path"],"rustc","--manifest-path",plan["manifest"],"--package","behavior-core","--lib","--release","--offline","--locked","--","-Zdump-mir="+plan["dump_filter"],"-Zdump-mir-dir="+str(out)],plan["compiler_seconds"])
    files=[];total=0
    for p in sorted(out.iterdir()):
        if p.name in ("parameters.bin","compression_prover_key.bin"):raise ValueError("TargetMirProtectedName")
        p=guarded(p)
        if not p.is_file() or p.suffix not in plan["allowed_suffixes"]:raise ValueError("TargetMirUnexpectedOutput")
        size=p.stat().st_size;total+=size
        if len(files)>=plan["max_files"] or size>plan["max_file_bytes"] or total>plan["max_total_bytes"]:raise ValueError("TargetMirOutputBound")
        data=read(p);lines=data.decode().splitlines();header=next((line for line in lines if line.startswith("fn ")),None)
        if p.suffix==".mir" and header is None:raise ValueError("TargetMirMissingFunction")
        files.append({"path":"dump/"+p.name,"bytes":len(data),"sha256":sha(data),"function_header":header})
    if not files or not any("nominal_pair" in r["path"] for r in files):raise ValueError("TargetMirMissingTarget")
    if sha(read(guarded(R/plan["owner"])))!=plan["owner_sha256"]:raise ValueError("TargetMirOwnerChanged")
    result={"format":"core038.native-typing-target-mir-result.v1","plan_sha256":PLAN,"files":files,"total_mir_bytes":total,"native_adequacy_proved":False,"whole_product_complete":False,"scope":plan["scope"]}
    guarded(work/"result.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({"selected_files":len(files),"mir_bytes":total,"native_adequacy_proved":False}))
if __name__=="__main__":main()
