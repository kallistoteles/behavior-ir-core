"""Reproduce the exact recovery of retained operations from fixed byte prefixes."""
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time

OWN=Path(__file__).absolute().parent
OLD=Path("/dev/shm/core038-endpoint154-inputs")
MOUNT=Path("/var/tmp/behavior-ir-core036-v2/w039/tmp")
BWRAP="/nix/store/dk88liwfgr1c3zgv1ic54kd01x58if5q-bubblewrap-0.13.1/bin/bwrap"
PROFILE=json.loads((OWN/"profile.json").read_bytes())
FORBIDDEN={"parameters.bin","compression_prover_key.bin","core.mir","feature-before038.json"}

def read(path):
    assert not FORBIDDEN.intersection(path.parts)
    assert path.is_file() and not path.is_symlink()
    with path.open("rb") as f:
        data=f.read(PROFILE["individual_file_bytes"]+1)
    assert len(data)<=PROFILE["individual_file_bytes"]
    return data

def write(path,result):
    path.write_text(json.dumps(result,indent=2)+"\n")

def digest(data):
    return {"bytes":len(data),"sha256":sha256(data).hexdigest()}

def guard():
    assert os.path.ismount("/dev/shm")
    size=0
    for folder,dirs,files in os.walk(OWN,followlinks=False):
        assert not FORBIDDEN.intersection(Path(folder).parts)
        assert not FORBIDDEN.intersection(dirs+files)
        for name in files:
            size+=(Path(folder)/name).lstat().st_blocks*512
    assert size<=PROFILE["maximum_owned_tmpfs_bytes"]
    return size

def limit(cpu):
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    for key,value in (
        (resource.RLIMIT_AS,PROFILE["address_space_bytes"]),
        (resource.RLIMIT_CPU,cpu),
        (resource.RLIMIT_FSIZE,PROFILE["individual_file_bytes"]),
        (resource.RLIMIT_CORE,0),
    ):
        resource.setrlimit(key,(value,value))

def fixture(n,position,root):
    base_cell="n256-h128" if position>144 else f"n{n}-h8"
    base=OLD/"runs/journal"/base_cell
    original=json.loads(read(base/"restart-contract.json"))
    manifest=json.loads(read(OLD/"runs"/(base_cell+".products.json")))
    matrix=json.loads(read(OLD/"runs/result.json"))
    archived=next(c for c in matrix["cells"] if c["cell"]==base_cell)
    content=read(OLD/"runs"/(base_cell+".products.json"))
    assert digest(content)==archived["exact_manifest"]
    assert matrix["status"]=="passed_diagnostic" and archived["matches_stage145_archived_originals"]
    timing=read(base/"result.json")
    assert digest(timing)==archived["arms"]["journal"]["raw_timing"]
    row=next(s for s in json.loads(timing)["all_samples"] if s["position"]==position)
    index=row["index"]
    id=f"operation-{index:04}"
    names=[f"journal/journal-{i:020}.json" for i in range(position+1)]
    names.extend([f"journal/operation-{id}.json","journal/writer.lock"])
    root.mkdir(mode=0o700)
    for folder in ("journal","responses"):
        (root/folder).mkdir(mode=0o700)
    files={}
    for name in names:
        raw=read(base/name)
        assert digest(raw)==manifest[name]
        (root/name).write_bytes(raw)
        files[name]=manifest[name]
    contract={"origin":original["origin"],"head":row["history"],"operation_id":id,
              "response_sha256":row["response_sha256"],"behavior_version":original["behavior_version"]}
    write(root/"restart-contract.json",contract)
    return contract,files

def run(binary,n,position,label,memo):
    assert memo in ("0","1")
    assert [n,position] in PROFILE["planned_prefixes"]
    assert os.statvfs(OWN).f_bavail*os.statvfs(OWN).f_frsize>=PROFILE["minimum_initial_tmpfs_bytes"]
    name=f"{label}-{n}-{position}"
    assert all(c.isalnum() or c=="-" for c in name)
    work=OWN/"products"/name
    work.parent.mkdir(mode=0o700,exist_ok=True)
    contract,files=fixture(n,position,work)
    cmd=[BWRAP,"--unshare-all","--die-with-parent","--new-session","--clearenv",
         "--dev","/dev","--proc","/proc","--ro-bind","/nix/store","/nix/store",
         "--ro-bind",str(binary),str(binary),"--bind",str(work),str(MOUNT),
         "--chdir",str(MOUNT),"--setenv","TZ","UTC","--setenv","TMPDIR",str(MOUNT),
         "--setenv","CORE155_REPLAY_MEMO",memo,"--",str(binary),"restart",str(MOUNT)]
    wall=PROFILE["run_wall_seconds"]
    observed=guard()
    started=time.monotonic_ns()
    stdout=OWN/(name+".stdout")
    stderr=OWN/(name+".stderr")
    with stdout.open("xb") as out,stderr.open("xb") as err:
        proc=subprocess.Popen(cmd,stdout=out,stderr=err,
                              preexec_fn=lambda:limit(PROFILE["run_cpu_seconds"]))
        try:
            while proc.poll() is None:
                observed=max(observed,guard())
                assert time.monotonic_ns()-started<wall*1_000_000_000
                time.sleep(0.25)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=10)
    assert proc.returncode==0,read(stderr)[-3000:]
    output=json.loads(read(work/"restart-result.json"))
    actual=digest(read(work/"responses/restarted.json"))
    assert output["history"]==contract["head"]
    assert output["response_sha256"]==actual["sha256"]==contract["response_sha256"]
    assert output["exact_original_response"] and output["no_append"]
    assert {x.name for x in (work/"journal").iterdir()}=={Path(x).name for x in files}
    assert all(digest(read(work/k))==v for k,v in files.items())
    phases=[]
    for line in read(stderr).splitlines():
        if line.startswith(b"[DEBUG-155] "):
            phases.append(line.removeprefix(b"[DEBUG-155] ").decode())
    result={"format":"core038.restart155-result.v1","case":name,"population":n,"position":position,
            "binary":digest(read(binary)),"environment":{"CORE155_REPLAY_MEMO":memo},"contract":contract,"historical_files":files,
            "restart":output,"phase_record":phases,"peak_owned_tmpfs_bytes":observed,
            "stdout":digest(read(stdout)),"stderr":digest(read(stderr))}
    write(OWN/(name+".json"),result)
    print(name,output["native_ns"],actual["sha256"],len(files),flush=True)

if __name__=="__main__":
    binary=Path(sys.argv[1])
    receipt=json.loads(read(OWN/"memo-probe/build-result.json"))
    binding=receipt["artifacts"]["candidate_endpoint079"]
    assert str(binary)==binding["path"] and digest(read(binary))=={k:binding[k] for k in ("bytes","sha256")}
    run(binary,int(sys.argv[2]),int(sys.argv[3]),sys.argv[4],sys.argv[5])
