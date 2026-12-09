"""Reproduce the observed busy-fixture launch and confirm the test-only retry."""
import json
from pathlib import Path
import subprocess
import sys
import time

OWN=Path(__file__).absolute().parent
OLD=Path("/dev/shm/core038-endpoint154-inputs")
sys.path.insert(0,str(OLD))
import build_pair as staged

profile=staged.json_at(OWN.parent/"profile.json")
staged.HERE=OWN.parent
receipt=staged.json_at(OLD/"paired-build.json")["release_arms"]["journal"]
compiler=receipt["commands"]["behavior_verify"]["rustc_argv"][0]
verify=Path(receipt["artifacts"]["behavior_verify"]["path"])
assert staged.file_ref(verify)=={k:receipt["artifacts"]["behavior_verify"][k] for k in ("bytes","sha256")}
target=OWN/"probe"
base=[staged.BWRAP,"--unshare-all","--die-with-parent","--new-session","--clearenv",
      "--dev","/dev","--proc","/proc","--ro-bind","/nix/store","/nix/store"]
build=base+["--ro-bind",str(staged.DEPS),str(staged.DEPS),
     "--ro-bind",str(verify.parent),str(verify.parent),"--bind",str(OWN),str(OWN),
     "--chdir",str(OWN),"--setenv","TMPDIR",str(OWN),"--",
     compiler,"--edition=2024",str(OWN/"probe.rs"),"-Copt-level=3",
     next(v for v in receipt["commands"]["behavior_verify"]["rustc_argv"] if v.startswith("-Clinker=")),
     f"-Ldependency={staged.DEPS}",f"-Ldependency={verify.parent}",
     "--extern",f"behavior_verify={verify}","-o",str(target)]
subprocess.run(build,check=True,timeout=45,preexec_fn=lambda:staged.limits(profile))
work=OWN/"run"
work.mkdir(mode=0o700)
run=base+["--ro-bind",str(target),str(target),"--bind",str(work),"/run/fixture",
          "--chdir","/run/fixture","--",str(target)]
started=time.monotonic_ns()
observed=subprocess.run(run,capture_output=True,check=True,timeout=10,
                        preexec_fn=lambda:staged.limits(profile))
state={"format":"core038.resident156-solver-fixture.v1","linked_verify":staged.file_ref(verify),
       "helper":staged.file_ref(OWN/"support/solver_process.rs"),"probe":staged.file_ref(OWN/"probe.rs"),
       "elapsed_ns":time.monotonic_ns()-started,"stdout":observed.stdout.decode(),
       "stderr":observed.stderr.decode(),"exit":observed.returncode}
staged.write(OWN/"receipt.json",state)
print(state["stdout"],end="")
