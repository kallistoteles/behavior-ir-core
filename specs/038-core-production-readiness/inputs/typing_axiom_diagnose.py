"""Diagnose failed audit; this script supplies no proof acceptance."""
import json, os, sys, subprocess
from pathlib import Path
R=Path(__file__).absolute().parents[3]
sys.path.insert(0,str(R/"experiments/kernel037"))
from runner import guarded,read
F=R/"specs/038-core-production-readiness"
sys.path.insert(0,str(F/"inputs"))
from model_gate import tools
from nonpos_lean_probe_v2 import dependency_library_paths
P=Path("/var/tmp/behavior-ir-core036-v2/w039")
prior=guarded(P/"typing-proofs/operandsaxiom008")
config=tools();backend=Path(json.loads(read(F/"inputs/tools.json"))["backend"])
work=guarded(P/sys.argv[1]);work.mkdir(exist_ok=False)
s=read(prior/"project/Audit.lean").decode().replace('throwError "Wrong expected theorem type"','throwError m!"Wrong expected theorem type for {info.name}: actual {info.type}; expected {expected}"')
p=guarded(work/"Diagnostic.lean");p.write_text(s)
env={**os.environ,**config["environment"],"LEAN_NUM_THREADS":"1","LEAN_PATH":os.pathsep.join(map(str,[prior/"compiled",prior/"imports",*dependency_library_paths(backend)]))}
r=subprocess.run([str(Path(config["sdk"])/"bin/lean"),"-j1","-s131072","-M4096",str(p)],capture_output=True,env=env,timeout=60)
guarded(work/"stdout.txt").write_bytes(r.stdout);guarded(work/"stderr.txt").write_bytes(r.stderr)
print(r.stdout.decode());print(r.stderr.decode());print("diagnostic_exit",r.returncode)
