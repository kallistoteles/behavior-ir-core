"""Measure repeated encoding of a single immutable admitted module."""
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).absolute().parent
ROOT=HERE.parent
OLD=Path("/dev/shm/core038-endpoint154-inputs")
sys.path.insert(0,str(OLD))
import build_pair as staged

profile=staged.json_at(ROOT/"profile.json")
staged.HERE=ROOT
release=staged.json_at(ROOT/"build.json")
arts=release["artifacts"]
core=Path(arts["behavior_core"]["path"])
engine=Path(arts["behavior_engine"]["path"])
for key,path in (("behavior_core",core),("behavior_engine",engine)):
    assert staged.file_ref(path)=={k:arts[key][k] for k in ("bytes","sha256")}
assert core.parent==engine.parent
assert staged.file_ref(HERE/"ld8.rs")==release["harness"]["ld8.rs"]
args=release["commands"]["candidate_endpoint079"]["rustc_argv"]
base=[staged.BWRAP,"--unshare-all","--die-with-parent","--new-session","--clearenv",
      "--dev","/dev","--proc","/proc","--ro-bind","/nix/store","/nix/store"]
source=HERE/"probe.rs"
target=HERE/"probe"
build=base+["--ro-bind",str(core.parent),str(core.parent),"--ro-bind",str(staged.DEPS),str(staged.DEPS),
     "--bind",str(HERE),str(HERE),"--chdir",str(HERE),"--setenv","TMPDIR",str(HERE),"--",
     args[0],"--edition=2024",str(source),"-Copt-level=3",
     next(v for v in args if v.startswith("-Clinker=")),
     f"-Ldependency={staged.DEPS}",f"-Ldependency={core.parent}","--extern",f"behavior_core={core}",
     "--extern",f"behavior_engine={engine}",
     "--extern",next(v for v in args if v.startswith("serde_json=")),"-o",str(target)]
subprocess.run(build,check=True,timeout=45,preexec_fn=lambda:staged.limits(profile))
run=base+["--ro-bind",str(target),str(target),"--",str(target)]
result=subprocess.run(run,capture_output=True,check=True,timeout=10,preexec_fn=lambda:staged.limits(profile))
output=HERE/"result.json"
output.write_bytes(result.stdout)
measurement=staged.json_at(output)
assert measurement["behavior_version"]==staged.json_at(ROOT/"runs/candidate/n256-h8/result.json")["behavior_version"]
staged.write(HERE/"receipt.json",{"core":staged.file_ref(core),"engine":staged.file_ref(engine),
            "source":staged.file_ref(source),"result":staged.file_ref(output),"build":build,"exit":result.returncode,
            "scope":"One canonical encoder in isolation; call counts and complete-operation savings are unmeasured"})
print({k:v for k,v in measurement.items() if k!="raw_samples_ns"})
