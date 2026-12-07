"""Verify the trace's containment independently and partition commit elapsed time."""
from collections import Counter
import json
from pathlib import Path
import sys

receipt = json.loads(Path(sys.argv[1]).read_bytes())
raw_path = Path(sys.argv[2])
raw = raw_path.read_bytes()
import hashlib
assert hashlib.sha256(raw).hexdigest() == receipt["commands"]["endpoint"]["stderr"]["sha256"]
events=[]
for line in raw.decode().splitlines():
    name, kind, start, end = line.split()
    assert name=="trace131"
    first,last=int(start),int(end)
    assert 0<=first<=last
    events.append((kind,first,last))
roots=[e for e in events if e[0]=="commit_with_recovery"]
assert len(roots)==len(receipt["native_result"]["samples"])==2 and roots[0][2]<roots[1][1]
parts=("store_provenance","store_rederive","support_publish","event_publish","session_accepted")
result=[]
for (_,a,b), sample, old in zip(roots, receipt["native_result"]["samples"], receipt["attributions"], strict=True):
    inside=[event for event in events if a<=event[1]<=event[2]<=b]
    phases=Counter(e[0] for e in inside)
    totals={k:sum(z-y for label,y,z in inside if label==k) for k in phases}
    assert {k:(v["calls"],v["total_ns"]) for k,v in old["spans"].items()}=={
        k:(v,totals[k]) for k,v in phases.items()
    }
    chosen={}
    for k in parts:
        [interval]=[(y,z) for label,y,z in inside if label==k]
        chosen[k]=interval
    for (_,first),(_,second) in zip(sorted(chosen.items(),key=lambda row:row[1]),sorted(chosen.items(),key=lambda row:row[1])[1:]):
        assert first[1]<=second[0]
    assert totals["commit_with_recovery"]<=sample["commit_with_recovery_ns"]
    assert phases["journal_file_sync"]==phases["journal_directory_sync"]==2
    for key in ("support_publish","event_publish"):
        p,q=chosen[key]
        for k in ("journal_serde","journal_canonical","journal_file_sync","journal_directory_sync"):
            assert sum(1 for label,y,z in inside if label==k and p<=y<=z<=q)==1
    assert phases["provenance_replay"]==1 and totals["provenance_replay"]<=totals["store_provenance"]
    result.append(dict(
        action=sample["action"],
        complete_ns=sample["complete_ns"],
        commit_api_ns=sample["commit_with_recovery_ns"],
        disjoint_ns={k:q-p for k,(p,q) in chosen.items()},
        unattributed_commit_ns=sample["commit_with_recovery_ns"]-sum(q-p for p,q in chosen.values()),
        all_inclusive_ns=totals,
        span_counts=dict(phases),
    ))
assert len(events)==sum(sum(x["span_counts"].values()) for x in result)
print(json.dumps(result, indent=2))
