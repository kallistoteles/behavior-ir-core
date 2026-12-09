"""Build the proposed release using the same input bindings and stage probes."""
import json
from pathlib import Path
import sys
import urllib.request

from change import AFFECTED, CORE, once

ROOT=Path(__file__).absolute().parent
OLD=Path("/dev/shm/core038-endpoint154-inputs")
BASE=Path("/dev/shm/core038-resident156")
sys.path.insert(0,str(OLD))
import build_pair as staged

SOURCES=ROOT/"sources"
HARNESS=ROOT/"harness"
BUILD=ROOT/"build"
PROFILE=staged.json_at(ROOT/"profile.json")

def get(path):
    endpoint="https://api.github.com/repos/kallistoteles/behavior-ir-core/"+path
    req=urllib.request.Request(endpoint,headers={"User-Agent":"core-resident-qualification"})
    with urllib.request.urlopen(req,timeout=14) as r:
        raw=r.read(1024*1024+1)
    assert len(raw)<=1024*1024
    return json.loads(raw)

def upstream():
    code=get("git/commits/"+PROFILE["base_commit"])
    assert code["sha"]==PROFILE["base_commit"] and code["tree"]["sha"]==PROFILE["base_tree"]
    previous=PROFILE["control_runtime_commit"]
    diff=get("compare/"+previous+"..."+code["sha"]+"?per_page=1")
    assert diff["merge_base_commit"]["sha"]==previous and diff["total_commits"]==1
    assert {row["filename"] for row in diff["files"]}=={
        "crates/behavior-verify/tests/solver.rs","crates/behavior-verify/tests/support/solver_process.rs",
        "crates/behavior-verify/tests/trusted_verification.rs"}
    return code

def stage_source(control,reference):
    bindings={}
    for rel,identity in reference["files"].items():
        if rel in {"Cargo.lock", "Cargo.toml"} or rel.startswith(("crates/behavior-core/","crates/behavior-verify/")):
            baseline=OLD/"sources/journal"/rel
            assert staged.file_ref(baseline)=={k:identity[k] for k in ("bytes","sha256")}
            bindings[rel]=staged.file_ref(baseline)
            file=ROOT/"candidate"/rel if rel in AFFECTED else baseline
        else:
            baseline=BASE/"sources"/rel
            wanted=control["instrumented_files"].get(rel,control["original_inputs"].get(rel))
            assert staged.file_ref(baseline)==wanted
            bindings[rel]=wanted
            file=baseline
        dst=SOURCES/rel
        dst.parent.mkdir(parents=True,exist_ok=True)
        dst.write_bytes(file.read_bytes())
    # One private counter proves the separate release reached the equality arm.
    src=SOURCES/(CORE+"invocation.rs")
    src.write_text(once(src.read_text(),
        "    Some(InvocationRecord {\n        json: std::mem::take(frame),",
        "    RESIDENT157_REUSED.fetch_add(1, std::sync::atomic::Ordering::Relaxed);\n"
        "    Some(InvocationRecord {\n        json: std::mem::take(frame),")
        +"\nstatic RESIDENT157_REUSED: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);\n"
        +"#[doc(hidden)] pub fn resident157_reused() -> u64 { RESIDENT157_REUSED.load(std::sync::atomic::Ordering::Relaxed) }\n")
    return bindings

def harness(control):
    for name in ("main.rs","capture.rs","ld8.rs","observation.rs"):
        file=BASE/"harness"/name
        assert staged.file_ref(file)==control["harness"][name]
        (HARNESS/name).write_bytes(file.read_bytes())
    main=HARNESS/"main.rs"
    main.write_text(once(main.read_text(),'    println!("forwarded_transition_count={}",forwarded.get());',
        '    println!("forwarded_transition_count={}",forwarded.get());\n'
        '    println!("resident157_reused={}",behavior_core::invocation::resident157_reused());'))

def main():
    code=upstream()
    control=staged.json_at(BASE/"build.json")
    assert control["exact_source_commit"]==PROFILE["control_runtime_commit"]
    reference=staged.json_at(OLD/"source-pair.json")["source_arms"]["journal"]
    receipt=staged.json_at(OLD/"paired-build.json")["release_arms"]["journal"]
    for folder in (SOURCES,HARNESS,BUILD):
        folder.mkdir(mode=0o700,exist_ok=True)
    acquired=stage_source(control,reference)
    harness(control)

    staged.HERE=ROOT
    commands={}
    artifacts={}
    for name in ("behavior_core","behavior_verify","behavior_store","behavior_engine","behavior_models","candidate_endpoint079"):
        previous=receipt["commands"][name]
        args=previous["rustc_argv"][:]
        artifact=BUILD/("endpoint" if name=="candidate_endpoint079" else f"lib{name}.rlib")
        if name=="candidate_endpoint079":
            manifest=HARNESS
            source=HARNESS/"main.rs"
        elif name=="behavior_models":
            manifest=Path(previous["env"]["CARGO_MANIFEST_DIR"])
            source=manifest/"src/lib.rs"
        else:
            manifest=SOURCES/"crates"/name.replace("_","-")
            source=manifest/"src/lib.rs"
        args[next(i for i,v in enumerate(args) if v.endswith(".rs"))]=str(source)
        for i,v in enumerate(args):
            if "-Cmetadata=" in v:
                args[i]=f"-Cmetadata=resident157_{name}"
            elif str(OLD/"build/journal") in v:
                args[i]=v.replace(str(OLD/"build/journal"),str(BUILD))
        if name=="candidate_endpoint079":
            args.extend(["--extern",f"behavior_core={BUILD}/libbehavior_core.rlib"])
        args[args.index("-o")+1]=str(artifact)
        env={**previous["env"],"CARGO_MANIFEST_DIR":str(manifest)}
        commands[name]=staged.execute(BUILD,SOURCES,HARNESS,name,args,env,PROFILE)
        artifacts[name]={"path":str(artifact),**staged.file_ref(artifact)}
        print(name,commands[name]["elapsed_ns"],artifacts[name]["sha256"],flush=True)
    staged.guard(PROFILE)
    staged.write(ROOT/"build.json",{"commands":commands,"artifacts":artifacts,
                                   "base_commit":code["sha"],"base_tree":code["tree"]["sha"],
                                   "original_inputs":acquired,"changes":{rel:staged.file_ref(ROOT/"candidate"/rel) for rel in sorted(AFFECTED)},
                                   "diagnostic_invocation_source":staged.file_ref(SOURCES/(CORE+"invocation.rs")),
                                   "harness":{name:staged.file_ref(HARNESS/name) for name in ("main.rs","capture.rs","observation.rs","ld8.rs")}})

if __name__=="__main__":
    main()
