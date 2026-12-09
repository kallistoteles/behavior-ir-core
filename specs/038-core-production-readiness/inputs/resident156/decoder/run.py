"""Build only Core and the exact record-decoder differential probe."""
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).absolute().parent
OLD=Path("/dev/shm/core038-endpoint154-inputs")
sys.path.insert(0,str(OLD))
import build_pair as staged

resident=staged.json_at(ROOT.parent/"profile.json")
profile=staged.json_at(ROOT/"profile.json")
build_receipt=staged.json_at(OLD/"paired-build.json")["release_arms"]["journal"]
source_receipt=staged.json_at(OLD/"source-pair.json")["source_arms"]["journal"]
core=build_receipt["commands"]["behavior_core"]["rustc_argv"]
baseline=Path(build_receipt["artifacts"]["behavior_core"]["path"])
assert staged.file_ref(baseline)=={k:build_receipt["artifacts"]["behavior_core"][k] for k in ("bytes","sha256")}
assert profile["source_commit"]==resident["source_commit"]
staged.HERE=ROOT.parent
src=ROOT/"candidate-source"
bin_dir=ROOT/"build"
fixtures=ROOT/"fixtures"
for directory in (src,bin_dir,fixtures):
    directory.mkdir(mode=0o700)
for rel,ref in source_receipt["files"].items():
    if not rel.startswith("crates/behavior-core/"):
        continue
    put=src/rel
    put.parent.mkdir(parents=True,exist_ok=True)
    file=OLD/"sources/journal"/rel
    assert staged.file_ref(file)=={k:ref[k] for k in ("bytes","sha256")}
    data=file.read_bytes()
    if rel.endswith("/src/record.rs"):
        old=b"serde_json::from_value(raw.clone()).map_err(|error| record_error(error.to_string()))?;"
        a=data.index(b"fn validate_record08(raw: &Json)")
        b=data.index(b"fn project_current_common",a)
        part=data[a:b]
        assert part.count(old)==1
        data=data[:a]+part.replace(old,b"serde::Deserialize::deserialize(raw).map_err(|error| record_error(error.to_string()))?;")+data[b:]
    put.write_bytes(data)
staged.guard(resident)
lib=bin_dir/"libbehavior_core.rlib"
args=[v for v in core if not v.startswith("-Ldependency=/dev/shm/")]
args[next(i for i,v in enumerate(args) if v.endswith(".rs"))]=str(src/"crates/behavior-core/src/lib.rs")
args[args.index("-o")+1]=str(lib)
args[next(i for i,v in enumerate(args) if v.startswith("-Cmetadata="))]="-Cmetadata=resident156_borrowed_codec"
env={**build_receipt["commands"]["behavior_core"]["env"],"CARGO_MANIFEST_DIR":str(src/"crates/behavior-core")}
compile_core=staged.execute(bin_dir,src,ROOT,"candidate-core",args,env,resident)
commands={}
artifacts={}
for arm,library in (("control",baseline),("candidate",lib)):
    work=bin_dir/arm
    work.mkdir(mode=0o700)
    executable=work/"decoder"
    argv=[core[0],"--edition=2024",str(ROOT/"probe.rs"),"-Copt-level=3",
          next(x for x in core if x.startswith("-Clinker=")),
          f"-Ldependency={staged.DEPS}",f"-Ldependency={library.parent}",
          "--extern",f"behavior_core={library}","--extern",
          "serde_json="+next(x.split("=",1)[1] for x in core if x.startswith("serde_json=")).replace(".rmeta",".rlib"),
          "-o",str(executable)]
    # Only the control link reads the frozen Stage 154 artifact directory.
    prefix=[staged.BWRAP,"--unshare-all","--die-with-parent","--new-session","--clearenv",
            "--dev","/dev","--proc","/proc","--ro-bind","/nix/store","/nix/store",
            "--ro-bind",str(staged.DEPS),str(staged.DEPS),
            "--ro-bind",str(library.parent),str(library.parent),
            "--ro-bind",str(ROOT),str(ROOT),"--bind",str(work),str(work),
            "--chdir",str(work),"--setenv","TMPDIR",str(work),"--"]
    subprocess.run(prefix+argv,check=True,timeout=60,preexec_fn=lambda:staged.limits(resident))
    commands[arm]=argv
    artifacts[arm]={"path":str(executable),**staged.file_ref(executable)}
assert artifacts["control"]["sha256"]!=artifacts["candidate"]["sha256"]
case_ref={}
smoke=staged.json_at(OLD/"runs/smoke.products.json")
for n,name in enumerate(("finish","activate")):
    rel=f"journal/journal-{9+n:020}.json"
    path=OLD/"runs/journal/smoke"/rel
    assert staged.file_ref(path)==smoke[rel]
    raw=staged.json_at(path)["record"]["bundle"]["record"]
    staged.write(fixtures/(name+".json"),raw)
    case_ref[name]={"original_event":smoke[rel],"fixture":staged.file_ref(fixtures/(name+".json"))}
runs={}
for name,arm in profile["case_order"]:
    path=fixtures/(name+".json")
    binary=artifacts[arm]["path"]
    cmd=[staged.BWRAP,"--unshare-all","--die-with-parent","--new-session","--clearenv","--dev","/dev","--proc","/proc",
         "--ro-bind","/nix/store","/nix/store","--ro-bind",str(fixtures),str(fixtures),
         "--ro-bind",binary,binary,"--",binary,str(path)]
    result=subprocess.run(cmd,capture_output=True,check=True,timeout=profile["run_wall_seconds"],
                          preexec_fn=lambda:staged.limits(resident))
    assert len(result.stdout)<=4*staged.MIB
    (ROOT/f"{name}-{arm}.json").write_bytes(result.stdout)
    runs[name,arm]=staged.json_at(ROOT/f"{name}-{arm}.json")
    print(name,arm,len(runs[name,arm]["malformed_and_optional"]),flush=True)
rows={}
for name in ("finish","activate"):
    a,b=(runs[name,k] for k in ("control","candidate"))
    assert [a[k] for k in ("expected","malformed_and_optional")]==[b[k] for k in ("expected","malformed_and_optional")]
    report={}
    for arm,result in (("control",a),("candidate",b)):
        values=sorted(result["samples_ns"])
        assert len(values)==profile["samples"]
        report[arm]={"p50_ns":values[63],"p95_ns":values[121],"result":staged.file_ref(ROOT/f"{name}-{arm}.json")}
    rows[name]=report
staged.write(ROOT/"result.json",{"rows":rows,"fixtures":case_ref,"executables":artifacts,
             "candidate_compile":compile_core,"link_commands":commands,
             "materialized_input_and_all_errors_equal":True})
print(rows,flush=True)
