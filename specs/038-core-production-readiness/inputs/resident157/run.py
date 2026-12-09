"""Pair the two resident release paths against the same archived outputs."""
from pathlib import Path
import os
import sys

ROOT=Path(__file__).absolute().parent
OLD=Path("/dev/shm/core038-endpoint154-inputs")
BASE=Path("/dev/shm/core038-resident156")
sys.path.insert(0,str(OLD))
import build_pair as staged
import run_pair as paired

def main():
    profile=staged.json_at(ROOT/"profile.json")
    build=staged.json_at(ROOT/"build.json")
    control=staged.json_at(BASE/"build.json")
    assert build["base_commit"]==profile["base_commit"] and build["base_tree"]==profile["base_tree"]
    assert control["exact_source_commit"]==profile["control_runtime_commit"]
    artifacts={k:v["artifacts"]["candidate_endpoint079"] for k,v in (("control",control),("candidate",build))}
    assert artifacts["control"]["sha256"]!=artifacts["candidate"]["sha256"]
    staged.HERE=paired.HERE=ROOT
    paired.OUT=ROOT/"runs"
    paired.OUT.mkdir(mode=0o700,exist_ok=True)
    for k in artifacts:
        (paired.OUT/k).mkdir(mode=0o700,exist_ok=True)
    disk=os.statvfs(ROOT)
    assert disk.f_bavail*disk.f_frsize>=profile["minimum_initial_tmpfs_bytes"]
    old_matrix=staged.json_at(OLD/"runs/result.json")
    assert old_matrix["status"]=="passed_diagnostic"
    cases={row["cell"]:row for row in (old_matrix["smoke"],*old_matrix["cells"])}
    result={"format":"core038.resident157-exact-reuse-result.v1","profile":staged.file_ref(ROOT/"profile.json"),
            "build":staged.file_ref(ROOT/"build.json"),"control":staged.file_ref(BASE/"build.json"),
            "status":"running","production_acceptance":False,"cells":[]}
    root_result=paired.OUT/"report.json"
    try:
        for index,(key,*order) in enumerate(profile["pair_order"]):
            if len(sys.argv)>1 and int(sys.argv[1])!=index:
                continue
            reference=cases[key]
            config=reference["config"]
            archival=OLD/"runs"/(key+".products.json")
            assert staged.file_ref(archival)==reference["exact_manifest"]
            expected=staged.json_at(archival)
            arms={}
            for arm in order:
                run=paired.execute(profile,arm,artifacts[arm],key,"run",config)
                restart=paired.execute(profile,arm,artifacts[arm],key,"restart",[])
                directory=paired.OUT/arm/key
                stdout=(paired.OUT/f"{key}.{arm}.run.stdout").read_text()
                raw,timings=paired.inspect(directory,config,stdout)
                actual=paired.products(directory)
                trace=actual.pop("resident-trace.json")
                assert actual==expected,[k for k in actual if actual[k]!=expected.get(k)][:10]
                if arm=="candidate":
                    hits=[int(line.split("=")[1]) for line in stdout.splitlines() if line.startswith("resident157_reused=")]
                    assert hits==[config[2]+config[3]],hits
                else:
                    hits=[]
                rows=staged.json_at(directory/"resident-trace.json")
                assert len(rows)==len(raw["all_samples"])
                rows=rows[config[2]:]
                phases={k:paired.quantile([{"value":row[k][1]} for row in rows],"value",50)
                        for k in ("candidate_compute","candidate_total","provenance_check","commit_recovery","prepare")}
                arms[arm]={"timing":timings,"phase_p50_ns":phases,"trace":trace,"measured_shape_reuse":hits,
                           "run":run,"restart":restart}
            cell={"key":key,"config":config,"reference_products":staged.file_ref(archival),
                  "exact_files":len(expected),"order":order,"arms":arms}
            result["cells"].append(cell)
            staged.write(paired.OUT/(key+".receipt.json"),cell)
            staged.write(root_result,result)
            print(key,{arm:[row["timing"]["p50_ns"],row["timing"]["p95_ns"]] for arm,row in arms.items()},flush=True)
        result["status"]="passed_diagnostic"
    except BaseException as e:
        result["status"]="incomplete"
        result["failure"]=f"{type(e).__name__}: {e}"
        raise
    finally:
        staged.write(root_result,result)
        print(result["status"],flush=True)

if __name__=="__main__":
    main()
