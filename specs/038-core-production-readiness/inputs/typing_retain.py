"""Retain bounded closed typing diagnostics, with explicit environment scope."""
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
R = Path(__file__).absolute().parents[3]
sys.path.insert(0, str(R / "experiments/kernel037"))
from runner import guarded, read
F = R / "specs/038-core-production-readiness"
E = F / "evidence"
P = Path("/var/tmp/behavior-ir-core036-v2/w039")
ENV_KEYS = {"PATH", "RUSTFLAGS", "RUSTC", "RUSTC_BOOTSTRAP", "RUSTUP_TOOLCHAIN",
    "LD_LIBRARY_PATH", "LEAN_PATH", "LEAN_SYSROOT", "LEAN_NUM_THREADS", "MALLOC_ARENA_MAX",
    "CARGO_HOME", "CARGO_TARGET_DIR", "CHARON_CACHE_DIR", "TMPDIR",
    "CARGO_PROFILE_DEV_OPT_LEVEL", "CARGO_PROFILE_DEV_DEBUG_ASSERTIONS", "CARGO_PROFILE_DEV_OVERFLOW_CHECKS"}

def digest(data): return hashlib.sha256(data).hexdigest()

def scoped_environment(value):
    changed = False
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            if key == "environment" and isinstance(item, dict):
                result[key] = {k:v for k,v in item.items() if k in ENV_KEYS}
                result["retained_environment_scope"] = "Only declared build/tool flag and path keys; private inherited host environment omitted."
                changed |= result[key] != item
            else:
                result[key], nested = scoped_environment(item); changed |= nested
        return result, changed
    if isinstance(value, list):
        result = []
        for item in value:
            selected, nested = scoped_environment(item); result.append(selected); changed |= nested
        return result, changed
    return value, False

def main():
    output = guarded(E / "typing-owner-001"); output.mkdir(exist_ok=False)
    blobs = guarded(output / "blobs"); blobs.mkdir()
    rows = []; selected = set()
    def add(path):
        path = guarded(path)
        if not path.is_file(): return
        relative = str(path.relative_to(P))
        if relative in selected: return
        selected.add(relative)
        raw = read(path); data = raw; transformed = False
        if path.suffix == ".json":
            value, transformed = scoped_environment(json.loads(raw))
            if transformed: data = (json.dumps(value, sort_keys=True)+"\n").encode()
        sha = digest(data); packed = gzip.compress(data, mtime=0)
        compressed = len(data)>1024 and len(packed)+64<len(data)
        retained = packed if compressed else data
        target = guarded(blobs / (sha+(".gz" if compressed else ".raw")))
        if target.exists():
            if read(target) != retained: raise ValueError("TypingRetainedBlobIdentity")
        else: target.write_bytes(retained)
        restored = gzip.decompress(read(target)) if compressed else read(target)
        if restored != data: raise ValueError("TypingRetentionRoundtrip")
        rows.append({"private_path":relative,"private_bytes":len(raw),"private_sha256":digest(raw),
            "retained_path":str(target.relative_to(F)),"retained_bytes":len(retained),
            "retained_sha256":digest(retained),"decoded_bytes":len(data),"decoded_sha256":sha,
            "codec":"gzip" if compressed else "identity", "environment_scoped":transformed})
    def walk(directory):
        directory = guarded(directory)
        if not directory.is_dir(): return
        for child in sorted(directory.iterdir()):
            child = guarded(child)
            if child.is_dir():
                if child.name not in {"compiled", "host-tools", "target", ".git"}: walk(child)
            elif child.suffix in {".json", ".txt", ".rs", ".py", ".lean", ".llbc", ".toml", ".lock"}: add(child)
    for group in ["typing-extractions", "typing-translations", "typing-comparisons", "typing-controls", "typing-models",
        "typing-tool-interface001", "typing-tool-interface002", "typing-tool-version003",
        "typing-upstream-source001", "slice-compat001", "typing-comparison001"]:
        walk(P / group)
    for name in ["typing-candidate001", *["typingcandidate"+str(i).zfill(3) for i in range(2,9)]]:
        project = guarded(P / name)
        if not project.is_dir(): continue
        subject_path = guarded(project / "candidate-subject.json"); add(subject_path)
        subject = json.loads(read(subject_path))
        for item in subject["files"]:
            if item["changed"] or item["path"] == "Cargo.lock": add(project / item["path"])
        controller = guarded(project / "controller.py")
        if controller.exists(): add(controller)
    closed = []
    for directory in sorted(E.iterdir()):
        directory = guarded(directory)
        if not directory.is_dir() or not directory.name.startswith(("typing-", "phase-allocation-")): continue
        if directory == output or directory.name == "typing-retain001": continue
        receipt = guarded(directory / "receipt.json")
        after = guarded(E / (directory.name+"-source-after.json"))
        if not receipt.exists(): continue
        rb = read(receipt); r = json.loads(rb)
        if not r["tree_empty"] or not r["group_empty"]: raise ValueError("UnclosedTypingRun")
        checked = None if not after.exists() else json.loads(read(after))["source_unchanged"]
        if checked is False: raise ValueError("ChangedTypingNativeSource")
        closed.append({"run":directory.name,"receipt_path":str(receipt.relative_to(F)),
            "receipt_sha256":digest(rb),"exit_code":r["exit_code"],"stop_reason":r["stop_reason"],
            "native_source_unchanged":checked,"tree_empty":True,"group_empty":True})
    git = "/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git"
    subprocess.run([git,"diff","--quiet","HEAD","--","Cargo.toml","Cargo.lock","crates/behavior-core/src","crates/behavior-core/Cargo.toml"], cwd=R, check=True)
    head = subprocess.check_output([git,"rev-parse","HEAD"],cwd=R).decode().strip()
    latest = guarded(output / "latest"); latest.mkdir()
    readable = {
        "types.rs":P / "typingcandidate008/crates/behavior-core/src/semantic/types.rs",
        "candidate-subject.json":P / "typingcandidate008/candidate-subject.json",
        "comparison-result.json":P / "typing-comparisons/compare007/result.json",
        "extraction-result.json":P / "typing-extractions/typingcandidate008/result.json",
        "lean-result.json":P / "typing-models/model005/result.json",
        "wrong-error-control.json":P / "typing-controls/wrongerror001/result.json"}
    for name, source in readable.items(): guarded(latest / name).write_bytes(read(guarded(source)))
    manifest = {"format":"core038.typing-owner-retention.v1", "production_base_commit":head,
        "entries":rows,"closed_runs":closed,
        "scope":"Complete existing selected private diagnostic text/source/LLBC/generated inputs and outputs; no binaries or compiled caches. Private projects reconstruct from the bound production source plus retained changed files/prepared lock. Earlier inherited-environment fields are explicitly scoped for publication; private originals remain unchanged.",
        "native_correspondence":"unestablished","whole_product_complete":False}
    guarded(output / "manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(json.dumps({"retained_files":len(rows),"closed_runs":len(closed),"manifest_sha256":digest(read(output / "manifest.json"))}))

if __name__ == "__main__": main()
