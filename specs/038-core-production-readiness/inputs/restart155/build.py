"""Insert diagnostic timers into copies of the exact Stage 154 recovery source."""
import json
from pathlib import Path
import shutil
import sys

from run import OWN, OLD, PROFILE, read, write, digest, guard

sys.path.insert(0,str(OLD))
import build_pair as staged

UPSTREAM=OLD/"sources/journal"
SOURCE=OWN/"source"
HARNESS=OWN/"harness"
BUILD=OWN/"build"
PHASES=[
    "journal_open","journal_lock","journal_refresh","journal_read_document","journal_decode",
    "journal_read_barriers","journal_structural_commit","store_open","session_recover",
    "session_open","origin_export","head_export","legacy_audit","behavior_replay","data_replay",
    "range_check","archived_evidence","historical_rederive","snapshot_full","snapshot_acquire",
    "snapshot_behavior","core_replay","decision_evidence","delivery",
]

def replace(text,old,new,start=None):
    if start is not None:
        i=text.index(start)
        tail=text[i:]
        assert old in tail,old
        return text[:i]+tail.replace(old,new,1)
    assert text.count(old)==1,old
    return text.replace(old,new)

def timer(text,phase,start,anchor="{\n"):
    end=text.index(anchor,text.index(start))+len(anchor)
    return text[:end]+f'        let _restart_probe = crate::restart_probe::time("{phase}");\n'+text[end:]

def span(text,phase,statement):
    return replace(text,statement,f'{{ let _restart_probe = crate::restart_probe::time("{phase}"); {statement} }}')

def instrument(sources):
    def edit(name,fn):
        p=sources/name
        before=read(p)
        after=fn(before.decode()).encode()
        assert before!=after
        p.write_bytes(after)
    edit("lib.rs",lambda text:text+"\n#[doc(hidden)]\npub mod restart_probe;\n")
    (sources/"restart_probe.rs").write_text(
        """//! Diagnostic counters. This module is present only in the instrumented build.
use std::sync::atomic::{AtomicU64, Ordering::Relaxed};
use std::time::Instant;

static NAMES: &[&str] = &PHASES;
static CALLS: [AtomicU64; NAMES.len()] = [const { AtomicU64::new(0) }; NAMES.len()];
static TIMES: [AtomicU64; NAMES.len()] = [const { AtomicU64::new(0) }; NAMES.len()];

pub struct Span {
    name: usize,
    start: Instant,
}
pub fn time(name: &str) -> Span {
    let name = NAMES.iter().position(|entry| *entry == name)
        .unwrap_or_else(|| panic!("unknown restart timer {name}"));
    Span { name, start: Instant::now() }
}
impl Drop for Span {
    fn drop(&mut self) {
        TIMES[self.name].fetch_add(self.start.elapsed().as_nanos() as u64, Relaxed);
        CALLS[self.name].fetch_add(1, Relaxed);
    }
}
pub fn report() {
    for (i, phase) in NAMES.iter().enumerate() {
        eprintln!("[DEBUG-155] {phase} {} {}", CALLS[i].load(Relaxed), TIMES[i].load(Relaxed));
    }
}
""".replace("PHASES",json.dumps(PHASES)))
    def journal(text):
        for phase,name in [
            ("journal_open","pub fn open(root:"),
            ("journal_lock","    fn lock(&self)"),
            ("journal_refresh","    fn refresh(&self"),
            ("journal_read_document","    fn read_document<T"),
        ]:
            text=timer(text,phase,name)
        text=replace(text,"let entry = behavior_core::canonical::decode_closed(text).map_err(error)?;",
                     'let entry = { let _restart_probe = crate::restart_probe::time("journal_decode"); behavior_core::canonical::decode_closed(text).map_err(error)? };')
        text=replace(text,"file.sync_all().map_err(error)?;\n        self.directory.sync_all().map_err(error)?;\n        Ok(Some(entry))",
                     '{ let _restart_probe = crate::restart_probe::time("journal_read_barriers"); file.sync_all().map_err(error)?; self.directory.sync_all().map_err(error)?; }\n        Ok(Some(entry))')
        text=replace(text,"if cache.commit(","if { let _restart_probe = crate::restart_probe::time(\"journal_structural_commit\"); cache.commit(")
        text=replace(text,")? != CasOutcome::Applied",")? } != CasOutcome::Applied")
        return text
    edit("journal.rs",journal)
    def store(text):
        text=timer(text,"store_open","    pub fn open(backend:")
        text=timer(text,"historical_rederive","    pub(crate) fn rederive_archived(","> {\n")
        text=timer(text,"snapshot_full","    fn validate_snapshot_full(")
        text=replace(text,"        let mut keys = BTreeSet::new();",
                     '        let acquire = crate::restart_probe::time("snapshot_acquire");\n        let mut keys = BTreeSet::new();',
                     start="    fn validate_snapshot_full(")
        text=replace(text,"        behavior_core::eval::check_behavior_snapshot(module, &values, &facts)",
                     '        drop(acquire);\n        let _behavior = crate::restart_probe::time("snapshot_behavior");\n        behavior_core::eval::check_behavior_snapshot(module, &values, &facts)',
                     start="    fn validate_snapshot_full(")
        return text
    edit("store.rs",store)
    def session(text):
        for phase,name in [("session_open","    pub fn open("),("session_recover","    pub fn recover("),("legacy_audit","fn audit_legacy<")]:
            text=timer(text,phase,name)
        text=span(text,"origin_export","store.export_seed_at(expected.origin_program, expected.expected_origin)?")
        return span(text,"head_export","store.export_seed_at(program, expected.expected_head)?")
    edit("store/session.rs",session)
    def replay(text):
        for phase,name in [
            ("behavior_replay","pub fn replay_behavior_with<"),("data_replay","pub fn replay_data<"),
            ("range_check","fn validate_range<"),("archived_evidence","fn validate_archived_event<"),
        ]:
            text=timer(text,phase,name)
        text=span(text,"core_replay","behavior_core::replay(module, &b.record.to_string())")
        return replace(text,"                crate::store::check_reproduced_decision_evidence(",
                       '                let _restart_probe = crate::restart_probe::time("decision_evidence");\n                crate::store::check_reproduced_decision_evidence(',
                       start="pub fn replay_behavior_with<")
    edit("replay.rs",replay)

def endpoint():
    saved=(OLD/"endpoint-input/main.rs").read_text()
    imports="""mod ld8;
use behavior_engine::store::{Backend, Store, journal::JournalBackend, session::{Establishment,Session}};
use behavior_engine::store::documents::HistoryRef;
use behavior_engine::semantic::Module;
use serde_json::{Value,json};
use sha2::{Digest,Sha256};
use std::{collections::BTreeMap,fs::{self,File,OpenOptions},io::{self,Write},os::unix::fs::OpenOptionsExt,path::Path,time::Instant};
"""
    common=saved[saved.index("type BenchResult<T>"):saved.index("fn write_gzip(")]
    common=common[:common.index("fn mkdir(")]+common[common.index("fn read("):]
    sink=saved[saved.index("struct Sink"):saved.index("fn request(")]
    establish=saved[saved.index("fn establish<"):saved.index("fn original<")]
    restart=saved[saved.index("fn restart("):saved.index("fn main()")]
    restart=replace(restart,"let mut sink=Sink::open(&output)?;session.deliver(&mut sink)?;assert_eq!(sink.syncs,1);drop(sink);",
                    'let delivery=behavior_store::restart_probe::time("delivery");let mut sink=Sink::open(&output)?;session.deliver(&mut sink)?;assert_eq!(sink.syncs,1);drop(sink);drop(delivery);')
    main="""fn main() {
    let args: Vec<_> = std::env::args().collect();
    assert!(args.len()==3 && args[1]=="restart");
    if let Err(e)=restart(Path::new(&args[2])) {
        eprintln!("ENDPOINT_FAILURE: {e}");
        std::process::exit(1);
    }
    behavior_store::restart_probe::report();
}
"""
    (HARNESS/"main.rs").write_text(imports+common+sink+establish+restart+main)
    (HARNESS/"ld8.rs").write_bytes(read(OLD/"endpoint-input/ld8.rs"))

def main():
    for path in (SOURCE,HARNESS,BUILD):
        path.mkdir(mode=0o700)
    original=json.loads(read(OLD/"paired-build.json"))["release_arms"]["journal"]
    expected=json.loads(read(OLD/"source-pair.json"))["source_arms"]["journal"]
    assert expected["commit"]==PROFILE["exact_source_commit"] and expected["tree"]==PROFILE["exact_source_tree"]
    copied={}
    for rel,ref in expected["files"].items():
        if rel.startswith(("crates/behavior-store/","crates/behavior-engine/","tests/fixtures/")):
            data=read(UPSTREAM/rel)
            assert digest(data)=={k:ref[k] for k in ("bytes","sha256")}
            path=SOURCE/rel
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(data)
            copied[rel]=digest(data)
    for name in ("behavior_core","behavior_verify"):
        source=Path(original["artifacts"][name]["path"])
        raw=read(source)
        assert digest(raw)=={k:original["artifacts"][name][k] for k in ("bytes","sha256")}
        (BUILD/source.name).write_bytes(raw)
    instrument(SOURCE/"crates/behavior-store/src")
    endpoint()
    staged.HERE=OWN
    profile={**PROFILE,"process_address_space_bytes":PROFILE["address_space_bytes"],
             "compile_process_cpu_seconds":PROFILE["compile_cpu_seconds"],
             "compile_process_wall_seconds":PROFILE["compile_wall_seconds"]}
    commands={}
    artifacts={}
    for name in ("behavior_store","behavior_engine","candidate_endpoint079"):
        previous=original["commands"][name]
        args=previous["rustc_argv"][:]
        artifact=BUILD/("endpoint" if name=="candidate_endpoint079" else f"lib{name}.rlib")
        if name=="candidate_endpoint079":
            args=[v for i,v in enumerate(args) if not v.startswith("behavior_models=")
                  and not (v=="--extern" and args[i+1].startswith("behavior_models="))]
            manifest=HARNESS
            source=HARNESS/"main.rs"
        else:
            manifest=SOURCE/"crates"/name.replace("_","-")
            source=manifest/"src/lib.rs"
        args[next(i for i,v in enumerate(args) if v.endswith(".rs"))]=str(source)
        for i,v in enumerate(args):
            if "-Cmetadata=" in v:
                args[i]=f"-Cmetadata=restart155_{name}"
            elif str(OLD/"build/journal") in v:
                args[i]=v.replace(str(OLD/"build/journal"),str(BUILD))
        args[args.index("-o")+1]=str(artifact)
        env={**previous["env"],"CARGO_MANIFEST_DIR":str(manifest)}
        commands[name]=staged.execute(BUILD,SOURCE,HARNESS,name,args,env,profile)
        artifacts[name]={"path":str(artifact),**digest(read(artifact))}
        print(name,commands[name]["elapsed_ns"],artifacts[name]["sha256"],flush=True)
    guard()
    changed={k:digest(read(SOURCE/k)) for k,v in copied.items() if digest(read(SOURCE/k))!=v}
    changed["crates/behavior-store/src/restart_probe.rs"]=digest(read(SOURCE/"crates/behavior-store/src/restart_probe.rs"))
    write(OWN/"build-result.json",{"commands":commands,"artifacts":artifacts,
                                   "exact_source_commit":expected["commit"],"exact_source_tree":expected["tree"],
                                   "original_inputs":copied,"instrumented_files":changed,
                                   "narrow_harness":{name:digest(read(HARNESS/name)) for name in ("main.rs","ld8.rs")}})

if __name__=="__main__":
    main()
