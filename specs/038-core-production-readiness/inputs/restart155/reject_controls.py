"""Exact-head and original-support controls for both diagnostic replay modes."""
import json
from pathlib import Path
import subprocess

from run_memo import OWN, MOUNT, BWRAP, PROFILE, read, write, digest, guard, fixture, limit

def main():
    receipt=json.loads(read(OWN/"memo-probe/build-result.json"))
    binding=receipt["artifacts"]["candidate_endpoint079"]
    exe=Path(binding["path"])
    assert digest(read(exe))=={k:binding[k] for k in ("bytes","sha256")}
    results=[]
    for mode in ("0","1"):
        for control,want in (
            ("other-head","SESSION_HISTORY_MISMATCH"),
            ("missing-support","SESSION_OPERATION_MISSING"),
        ):
            root=OWN/"products"/f"{control}-{mode}"
            expected,files=fixture(256,10,root)
            if control=="other-head":
                expected["head"]["record"]="sha256:"+"0"*64
            else:
                expected["operation_id"]="absent-operation"
            write(root/"restart-contract.json",expected)
            cmd=[BWRAP,"--unshare-all","--die-with-parent","--new-session","--clearenv",
                 "--dev","/dev","--proc","/proc","--ro-bind","/nix/store","/nix/store",
                 "--ro-bind",str(exe),str(exe),"--bind",str(root),str(MOUNT),
                 "--chdir",str(MOUNT),"--setenv","TZ","UTC","--setenv","TMPDIR",str(MOUNT),
                 "--setenv","CORE155_REPLAY_MEMO",mode,"--",str(exe),"restart",str(MOUNT)]
            result=subprocess.run(cmd,capture_output=True,timeout=PROFILE["run_wall_seconds"],
                                  preexec_fn=lambda:limit(PROFILE["run_cpu_seconds"]))
            assert result.returncode==1 and want.encode() in result.stderr,result.stderr[-2000:]
            assert not (root/"responses/restarted.json").exists()
            assert not (root/"restart-result.json").exists()
            assert {x.name for x in (root/"journal").iterdir()}=={Path(x).name for x in files}
            assert all(digest(read(root/k))==v for k,v in files.items())
            guard()
            results.append({"control":control,"memo":mode,"expected_code":want,
                            "actual_message":result.stderr.decode().strip(),
                            "exit":result.returncode,"originals_unchanged":True,
                            "response_absent":True,"binary_sha256":binding["sha256"]})
    assert all(results[i]["actual_message"]==results[i+2]["actual_message"] for i in range(2))
    write(OWN/"reject-controls.json",{"format":"core038.restart155-negative-controls.v1","results":results})
    print([(r["control"],r["memo"],r["expected_code"]) for r in results])

if __name__=="__main__":
    main()
