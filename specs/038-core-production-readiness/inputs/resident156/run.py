"""Run the retained workload with source attribution and exact output comparisons."""
from pathlib import Path
import sys
import os

ROOT=Path(__file__).absolute().parent
OLD=Path("/dev/shm/core038-endpoint154-inputs")
sys.path.insert(0,str(OLD))
import build_pair as staged
import run_pair as paired

def totals(traces,measured):
    assert len(traces)==len(measured["all_samples"])
    times={name:[] for name in set().union(*(row.keys() for row in traces))}
    for timing,phase in zip(measured["all_samples"],traces):
        assert phase["prepare"][0]==phase["commit_recovery"][0]==phase["deliver"][0]==1
        assert phase["prepare"][1]<=timing["prepare_ns"]
        assert phase["commit_recovery"][1]<=timing["commit_with_recovery_ns"]
        assert phase["deliver"][1]<=timing["delivery_ns"]
        assert phase["candidate_compute"][0]>0
        assert phase["journal_file_sync"][0]==phase["journal_directory_sync"][0]==2
        assert phase["journal_support"][0]==phase["journal_event"][0]==1
        assert phase["provenance"][0]==phase["provenance_check"][0]==1
        for name,values in times.items():
            value=phase.get(name,[0,0])
            assert len(value)==2 and 0<=value[1]<=value[0]*timing["complete_ns"]
            values.append({"calls":value[0],"inclusive_ns":value[1]})
    warm=measured["warmup"]
    return {name:{"median_calls":paired.quantile(row[warm:],"calls",50),
                  "p50_inclusive_ns":paired.quantile(row[warm:],"inclusive_ns",50),
                  "p95_inclusive_ns":paired.quantile(row[warm:],"inclusive_ns",95)}
            for name,row in sorted(times.items())}

def main():
    profile=staged.json_at(ROOT/"profile.json")
    build_path=ROOT/"build.json"
    build=staged.json_at(build_path)
    assert (build["exact_source_commit"],build["exact_source_tree"])==(profile["source_commit"],profile["source_tree"])
    assert staged.owned_bytes(ROOT)<profile["maximum_owned_tmpfs_bytes"]
    disk=os.statvfs(ROOT)
    assert disk.f_bavail*disk.f_frsize>=profile["minimum_initial_tmpfs_bytes"]
    staged.HERE=paired.HERE=ROOT
    paired.OUT=ROOT/"runs"
    paired.OUT.mkdir(mode=0o700,exist_ok=True)
    (paired.OUT/"trace").mkdir(mode=0o700,exist_ok=True)
    old_matrix=staged.json_at(OLD/"runs/result.json")
    assert old_matrix["status"]=="passed_diagnostic"
    cases={row["cell"]:row for row in (old_matrix["smoke"],*old_matrix["cells"])}
    result={"format":"core038.resident156-phase-result.v1","profile":staged.file_ref(ROOT/"profile.json"),
            "build":staged.file_ref(build_path),"stage154_matrix":staged.file_ref(OLD/"runs/result.json"),
            "status":"running","production_acceptance":False,"cells":[]}
    root_result=paired.OUT/"report.json"
    try:
        for index,config in enumerate(profile["planned_runs"]):
            n,h,warmup,count=config
            key=f"n{n}-h{h}" if warmup else "smoke"
            if len(sys.argv)>1 and int(sys.argv[1])!=index:
                continue
            artifact=build["artifacts"]["candidate_endpoint079"]
            run=paired.execute(profile,"trace",artifact,key,"run",config)
            restart=paired.execute(profile,"trace",artifact,key,"restart",[])
            directory=paired.OUT/"trace"/key
            raw,stats=paired.inspect(directory,config,(paired.OUT/f"{key}.trace.run.stdout").read_text())
            trace=staged.json_at(directory/"resident-trace.json")
            phases=totals(trace,raw)
            exact=paired.products(directory)
            trace_binding=exact.pop("resident-trace.json")
            old=OLD/"runs"/(key+".products.json")
            old_receipt=cases[key]
            assert staged.file_ref(old)==old_receipt["exact_manifest"]
            expected = staged.json_at(old)
            assert exact == expected, [k for k in exact if exact[k] != expected.get(k)][:10]
            receipt={"key":key,"config":config,"statistics":stats,"phases":phases,"trace":trace_binding,
                     "exact_history_products":len(exact),"reference_products":staged.file_ref(old),
                     "run":run,"restart":restart}
            staged.write(paired.OUT/(key+".receipt.json"),receipt)
            result["cells"].append(receipt)
            staged.write(root_result,result)
            print(key,stats["p50_ns"],stats["p95_ns"],flush=True)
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
