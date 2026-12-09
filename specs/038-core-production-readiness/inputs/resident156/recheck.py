"""Recompute nearest-rank resident costs and arithmetic latency budgets."""
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
from math import ceil

ROOT=Path(__file__).absolute().parent
def read(path):
    data=path.read_bytes()
    return json.loads(data),{"bytes":len(data),"sha256":sha256(data).hexdigest()}
def q(values,percent):
    return sorted(values)[ceil(len(values)*percent/100)-1]
def main():
    report,digest=read(ROOT/"runs/report.json")
    assert report["status"]=="passed_diagnostic" and not report["production_acceptance"]
    results=[]
    for cell in report["cells"]:
        key=cell["key"]
        base=ROOT/"runs/trace"/key
        operations,timing_id=read(base/"result.json")
        traces,trace_id=read(base/"resident-trace.json")
        assert trace_id==cell["trace"] and timing_id==cell["statistics"]["raw_timing"]
        assert len(traces)==len(operations["all_samples"])
        assert operations["samples"]==operations["all_samples"][operations["warmup"]:]
        rows=list(zip(operations["samples"],traces[operations["warmup"]:],strict=True))
        complete=[r["complete_ns"] for r,t in rows]
        proof=[t["provenance_check"][1] for r,t in rows]
        candidate=[t["candidate_total"][1] for r,t in rows]
        assert q(complete,50)==cell["statistics"]["p50_ns"]
        assert q(complete,95)==cell["statistics"]["p95_ns"]
        for (r,t),p,c in zip(rows,proof,candidate,strict=True):
            assert c+p<=r["complete_ns"]
            assert t["candidate_total"][0]==4 and t["candidate_compute"][0]==1
            assert p<=t["provenance"][1]<=r["commit_with_recovery_ns"]
        same_ratio=[Fraction(max(0,t-50_000_000),p+c) for t,p,c in zip(complete,proof,candidate,strict=True)]
        results.append({"case":key,"exact_files":cell["exact_history_products"],
                        "samples":len(rows),"p50_ns":q(complete,50),"p95_ns":q(complete,95),
                        "arithmetic_p50_ns_after_subtracting_one_phase":{
                            "provenance_reconstruction":q([t-p for t,p in zip(complete,proof,strict=True)],50),
                            "candidate_total":q([t-c for t,c in zip(complete,candidate,strict=True)],50),
                            "both":q([t-p-c for t,p,c in zip(complete,proof,candidate,strict=True)],50)},
                        "equal_fraction_of_two_spans_to_fit_50ms_p50":float(q(same_ratio,50))})
    assert sum(row["exact_files"] for row in results)==1526
    target={"format":"core038.resident156-phase-budget.v1","inputs":digest,
            "scope":"Counterfactual arithmetic on individual measured samples with other time held fixed. Neither check is waived and this is not physical ext4 qualification.",
            "results":results}
    (ROOT/"budget.json").write_text(json.dumps(target,indent=2)+"\n")
    print(json.dumps(results))
if __name__=="__main__":
    main()
