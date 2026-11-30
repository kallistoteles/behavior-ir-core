"""Tighter bounded translation of an already completed, source-bound LLBC."""
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
sys.dont_write_bytecode=True
R=Path(__file__).absolute().parents[3]
sys.path.insert(0,str(R/"experiments/kernel037"))
from runner import read,guarded
F=R/"specs/038-core-production-readiness"
P=Path("/var/tmp/behavior-ir-core036-v2/w039")

def main():
    name=sys.argv[1]
    if not name.isalnum():raise ValueError("TypingTranslationName")
    plan = {"input_work":"typingcandidate001", "input_run":"typing-candidate-extract001",
        "options":["-backend","lean","-warnings-as-errors","-emit-json","-strict-joins"]}
    if len(sys.argv)>2:
        config_path=guarded(Path(sys.argv[2]));config_path.resolve().relative_to(F/"inputs")
        plan=json.loads(read(config_path))
        for key in ["input_work","input_run"]:
            if not plan[key].replace("-","").isalnum():raise ValueError("TypingTranslationInputName")
    original=guarded(P/"typing-extractions"/plan["input_work"])
    outer=json.loads(read(guarded(F/"evidence"/plan["input_run"]/"receipt.json")))
    if not outer["tree_empty"] or not outer["group_empty"]:raise ValueError("UnclosedTypingInput")
    subject=json.loads(read(original/"subject.json"))
    for item in subject["source_bindings"]:
        if hashlib.sha256(read(guarded(Path(subject["source_root"])/item["path"]))).hexdigest()!=item["sha256"]:
            raise ValueError("TypingTranslationSourceBinding")
    llbc=guarded(original/"behavior_core.llbc");data=read(llbc);parsed=json.loads(data)
    if parsed["has_errors"]:raise ValueError("TypingInputHasErrors")
    work=guarded(P/"typing-translations"/name);work.mkdir(parents=True,exist_ok=False)
    guarded(work/"controller.py").write_bytes(read(Path(__file__)))
    generated=guarded(work/"generated");generated.mkdir()
    tools=json.loads(read(F/"inputs/tools.json"));item=tools["analysis"]["aeneas"];binary=guarded(Path(item["path"]))
    if binary.stat().st_size>512*1024**2:raise ValueError("ToolBinaryLimit")
    digest=hashlib.sha256()
    with binary.open("rb") as handle:
        for block in iter(lambda:handle.read(65536),b""):digest.update(block)
    if digest.hexdigest()!=item["sha256"]:raise ValueError("TypingToolIdentity")
    argv=[str(binary),*plan["options"],"-dest",str(generated),str(llbc)]
    limit=4*1024**3
    def restrict():resource.setrlimit(resource.RLIMIT_AS,(limit,limit))
    env={**os.environ,**tools["analysis_environment"],"TMPDIR":str(P/"tmp"),"MALLOC_ARENA_MAX":"2"}
    config={"format":"core038.typing-translation-subject.v1","plan":plan,"input_sha256":hashlib.sha256(data).hexdigest(),"source_subject":subject,"argv":argv,"address_space_bytes":limit,"wall_seconds":300,"reason":"Same completed source-bound candidate extraction; no Rust/LLBC edits. Preserve strict joins, warnings-as-errors and local limits; split-files separates handwritten generic primitive templates from generated bodies."}
    guarded(work/"subject.json").write_text(json.dumps(config,sort_keys=True)+"\n")
    timeout=False
    with guarded(work/"aeneas.stdout.txt").open("wb") as out,guarded(work/"aeneas.stderr.txt").open("wb") as err:
        try:child=subprocess.run(argv,env=env,stdout=out,stderr=err,timeout=300,preexec_fn=restrict,check=False);code=child.returncode
        except subprocess.TimeoutExpired:timeout=True;code=None
    result={"format":"core038.typing-translation-result.v1","exit_code":code,"timeout":timeout,"input_sha256":config["input_sha256"],"source_mode":"isolated_candidate_not_production","native_correspondence":"unestablished","proof_status":"not_checked"}
    guarded(work/"result.json").write_text(json.dumps(result,sort_keys=True)+"\n");print(json.dumps(result,sort_keys=True))
    if timeout or code!=0:raise SystemExit(1)
if __name__=="__main__":main()
