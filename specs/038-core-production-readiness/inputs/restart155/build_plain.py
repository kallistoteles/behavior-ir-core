"""Build the plain two-file candidate with the same pinned restart harness."""
import json
from pathlib import Path
import shutil
import sys

from run import OWN as RUN, OLD, PROFILE, read, write, digest, guard

OWN=RUN/"plain"

sys.path.insert(0,str(OLD))
import build_pair as staged

UPSTREAM=OLD/"sources/journal"
SOURCE=OWN/"source"
HARNESS=OWN/"harness"
BUILD=OWN/"build"
def apply_candidate(source):
    for rel in ("store/session.rs","store/incremental/workload_tests.rs"):
        (source/rel).write_bytes(read(RUN/"candidate/crates/behavior-store/src"/rel))

def endpoint():
    saved=(OLD/"endpoint-input/main.rs").read_text()
    imports="""mod ld8;
use behavior_engine::store::{Backend, Store, journal::JournalBackend, session::{Establishment,Session}};
use behavior_engine::store::documents::HistoryRef;
use behavior_engine::semantic::Module;
use serde_json::{Value,json};
use sha2::{Digest,Sha256};
use std::{collections::BTreeMap,fs::{self,File,OpenOptions},io::{self,Write},os::unix::fs::OpenOptionsExt,path::Path,time::Instant};
"""
    common=saved[saved.index("type BenchResult<T>"):saved.index("fn write_gzip(")]
    common=common[:common.index("fn mkdir(")]+common[common.index("fn read("):]
    sink=saved[saved.index("struct Sink"):saved.index("fn request(")]
    establish=saved[saved.index("fn establish<"):saved.index("fn original<")]
    restart=saved[saved.index("fn restart("):saved.index("fn main()")]
    main="""fn main() {
    let args: Vec<_> = std::env::args().collect();
    assert!(args.len()==3 && args[1]=="restart");
    if let Err(e)=restart(Path::new(&args[2])) {
        eprintln!("ENDPOINT_FAILURE: {e}");
        std::process::exit(1);
    }
}
"""
    (HARNESS/"main.rs").write_text(imports+common+sink+establish+restart+main)
    (HARNESS/"ld8.rs").write_bytes(read(OLD/"endpoint-input/ld8.rs"))

def main():
    OWN.mkdir(mode=0o700)
    for path in (SOURCE,HARNESS,BUILD):
        path.mkdir(mode=0o700)
    original=json.loads(read(OLD/"paired-build.json"))["release_arms"]["journal"]
    expected=json.loads(read(OLD/"source-pair.json"))["source_arms"]["journal"]
    assert expected["commit"]==PROFILE["exact_source_commit"] and expected["tree"]==PROFILE["exact_source_tree"]
    copied={}
    for rel,ref in expected["files"].items():
        if rel.startswith(("crates/behavior-store/","crates/behavior-engine/","tests/fixtures/")):
            data=read(UPSTREAM/rel)
            assert digest(data)=={k:ref[k] for k in ("bytes","sha256")}
            path=SOURCE/rel
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(data)
            copied[rel]=digest(data)
    for name in ("behavior_core","behavior_verify"):
        source=Path(original["artifacts"][name]["path"])
        raw=read(source)
        assert digest(raw)=={k:original["artifacts"][name][k] for k in ("bytes","sha256")}
        (BUILD/source.name).write_bytes(raw)
    apply_candidate(SOURCE/"crates/behavior-store/src")
    endpoint()
    staged.HERE=OWN
    profile={**PROFILE,"process_address_space_bytes":PROFILE["address_space_bytes"],
             "compile_process_cpu_seconds":PROFILE["compile_cpu_seconds"],
             "compile_process_wall_seconds":PROFILE["compile_wall_seconds"]}
    commands={}
    artifacts={}
    for name in ("behavior_store","behavior_engine","candidate_endpoint079"):
        previous=original["commands"][name]
        args=previous["rustc_argv"][:]
        artifact=BUILD/("endpoint" if name=="candidate_endpoint079" else f"lib{name}.rlib")
        if name=="candidate_endpoint079":
            args=[v for i,v in enumerate(args) if not v.startswith("behavior_models=")
                  and not (v=="--extern" and args[i+1].startswith("behavior_models="))]
            manifest=HARNESS
            source=HARNESS/"main.rs"
        else:
            manifest=SOURCE/"crates"/name.replace("_","-")
            source=manifest/"src/lib.rs"
        args[next(i for i,v in enumerate(args) if v.endswith(".rs"))]=str(source)
        for i,v in enumerate(args):
            if "-Cmetadata=" in v:
                args[i]=f"-Cmetadata=restart155_plain_{name}"
            elif str(OLD/"build/journal") in v:
                args[i]=v.replace(str(OLD/"build/journal"),str(BUILD))
        args[args.index("-o")+1]=str(artifact)
        env={**previous["env"],"CARGO_MANIFEST_DIR":str(manifest)}
        commands[name]=staged.execute(BUILD,SOURCE,HARNESS,name,args,env,profile)
        artifacts[name]={"path":str(artifact),**digest(read(artifact))}
        print(name,commands[name]["elapsed_ns"],artifacts[name]["sha256"],flush=True)
    guard()
    changed={k:digest(read(SOURCE/k)) for k,v in copied.items() if digest(read(SOURCE/k))!=v}
    write(OWN/"build-result.json",{"commands":commands,"artifacts":artifacts,
                                   "exact_source_commit":expected["commit"],"exact_source_tree":expected["tree"],
                                   "original_inputs":copied,"candidate_files":changed,
                                   "narrow_harness":{name:digest(read(HARNESS/name)) for name in ("main.rs","ld8.rs")}})

if __name__=="__main__":
    main()
