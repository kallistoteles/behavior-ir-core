"""Compile actual original/candidate owners in one pinned public consumer."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tomllib
sys.dont_write_bytecode=True
R=Path(__file__).absolute().parents[3]
sys.path.insert(0,str(R/"experiments/kernel037"))
from runner import guarded,read
F=R/"specs/038-core-production-readiness"
P=Path("/var/tmp/behavior-ir-core036-v2/w039")

def main():
    name=sys.argv[1]
    if not name.isalnum():raise ValueError("TypingComparisonName")
    work=guarded(P/"typing-comparisons"/name);work.mkdir(parents=True,exist_ok=False)
    guarded(work/"controller.py").write_bytes(read(Path(__file__)))
    original=guarded(R/"crates/behavior-core/src/semantic/types.rs")
    candidate=guarded(Path(sys.argv[2])).resolve()
    candidate.relative_to(P)
    harness=guarded(Path(sys.argv[3])) if len(sys.argv)>3 else F/"inputs/typing_compare.rs"
    harness.resolve().relative_to(F/"inputs")
    source=read(harness).decode().replace("@ORIGINAL@",str(original)).replace("@CANDIDATE@",str(candidate))
    guarded(work/"src").mkdir();guarded(work/"src/main.rs").write_text(source)
    manifest='[package]\nname="core038-typing-compare"\nversion="0.0.0"\nedition="2024"\n[workspace]\nresolver="3"\n[dependencies]\nbehavior-core={path='+json.dumps(str(R/"crates/behavior-core"))+'}\nserde_json="1"\nserde={version="1",features=["derive"]}\nsha2="0.10"\n'
    manifest += '[lints.rust]\nunexpected_cfgs={level="warn",check-cfg=["cfg(core038_analysis)"]}\n'
    guarded(work/"Cargo.toml").write_text(manifest)
    seed=read(R/"Cargo.lock");guarded(work/"Cargo.lock").write_bytes(seed)
    tools=json.loads(read(F/"inputs/tools.json"));cargo=tools["native"]["cargo"]["path"]
    common=["--manifest-path",str(work/"Cargo.toml"),"--offline"]
    commands=[]
    for label,args,limit in [("metadata",["metadata",*common,"--format-version","1"],60),("compare",["run",*common,"--locked","--quiet"],900)]:
        child=subprocess.run([cargo,*args],cwd=work,capture_output=True,check=False,timeout=limit)
        guarded(work/(label+".stdout.txt")).write_bytes(child.stdout);guarded(work/(label+".stderr.txt")).write_bytes(child.stderr)
        commands.append({"label":label,"argv":[cargo,*args],"exit_code":child.returncode})
        if child.returncode:raise ValueError("TypingComparisonFailed:"+label)
        if label=="metadata":
            def identity(p):return tuple(p.get(k) for k in ["name","version","source","checksum"])
            expected={identity(p) for p in tomllib.loads(seed.decode())["package"]}
            actual={identity(p) for p in tomllib.loads(read(work/"Cargo.lock").decode())["package"] if p["name"]!="core038-typing-compare"}
            if not actual<=expected:raise ValueError("TypingComparisonDependencyIdentity")
    result=json.loads(read(work/"compare.stdout.txt"));result.update(commands=commands,
        original_sha256=hashlib.sha256(read(original)).hexdigest(),candidate_sha256=hashlib.sha256(read(candidate)).hexdigest(),
        harness_sha256=hashlib.sha256(source.encode()).hexdigest(),consumer_lock_sha256=hashlib.sha256(read(work/"Cargo.lock")).hexdigest())
    guarded(work/"result.json").write_text(json.dumps(result,sort_keys=True)+"\n");print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
