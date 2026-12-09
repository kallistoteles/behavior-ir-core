"""Build two pinned, independent Core release cohorts for one diagnostic."""
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import subprocess
from time import monotonic_ns,sleep

HERE=Path(__file__).absolute().parent
OLD=Path("/dev/shm/core038-endpoint145-build")
CORE=Path("/dev/shm/core038-replay144-retry")
DEPS=Path("/var/tmp/behavior-ir-core036-v2/w039/target/release/deps")
MIB=1024**2
BWRAP="/nix/store/dk88liwfgr1c3zgv1ic54kd01x58if5q-bubblewrap-0.13.1/bin/bwrap"
FORBIDDEN={"parameters.bin","compression_prover_key.bin","core.mir","feature-before038.json"}
INTERNAL=("behavior_core","behavior_verify","behavior_store","behavior_engine","behavior_models")
ENDPOINT="candidate_endpoint079"

def json_at(path):
    assert not FORBIDDEN.intersection(path.parts)
    return json.loads(path.read_bytes())

def file_ref(path):
    assert not FORBIDDEN.intersection(path.parts)
    assert path.is_file() and not path.is_symlink(),path
    digest=sha256()
    count=0
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(MIB),b""):
            count+=len(chunk)
            assert count<=64*MIB
            digest.update(chunk)
    return {"bytes":count,"sha256":digest.hexdigest()}

def registry():
    result={}
    with os.scandir(DEPS) as items:
        for item in items:
            if item.name in FORBIDDEN:
                continue
            if item.name.startswith("lib") and item.name.endswith((".rlib",".rmeta",".so")):
                assert item.is_file(follow_symlinks=False),item.name
                result[item.name]=file_ref(DEPS/item.name)
    return dict(sorted(result.items()))

def write(path,content):
    path.write_text(json.dumps(content,indent=2)+"\n")

def owned_bytes(path):
    bytes_used=0
    for folder,dirs,files in os.walk(path,followlinks=False):
        assert not FORBIDDEN.intersection(Path(folder).parts)
        dirs[:]=[d for d in dirs if d not in FORBIDDEN]
        for name in files:
            if name in FORBIDDEN:
                continue
            bytes_used += (Path(folder)/name).lstat().st_blocks*512
    return bytes_used

def guard(profile):
    assert owned_bytes(HERE)<=profile["maximum_owned_tmpfs_bytes"]
    assert os.path.ismount("/dev/shm")

def limits(profile):
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    for key,n in [(resource.RLIMIT_AS,profile["process_address_space_bytes"]),
                  (resource.RLIMIT_CPU,profile["compile_process_cpu_seconds"]),
                  (resource.RLIMIT_FSIZE,profile["individual_file_bytes"]),
                  (resource.RLIMIT_CORE,0)]:
        resource.setrlimit(key,(n,n))

def execute(work,source,endpoint,name,args,env_var,profile):
    prefix=[BWRAP,"--unshare-all","--die-with-parent","--new-session","--clearenv",
            "--dev","/dev","--proc","/proc","--ro-bind","/nix/store","/nix/store"]
    for folder in (DEPS,source,endpoint,OLD/"model-source"):
        prefix+=["--ro-bind",str(folder),str(folder)]
    prefix+=["--bind",str(work),str(work),"--chdir",str(work),
             "--setenv","TMPDIR",str(work),"--setenv","TZ","UTC"]
    for k,v in env_var.items():
        prefix+=["--setenv",k,str(v)]
    started=monotonic_ns()
    wall=profile["compile_process_wall_seconds"]*10**9
    with (work/(name+".stdout")).open("wb") as out,(work/(name+".stderr")).open("wb") as errors:
        proc=subprocess.Popen(prefix+["--"]+args,stdout=out,stderr=errors,
                              preexec_fn=lambda:limits(profile))
        try:
            while proc.poll() is None:
                guard(profile)
                if monotonic_ns()-started>wall:
                    raise RuntimeError(f"{name} exceeded its wall limit")
                sleep(0.7)
            assert proc.returncode==0,(work/(name+".stderr")).read_text()[-4500:]
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=10)
    return {"elapsed_ns":monotonic_ns()-started,"exit_code":proc.returncode,"rustc_argv":args,"env":env_var}

def selected_env(command,manifest):
    saved=dict((command[i+1],command[i+2]) for i in range(len(command)-2) if command[i]=="--setenv")
    env={k:v for k,v in saved.items() if k not in {"TMPDIR","TZ"}}
    assert set(env)<={
        "CARGO_PKG_VERSION","CARGO_MANIFEST_DIR","BEHAVIOR_CORE_RELEASE_COMMIT",
        "BEHAVIOR_CORE_RELEASE_VERSION",
    }
    env["CARGO_MANIFEST_DIR"]=str(manifest)
    return env

def compile_arm(arm,commands,profile,refs,registry_files,endpoint):
    source=HERE/"sources"/arm
    work=HERE/"build"/arm
    work.mkdir(parents=True,exist_ok=True)
    prior_path=work/"receipt.json"
    previous=json_at(prior_path) if prior_path.exists() else {}
    records={}
    published={}
    for name in (*INTERNAL,ENDPOINT):
        full=commands[name]
        phase=full[full.index("--")+1:]
        actual=phase[:]
        original_source=next(x for x in actual if x.endswith(".rs"))
        if name in INTERNAL[:4]:
            current=source/"crates"/name.replace("_","-")
            manifest=current
            entry=current/"src/lib.rs"
        elif name=="behavior_models":
            manifest=OLD/"model-source/crates/behavior-models"
            entry=manifest/"src/lib.rs"
        else:
            manifest=endpoint
            entry=endpoint/"main.rs"
        actual[actual.index(original_source)]=str(entry)
        artifact=work/(("lib"+name+".rlib") if name in INTERNAL else "endpoint")
        actual[actual.index("-o")+1]=str(artifact)
        for i,v in enumerate(actual):
            if v.startswith("-Cmetadata="):
                actual[i]=f"-Cmetadata=paired154_{arm}_{name}"
            elif v.startswith("-Ldependency=/dev/shm/"):
                actual[i]="-Ldependency="+str(work)
            elif v.startswith("dependency=/dev/shm/"):
                actual[i]="dependency="+str(work)
            elif i and actual[i-1]=="--extern":
                key,saved=v.split("=",1)
                if key in INTERNAL:
                    actual[i]=f"{key}={work}/lib{key}.rlib"
                    assert key in published
                else:
                    path=Path(saved)
                    assert path.parent==DEPS and path.name in registry_files
                    assert refs[saved]==registry_files[path.name]
        assert not any(v.startswith("dependency=/dev/shm/") and v!="dependency="+str(work) for v in actual)
        env=selected_env(full,manifest)
        prior=previous.get("commands",{}).get(name)
        if prior is not None:
            assert prior["exit_code"]==0 and prior["rustc_argv"]==actual and prior["env"]==env
            assert previous["artifacts"][name]=={"path":str(artifact),**file_ref(artifact)}
            records[name]=prior
            action="resumed"
        else:
            records[name]=execute(work,source,endpoint,name,actual,env,profile)
            action="built"
        published[name]={"path":str(artifact),**file_ref(artifact)}
        write(work/"receipt.json",{"commands":records,"artifacts":published})
        print(f"{arm} {name} {action} in {records[name]['elapsed_ns']/1e9:.2f} s",flush=True)
    return {"commands":records,"artifacts":published}

def main():
    profile=json_at(HERE/"paired-profile.json")
    pins=json_at(HERE/"source-pair.json")
    assert set(pins["source_arms"])==set(profile["source_arms"])
    for arm,row in pins["source_arms"].items():
        assert all(row[k]==v for k,v in profile["source_arms"][arm].items())
        for rel,want in row["files"].items():
            assert file_ref(HERE/"sources"/arm/rel)=={k:want[k] for k in ("bytes","sha256")}
    initial=os.statvfs(HERE)
    assert initial.f_bavail*initial.f_frsize>=profile["minimum_initial_tmpfs_bytes"]
    guard(profile)
    a=json_at(CORE/"result.json")
    b=json_at(OLD/"result.json")
    core_compile=a["commands"]["compile-core"]
    assert core_compile["exit_code"]==0 and core_compile["group_empty"] and core_compile["stop_reason"] is None
    assert b["status"]=="passed"
    endpoint=HERE/"endpoint-input"
    endpoint.mkdir(exist_ok=True)
    for name in ("main.rs","capture.rs","ld8.rs","observation.rs"):
        src=OLD/"src"/name
        ref=next(v for k,v in b["inputs"].items() if k.endswith("/src/"+name))
        assert file_ref(src)=={k:ref[k] for k in ("bytes","sha256")}
        (endpoint/name).write_bytes(src.read_bytes())
    for name,expected in b["staged"].items():
        if name.startswith("model-source/"):
            assert file_ref(OLD/name)=={k:expected[k] for k in ("bytes","sha256")}
    for binary in ("compiler","linker"):
        wanted=b[binary]
        resolved=Path(wanted["path"]).resolve(strict=True)
        assert resolved.is_relative_to(Path("/nix/store"))
        assert file_ref(resolved)=={k:wanted[k] for k in ("bytes","sha256")}

    commands={"behavior_core":a["commands"]["compile-core"]["argv"]}
    commands.update({name:b["commands"]["build-"+name]["argv"] for name in (*INTERNAL[1:],ENDPOINT)})
    references={k:{i:v[i] for i in ("bytes","sha256")} for k,v in b["bindings"].items()}
    for row in a["dependencies"].values() if isinstance(a["dependencies"],dict) else a["dependencies"]:
        if {"path","bytes","sha256"}<=set(row):
            references[row["path"]]={k:row[k] for k in ("bytes","sha256")}
    libraries=registry()
    write(HERE/"registry-inputs.json",libraries)
    arms={}
    for arm in ("clean","journal"):
        arms[arm]=compile_arm(arm,commands,profile,references,libraries,endpoint)
    assert registry()==libraries,"pinned registry changed during compilation"
    guard(profile)
    write(HERE/"paired-build.json",{"format":"core038.endpoint154-paired-build.v1",
                                   "scope":profile["scope"],"release_arms":arms,
                                   "sources":profile["source_arms"],"build_succeeded":True})

if __name__=="__main__":
    main()
