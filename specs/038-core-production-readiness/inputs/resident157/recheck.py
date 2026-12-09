"""Recompute paired latencies, exact observations, restarts and qualification scope."""
from hashlib import sha256
import json
from pathlib import Path
from math import ceil

ROOT=Path(__file__).absolute().parent
def read(path):
    raw=path.read_bytes()
    return json.loads(raw),{"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
def q(values,percent):
    return sorted(values)[ceil(len(values)*percent/100)-1]
def main():
    report,digest=read(ROOT/"runs/report.json")
    assert report["status"]=="passed_diagnostic" and not report["production_acceptance"]
    results=[]
    exact=0
    for cell in report["cells"]:
        key=cell["key"]
        config=cell["config"]
        rows={}
        observations={}
        restarts={}
        for arm in cell["order"]:
            base=ROOT/"runs"/arm/key
            observed,result_id=read(base/"result.json")
            traces,trace_id=read(base/"resident-trace.json")
            restart,restart_id=read(base/"restart-result.json")
            assert restart["exact_original_response"] and restart["no_append"]
            receipt=cell["arms"][arm]
            assert result_id==receipt["timing"]["raw_timing"]
            assert restart_id==receipt["timing"]["raw_restart"]
            assert trace_id==receipt["trace"]
            assert len(observed["samples"])==config[3]
            assert observed["samples"]==observed["all_samples"][config[2]:]
            assert len(traces)==len(observed["all_samples"])
            observations[arm]=[(r["response_sha256"],r["all_eight_sha256"],r["history"],r["affected_entities"])
                               for r in observed["all_samples"]]
            restarts[arm]=(restart["history"],restart["response_sha256"])
            times=[r["complete_ns"] for r in observed["samples"]]
            med,tail=q(times,50),q(times,95)
            assert med==receipt["timing"]["p50_ns"] and tail==receipt["timing"]["p95_ns"]
            rows[arm]={"p50_ns":med,"p95_ns":tail,"restart_ns":restart["native_ns"],
                       "phase_p50_ns":receipt["phase_p50_ns"]}
        assert observations["control"]==observations["candidate"]
        assert restarts["control"]==restarts["candidate"]
        assert cell["arms"]["candidate"]["measured_shape_reuse"]==[config[2]+config[3]]
        exact+=cell["exact_files"]
        results.append({"case":key,"exact_files":cell["exact_files"],"samples_per_arm":config[3],
                        "reused":cell["arms"]["candidate"]["measured_shape_reuse"][0],"arms":rows,
                        "median_delta_ns":rows["control"]["p50_ns"]-rows["candidate"]["p50_ns"]})
    assert exact==1526 and len(results)==3
    target={"format":"core038.resident157-paired-recheck.v1","inputs":digest,"results":results,
            "exact_files_per_arm":exact,"all_original_observations":True,"fresh_recovery_no_append":True,
            "production_acceptance":False}
    (ROOT/"independent.json").write_text(json.dumps(target,indent=2)+"\n")
    print(json.dumps(results))
if __name__=="__main__":
    main()
