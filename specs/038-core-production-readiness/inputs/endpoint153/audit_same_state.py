"""Recompute exact history and command occurrence bytes from retained Journal files."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()

def read(root, rel):
    path = root / rel
    assert path.is_file() and not path.is_symlink()
    with path.open("rb") as stream:
        raw = stream.read(1024**2 + 1)
    assert len(raw) <= 1024**2
    return raw

def tagged(tag, value):
    body = {k:v for k,v in value.items() if k != "hash"}
    return "sha256:"+sha256(tag.encode()+b"\0"+encode(body)).hexdigest()

def main(root):
    run=json.loads(read(root,"changed-program.json"))
    recovered=json.loads(read(root,"changed-program-restart.json"))
    store=recovered["head"]["store"]
    def history(position):
        raw=read(root,f"journal/journal-{position:020}.json")
        entry=json.loads(raw)
        assert encode(entry)==raw
        record=entry["record"]
        digest=tagged(record["format"],record)
        assert digest==entry["head"]["last_record"]
        assert entry["head"]["state_ref"]==record["result_state"]
        assert record["result_state"]["position"]==position
        ref={"format":"behavior.history_ref.v1","store":store,"position":position,
             "state":record["result_state"]["state"],"record":digest}
        return ref,record,sha256(raw).hexdigest()

    parent,previous,parent_file=history(8)
    refs=[parent]
    items=[]
    outputs=[]
    for position,id in [(9,"same-tick-1"),(10,"same-tick-2")]:
        ref,record,sha=history(position)
        assert record["previous_record"]==refs[-1]["record"]
        assert record["bundle"]["evaluated_history"]==refs[-1]
        assert ref["state"]==parent["state"]
        assert record["bundle"]["behavior_version"]!=previous["bundle"]["behavior_version"]
        assert not any(record.get(k) for k in ("new_versions","created","removed","ref_changes"))
        cmds=record["bundle"]["record"]["commands"]["intents"]
        assert len(cmds)==2 and cmds[0]==cmds[1]
        counters=Counter()
        for intent in cmds:
            i_hash=intent["intent_hash"]
            index=counters[i_hash]
            counters[i_hash]+=1
            occurrence=tagged("behavior.command_occurrence.v1",{
                "store":store,"commit_record_hash":ref["record"],
                "intent_hash":i_hash,"multiplicity_index":index,
            })
            items.append({"command_occurrence_id":occurrence,"store":store,"history_position":position,
                          "commit_record_hash":ref["record"],"multiplicity_index":index,"intent":intent})
        support=json.loads(read(root,f"journal/operation-{id}.json"))
        assert support["parent"]==refs[-1]
        response=read(root,f"responses/{id}.json")
        assert support["observation"].encode()==response
        assert support["bundle"]["record"]==record["bundle"]["record"]
        assert run["transition_samples"][position-9]["history"]==ref
        assert run["transition_samples"][position-9]["reply_sha256"]==sha256(response).hexdigest()
        refs.append(ref)
        outputs.append({"event":ref,"file_sha256":sha,"reply_sha256":sha256(response).hexdigest()})
    assert len(set(x["command_occurrence_id"] for x in items))==4
    page={"format":"behavior.command_stream_page.v1","store":store,"after":parent,
          "observed_head":refs[-1],"items":items,"next_after":refs[-1],"complete":True}
    page_hash=sha256(encode(page)).hexdigest()
    assert page_hash==run["command_stream_sha256"]
    assert recovered["head"]==refs[-1]
    stale=json.loads(read(root,"journal/operation-old-program-pending.json"))
    assert stale["parent"]==parent
    assert stale["bundle"]["behavior_version"]==previous["bundle"]["behavior_version"]
    assert read(root,"responses/restarted.json")==read(root,"responses/same-tick-2.json")
    assert not (root/"journal/journal-00000000000000000011.json").exists()
    print(json.dumps({"format":"core038.endpoint153-same-state-audit.v1","parent":parent,
                      "parent_file_sha256":parent_file,"events":outputs,"no_restart_append":True,
                      "occurrence_ids":[x["command_occurrence_id"] for x in items],
                      "duplicate_intents_per_event":2,"command_stream_sha256":page_hash},indent=2))

if __name__=="__main__":
    main(Path(sys.argv[1]))
