"""Recompute the attribution and the prospectively declared memo comparison."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

ROOT=Path(__file__).absolute().parent
def read(name):
    raw=(ROOT/name).read_bytes()
    return json.loads(raw),{"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
def row(name):
    doc,file=read(name)
    counters={}
    for line in doc["phase_record"]:
        phase,count,nanos=line.split()
        assert phase not in counters
        counters[phase]={"calls":int(count),"ns":int(nanos)}
    assert doc["restart"]["exact_original_response"] and doc["restart"]["no_append"]
    return doc,counters,file
def brief(row):
    d,c,file=row
    return {"case":d["case"],"population":d["population"],"position":d["position"],
            "elapsed_ns":d["restart"]["native_ns"],"timers":c,"receipt":file,
            "restored_response_sha256":d["restart"]["response_sha256"]}

def main():
    report={"format":"core038.restart155-independent-recheck.v1"}
    profile,_=read("memo-profile.json")
    reported={}
    cases=[(2,10),(256,10),(256,32),(256,144),(256,264)]
    for n,h in cases:
        observed=row(f"timed-{n}-{h}.json")
        d,c,_=observed
        assert d["population"]==n and d["position"]==h
        assert len(d["historical_files"])==h+3
        assert c["range_check"]["calls"]==1
        assert c["archived_evidence"]["calls"]==2*h
        assert c["snapshot_full"]["calls"]==h+4
        assert c["historical_rederive"]["calls"]==h+1
        assert c["journal_open"]["ns"]+c["session_recover"]["ns"]<=d["restart"]["native_ns"]
        reported[f"{n}-{h}"]=brief(observed)
    report["attribution"]=reported
    cases={
        10:{"0":["memo-control-a","memo-control-b"],"1":["memo-reuse-a","memo-reuse-b"]},
        144:{"0":["memo-control"],"1":["memo-reuse"]},
    }
    outcomes={}
    for h,arms in cases.items():
        samples={k:[row(f"{p}-256-{h}.json") for p in paths] for k,paths in arms.items()}
        original=samples["0"][0][0]
        for mode,group in samples.items():
            for d,c,_ in group:
                assert d["environment"]["CORE155_REPLAY_MEMO"]==mode
                for field in ("binary","contract","historical_files"):
                    assert d[field]==original[field]
                assert d["restart"]["response_sha256"]==original["restart"]["response_sha256"]
                assert c["archived_evidence"]["calls"]==2*h
                assert c["snapshot_full"]["calls"]==h+4
        occurrences={k:sorted({c["candidate_normalization"]["calls"] for d,c,f in group})
                     for k,group in samples.items()}
        assert len(occurrences["0"])==len(occurrences["1"])==1
        before=occurrences["0"][0]
        after=occurrences["1"][0]
        target=profile["acceptance_for_diagnostic"]["fewer_candidate_normalizations_by_at_least_percent"]
        def meets_target(count):
            return 100*count<=before*(100-target)
        assert not meets_target(before)
        assert meets_target(after)
        outcomes[str(h)]={"counts":[before,after],
                          "control_fails_reuse_threshold":True,
                          "candidate_passes_reuse_threshold":True,
                          "median_ns":{k:int(median(d["restart"]["native_ns"] for d,c,f in g))
                                       for k,g in samples.items()},
                          "rows":{k:[brief(r) for r in g] for k,g in samples.items()}}
    report["memo_pairs"]=outcomes
    negative,file=read("reject-controls.json")
    assert len(negative["results"])==4
    for i in range(2):
        a,b=negative["results"][i],negative["results"][i+2]
        assert a["actual_message"]==b["actual_message"]
        assert a["originals_unchanged"] and b["originals_unchanged"]
        assert a["response_absent"] and b["response_absent"]
    report["rejection_controls"]=file
    build,binding=read("plain/build-result.json")
    assert set(build["candidate_files"])=={
        "crates/behavior-store/src/store/session.rs",
        "crates/behavior-store/src/store/incremental/workload_tests.rs",
    }
    artifact={k:build["artifacts"]["candidate_endpoint079"][k] for k in ("bytes","sha256")}
    result_runs=[]
    for h in (144,264):
        control="memo-control" if h==144 else "original"
        candidate, _, candidate_receipt=row(f"candidate-plain-256-{h}.json")
        original, _, original_receipt=row(f"{control}-256-{h}.json")
        assert candidate["binary"]==artifact and not candidate["phase_record"]
        assert candidate["contract"]==original["contract"]
        assert candidate["historical_files"]==original["historical_files"]
        assert all(candidate["restart"][k]==original["restart"][k] for k in
                   ("history","response_sha256","exact_original_response","no_append"))
        result_runs.append({"position":h,"control_elapsed_ns":original["restart"]["native_ns"],
                            "candidate_elapsed_ns":candidate["restart"]["native_ns"],
                            "control_receipt":original_receipt,"candidate_receipt":candidate_receipt})
    report["plain_candidate"]={"build":binding,"runs":result_runs}
    (ROOT/"independent.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({h:{k:v[k] for k in ("counts","median_ns")} for h,v in outcomes.items()}))

if __name__=="__main__":
    main()
