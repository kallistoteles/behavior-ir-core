"""Compile one fully bound release attribution binary from the Stage 155 source."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import urllib.request

ROOT=Path(__file__).absolute().parent
OLD=Path("/dev/shm/core038-endpoint154-inputs")
COLD=Path("/dev/shm/core038-restart155")
sys.path.insert(0,str(OLD))
import build_pair as staged

DEPS=staged.DEPS
SOURCES=ROOT/"sources"
HARNESS=ROOT/"harness"
BUILD=ROOT/"build"
PROFILE=staged.json_at(ROOT/"profile.json")

TIMERS={
    "store/session.rs":[("pub fn prepare(","prepare"),("pub fn commit_with_recovery(","commit_recovery"),
                         ("pub fn deliver<W: Write>(","deliver"),("fn require_current(","require_current"),
                         ("fn accepted(","confirm")],
    "store.rs":[("fn invoke_mode(","invoke"),("fn validate_snapshot(","snapshot"),("fn validate_snapshot_full(","snapshot_full"),
                ("fn snapshot_identity(","snapshot_identity"),("fn bind_schema(","bind_schema"),
                ("fn capture_invocation_provenance(","provenance"),("fn bundle_from_evaluation(","bundle"),
                ("fn commit_impl(","store_commit"),("fn rederive_for(","rederive"),
                ("pub(crate) fn check_reproduced_decision_evidence(","decision_evidence")],
    "recovery.rs":[("pub(crate) fn capture(","provenance_check")],
    "documents.rs":[("pub fn hash_of<T: Serialize>(","document_hash"),
                    ("pub(crate) fn governance_candidate_shared(","candidate_total")],
    "documents/candidate_memo.rs":[("fn compute(","candidate_compute"),("fn eligible(","candidate_budget"),
                                   ("pub(super) fn normalize(","candidate_memo")],
    "journal.rs":[("fn save_operation(","journal_support"),("fn publish_transition(","journal_event"),
                  ("fn publish_document<T: Serialize>(","journal_general_publication"),
                  ("fn publish_bytes(","journal_publish_bytes"),("fn refresh(","journal_refresh"),
                  ("fn lock(","journal_lock"),("fn commit_record(","journal_commit")],
    "store/incremental/mod.rs":[("pub(super) fn validate_incremental_child_at(","local_child"),
                                ("pub(super) fn carry_incremental_child(","carry_child")],
}

def replace(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)

def scope(text,phase):
    returnf=f'crate::trace156::time("{phase}")'
    return "{ let _trace = "+returnf+"; "+text+" }"

def add_at(text,marker,phase):
    assert text.count(marker)==1,marker
    where=text.index("{",text.index(marker))+1
    return text[:where]+f'\n        let _trace = crate::trace156::time("{phase}");'+text[where:]

def instrument(name,text):
    if name=="lib.rs":
        return text+"\n"+(ROOT/"trace.rs").read_text()
    for marker,phase in TIMERS[name]:
        text=add_at(text,marker,phase)
    if name=="journal.rs":
        before,start,after=section(text,"    fn publish_document<","\n}\nmacro_rules!")
        for expr,phase in [
            ("serde_json::to_value(entry).map_err(error)?","journal_serde"),
            ("behavior_core::canonical::to_canonical_string(&value).map_err(error)?","journal_canonical"),
            ("drop(behavior_core::canonical::strict_value(value).map_err(error)?)","journal_reader_guard"),
            ("file.sync_all().map_err(error)?","journal_file_sync"),
            ("self.directory.sync_all().map_err(error)?","journal_directory_sync"),
        ]:
            start=replace(start,expr,scope(expr,phase))
        text=before+start+after
    if name=="store.rs":
        before,part,after=section(text,"    fn invoke_mode(","        // Only fresh invocation")
        part=replace(part,"let (record, observed) = match mode {",
                     'let (record, observed) = { let _trace = crate::trace156::time("invoke_resolved"); match mode {')
        end=part.rindex("        };")
        text=before+part[:end]+part[end:].replace("        };","        } };",1)+after
    return text

def section(text,start,end):
    a=text.index(start)
    b=text.index(end,a)
    return text[:a],text[a:b],text[b:]

def harness():
    names=("main.rs","capture.rs","ld8.rs","observation.rs")
    previous=staged.json_at(OLD/"paired-build.json")
    original=OLD/"endpoint-input"
    for name in names:
        data=(original/name).read_bytes()
        (HARNESS/name).write_bytes(data)
    p=HARNESS/"main.rs"
    text=p.read_text()
    text=replace(text,"let mut all_samples=vec![];","let mut operation_traces=vec![];let mut all_samples=vec![];")
    text=replace(text,"let started=Instant::now();let t=Instant::now();let req=decode(text)?;",
                 "behavior_store::trace156::begin();let started=Instant::now();let t=Instant::now();let req=decode(text)?;")
    text=replace(text,"let delivery_ns=ns(t);let complete_ns=ns(started);",
                 "let delivery_ns=ns(t);let complete_ns=ns(started);operation_traces.push(behavior_store::trace156::finish());")
    text=replace(text,'    assert!(!cfg!(debug_assertions));write_json(&root.join("result.json"),&result)?;',
                 '    write_json(&root.join("resident-trace.json"),&json!(operation_traces))?;\n    assert!(!cfg!(debug_assertions));write_json(&root.join("result.json"),&result)?;')
    p.write_text(text)

def verify_commit():
    url="https://api.github.com/repos/kallistoteles/behavior-ir-core/git/commits/"+PROFILE["source_commit"]
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"core-resident-qualification"}),timeout=14) as r:
        raw=r.read(128*1024+1)
    assert len(raw)<=128*1024
    commit=json.loads(raw)
    assert commit["sha"]==PROFILE["source_commit"] and commit["tree"]["sha"]==PROFILE["source_tree"]
    return commit

def main():
    upstream=verify_commit()
    baseline=staged.json_at(OLD/"source-pair.json")["source_arms"]["journal"]
    replacement=staged.json_at(COLD/"plain/build-result.json")["candidate_files"]
    receipt=staged.json_at(OLD/"paired-build.json")["release_arms"]["journal"]
    assert baseline["tree"]==PROFILE["paired_control_tree"] and upstream["parents"][0]["sha"]==baseline["commit"]
    for folder in (SOURCES,HARNESS,BUILD):
        folder.mkdir(mode=0o700,exist_ok=True)
    acquired={}
    changed={}
    for rel,identity in baseline["files"].items():
        if not rel.startswith(("crates/behavior-store/","crates/behavior-engine/","tests/fixtures/")):
            continue
        file=(COLD/"plain/source"/rel if rel in replacement else OLD/"sources/journal"/rel)
        wanted=replacement.get(rel,identity)
        assert staged.file_ref(file)=={k:wanted[k] for k in ("bytes","sha256")}
        acquired[rel]={k:wanted[k] for k in ("bytes","sha256")}
        target=SOURCES/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        short=rel.removeprefix("crates/behavior-store/src/")
        if short=="lib.rs" or short in TIMERS:
            target.write_text(instrument(short,file.read_text()))
            changed[rel]=staged.file_ref(target)
        else:
            target.write_bytes(file.read_bytes())
    for name in ("behavior_core","behavior_verify"):
        identity=receipt["artifacts"][name]
        lib=Path(identity["path"])
        assert staged.file_ref(lib)=={k:identity[k] for k in ("bytes","sha256")}
        (BUILD/lib.name).write_bytes(lib.read_bytes())
    harness()
    staged.HERE=ROOT
    profile={**PROFILE}
    commands={}
    artifacts={}
    for name in ("behavior_store","behavior_engine","behavior_models","candidate_endpoint079"):
        previous=receipt["commands"][name]
        args=previous["rustc_argv"][:]
        artifact=BUILD/("endpoint" if name=="candidate_endpoint079" else f"lib{name}.rlib")
        if name=="candidate_endpoint079":
            manifest=HARNESS
            source=HARNESS/"main.rs"
        elif name=="behavior_models":
            manifest=Path(previous["env"]["CARGO_MANIFEST_DIR"])
            source=manifest/"src/lib.rs"
        else:
            manifest=SOURCES/"crates"/name.replace("_","-")
            source=manifest/"src/lib.rs"
        args[next(i for i,v in enumerate(args) if v.endswith(".rs"))]=str(source)
        for i,v in enumerate(args):
            if "-Cmetadata=" in v:
                args[i]=f"-Cmetadata=resident156_{name}"
            elif str(OLD/"build/journal") in v:
                args[i]=v.replace(str(OLD/"build/journal"),str(BUILD))
        args[args.index("-o")+1]=str(artifact)
        env={**previous["env"],"CARGO_MANIFEST_DIR":str(manifest)}
        commands[name]=staged.execute(BUILD,SOURCES,HARNESS,name,args,env,profile)
        artifacts[name]={"path":str(artifact),**staged.file_ref(artifact)}
        print(name,commands[name]["elapsed_ns"],artifacts[name]["sha256"],flush=True)
    staged.guard(profile)
    staged.write(ROOT/"build.json",{"commands":commands,"artifacts":artifacts,
                                   "exact_source_commit":upstream["sha"],"exact_source_tree":upstream["tree"]["sha"],
                                   "original_inputs":acquired,"instrumented_files":changed,
                                   "harness":{name:staged.file_ref(HARNESS/name) for name in ("main.rs","capture.rs","observation.rs","ld8.rs")}})

if __name__=="__main__":
    main()
