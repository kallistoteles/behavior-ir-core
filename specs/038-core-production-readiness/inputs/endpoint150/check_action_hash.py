"""Compare the exact TransitionRecord methods with deterministic test dependencies."""
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import subprocess
import sys

HERE = Path(__file__).resolve().parent
RELATIVE = Path("crates/behavior-store/src/documents.rs")
RUSTC = "/nix/store/6w2dzfizkrgkjz3bgb9mm8y0fb4pmizq-rust-minimal-1.98.1/bin/rustc"
LINKER = "/nix/store/z4c6k0mrlkwl3s4w9ysxc8vq1wylm3ms-gcc-wrapper-15.3.0/bin/cc"
BWRAP = "/nix/store/dk88liwfgr1c3zgv1ic54kd01x58if5q-bubblewrap-0.13.1/bin/bwrap"
MIB = 1024 * 1024

SUPPORT = r"""
use std::{cell::Cell, fmt};
thread_local! {
    static BUNDLE_CHECKS: Cell<u32> = const { Cell::new(0) };
}
#[derive(Clone, Debug, Eq, PartialEq)]
enum StoreError {
    BundleInvalid(String),
}
type R<T> = Result<T, StoreError>;
const TAG_TRANSITION_RECORD: &str = "v1";
const TAG_TRANSITION_RECORD_V2: &str = "v2";
const TAG_COMMIT_BUNDLE: &str = "b1";
const KIND_MIGRATION: &str = "migration";

#[derive(Clone, Debug, Eq, PartialEq)]
struct StateRef { position: u64 }
#[derive(Clone, Debug)]
struct HistoryRef { history_state: StateRef, record: String }
impl HistoryRef {
    fn state_ref(&self) -> StateRef { self.history_state.clone() }
    fn from_json(_: &str) -> R<Self> { panic!("no migration enters an action-construction test"); }
}
#[derive(Clone, Debug)]
struct CommitBundle {
    format: String,
    evaluated_history: Option<HistoryRef>,
    hashable: bool,
}
impl CommitBundle {
    fn hash(&self) -> R<String> {
        BUNDLE_CHECKS.with(|n| n.set(n.get() + 1));
        if self.hashable { Ok(format!("bundle:{self:?}")) }
        else { Err(StoreError::BundleInvalid("invalid content".into())) }
    }
}

#[derive(Clone, Debug)]
struct Json;
impl std::ops::Index<&str> for Json {
    type Output = Self;
    fn index(&self, _: &str) -> &Self { self }
}
impl fmt::Display for Json {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result { f.write_str("null") }
}
#[derive(Clone, Debug)]
struct Migration { format: Option<String>, candidate: Option<Json> }
impl Migration {
    fn hash(&self) -> R<String> { panic!("no migration enters an action-construction test"); }
}
#[derive(Clone, Debug)]
struct TransitionRecord {
    format: String, kind: Option<String>, bundle: Option<CommitBundle>,
    migration: Option<Migration>, evaluated_against: StateRef, previous_record: String,
    committed_on: StateRef, result_state: StateRef, position: u64, bundle_hash: String,
}

fn hash_of(tag: &str, doc: &TransitionRecord) -> R<String> {
    Ok(format!("{}:{:?}", tag, doc))
}
"""

HARNESS = r"""
fn run(previous: bool, record: TransitionRecord, bundle: CommitBundle)
    -> (R<String>, u32)
{
    BUNDLE_CHECKS.with(|n| n.set(0));
    let answer = if previous {
        local_reference(record, bundle)
    } else {
        record.hash_new_action(bundle).map(|(_, hash)| hash)
    };
    (answer, BUNDLE_CHECKS.with(Cell::get))
}
fn local_reference(mut record: TransitionRecord, bundle: CommitBundle) -> R<String> {
    record.bundle_hash = bundle.hash()?;
    record.bundle = Some(bundle);
    record.reference_hash()
}
fn main() {
    let mut cases = 0;
    let mut successful = 0;
    let mut failed = 0;
    let mut fewer_checks = 0;
    for format in ["v1", "v2", "unrecognized"] {
      for kind in [None, Some("action"), Some("other")] {
        for bundle_format in ["b1", "b2"] {
          for history in [None, Some((4, "parent")), Some((5, "parent")), Some((4, "fork"))] {
            for hashable in [false, true] {
              for (committed, position, result) in [(4, 5, 5),(3, 5, 5),(4, 4, 5),(4, 5, 6)] {
                let record = TransitionRecord {
                    format: format.into(), kind: kind.map(str::to_owned), bundle: None,
                    migration: None, evaluated_against: StateRef { position: 4 },
                    previous_record: "parent".into(), committed_on: StateRef {position: committed},
                    result_state: StateRef {position: result}, position, bundle_hash: String::new(),
                };
                let bundle = CommitBundle {
                    format: bundle_format.into(), hashable,
                    evaluated_history: history.map(|(position, record)| HistoryRef {
                        history_state: StateRef {position}, record: record.into(),
                    }),
                };
                let (want, before_count) = run(true, record.clone(), bundle.clone());
                let (got, after_count) = run(false, record, bundle);
                assert_eq!(want, got, "{format} {kind:?} {bundle_format} {history:?} {committed} {position} {result}");
                let reduction = u32::from(format == "v2" && kind == Some("action") && hashable);
                assert_eq!(after_count + reduction, before_count);
                cases += 1;
                fewer_checks += reduction;
                if got.is_ok() { successful += 1; } else { failed += 1; }
              }
            }
          }
        }
      }
    }
    println!("{cases} {successful} {failed} {fewer_checks}");
}
"""

def exact_methods(source):
    start = source.index("impl TransitionRecord {")
    stop = source.index("    /// Whether this is a migration record", start)
    return source[start:stop] + "}\n"

def limit():
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    for key, size in (
        (resource.RLIMIT_AS, 1536 * MIB),
        (resource.RLIMIT_CPU, 30),
        (resource.RLIMIT_CORE, 0),
        (resource.RLIMIT_FSIZE, 16 * MIB),
    ):
        resource.setrlimit(key, (size, size))

def shell_free_run(work, argv):
    isolate = [
        BWRAP, "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
        "--dev", "/dev", "--proc", "/proc", "--ro-bind", "/nix/store", "/nix/store",
        "--bind", str(work), str(work), "--chdir", str(work), "--setenv", "TMPDIR", str(work),
        "--setenv", "PATH", "/run/current-system/sw/bin", "--ro-bind",
        "/run/current-system/sw/bin", "/run/current-system/sw/bin", "--",
    ]
    return subprocess.run(isolate + argv, preexec_fn=limit, capture_output=True, timeout=40, text=True)

def main():
    before, after = [Path(p).read_text() for p in sys.argv[1:]]
    before = exact_methods(before)
    linked_reference = before.replace("pub fn hash(", "fn reference_hash(", 1)
    linked_reference = linked_reference.replace("check_kind()", "reference_check_kind()", 1)
    linked_reference = linked_reference.replace("pub fn check_kind(", "fn reference_check_kind(", 1)
    after = exact_methods(after)
    work = HERE / "action-hash-flow"
    work.mkdir(exist_ok=True)
    stats = os.statvfs(work)
    assert stats.f_bavail * stats.f_frsize > 64 * MIB
    outputs = {}
    controls = {
        "original": after,
        "skip_kind_check": after.replace("self.check_kind_with_action_bundle(|_| Ok(()))?;", "", 1),
        "repeat_bundle_hash": after.replace("self.check_kind_with_action_bundle(|_| Ok(()))?;", "self.check_kind()?;", 1),
    }
    for label, candidate in controls.items():
        assert label == "original" or candidate != after
        src = work / (label + ".rs")
        binary = work / label
        src.write_text(
            SUPPORT + linked_reference + candidate + HARNESS
        )
        compiler = shell_free_run(work, [
            RUSTC, "--edition=2024", "-Awarnings", f"-Clinker={LINKER}", "-o", str(binary), str(src),
        ])
        if compiler.returncode != 0:
            raise RuntimeError(compiler.stderr)
        run = shell_free_run(work, [str(binary)])
        if label == "original":
            assert run.returncode == 0, run.stderr
            outputs["cases"], outputs["matches"], outputs["errors"], outputs["fewer_bundle_checks"] = (
                int(n) for n in run.stdout.split()
            )
            outputs["success_cases"] = outputs.pop("matches")
        else:
            assert run.returncode == 101 and "assertion" in run.stderr, run.stderr
            outputs[label] = "rejected"
    outputs["source_sha256"] = {
        "old_extracted_methods": sha256(before.encode()).hexdigest(),
        "new_extracted_methods": sha256(after.encode()).hexdigest(),
    }
    outputs["actual_crate_build"] = False
    outputs["test_dependencies"] = ["bundle hash", "record serializer", "migration"]
    print(json.dumps(outputs, indent=2))

if __name__ == "__main__":
    main()
