"""Fresh-check the byte insertion theorem and bind its premises to pinned Rust."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import resource
import subprocess
import sys

HERE = Path(__file__).absolute().parent
LEAN = "/nix/store/7m5ds60a41w276hsx3rybv76x3609l6k-lean4-4.30.0/bin/lean"
BWRAP = "/nix/store/dk88liwfgr1c3zgv1ic54kd01x58if5q-bubblewrap-0.13.1/bin/bwrap"
MIB = 1024**2

def limit():
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    for key, n in [(resource.RLIMIT_AS, 3072 * MIB), (resource.RLIMIT_CPU, 30),
                   (resource.RLIMIT_CORE, 0), (resource.RLIMIT_FSIZE, 16 * MIB)]:
        resource.setrlimit(key, (n, n))

def check(work, args):
    isolate = [
        BWRAP, "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
        "--dev", "/dev", "--proc", "/proc", "--ro-bind", "/nix/store", "/nix/store",
        "--bind", str(work), str(work), "--chdir", str(work), "--setenv", "TMPDIR", str(work),
        "--setenv", "LEAN_PATH", str(work), "--",
    ]
    return subprocess.run(isolate + [LEAN, "-j", "1", "-s", "8192", "-M", "1024", "-DwarningAsError=true"] + args, preexec_fn=limit,
                          capture_output=True, timeout=50, text=True)

def main():
    source = Path(sys.argv[1]).read_text()
    start = source.index("fn finish_evaluated_record(")
    stop = source.index("/// Checks document and statically", start)
    method = source[start:stop]
    required = (
        'record["record_id"] = Json::Null;',
        "text.push('{');",
        'if key == "record_id" {\n                identity_offset = text.len();\n                continue;',
        "if has_fields {\n                text.push(',');",
        'text.push_str(inner_text);',
        "text.push('}');\n    let record_id",
        'tagged_hash_canonical_text("behavior.invocation_record.v1", &text)',
        'record["record_id"] = json!(record_id);',
        'if identity_offset > 1 {\n        format!(",\\"record_id\\":\\"{record_id}\\"")',
        'else if has_fields {\n        format!("\\"record_id\\":\\"{record_id}\\",")',
        'else {\n        format!("\\"record_id\\":\\"{record_id}\\"")',
        'text.insert_str(identity_offset, &identity_field);',
    )
    locations = [method.index(fragment) for fragment in required]
    assert locations == sorted(locations)
    assert source.count("let mut record = finish_evaluated_record(") == 1
    assert 'let inner_text = crate::canonical::to_canonical_string(record.as_json())?;' in source

    work = HERE / "encoding-proof"
    work.mkdir(exist_ok=True, mode=0o700)
    assert os.path.ismount("/dev/shm") and os.statvfs(work).f_bavail * os.statvfs(work).f_frsize >= 32 * MIB
    proof = (HERE / "InvocationEncoding.lean").read_text()
    model = work / "InvocationEncoding.lean"
    model.write_text(proof)
    compiled = check(work, ["-o", "InvocationEncoding.olean", model.name])
    assert compiled.returncode == 0, compiled.stdout + compiled.stderr
    roots = ("hashPreimage", "insertField", "originalRecordBytes")
    for root in roots:
        match = re.search(r"'InvocationEncoding\."+root+r"' depends on axioms: \[(.*?)\]",
                          compiled.stdout)
        assert match and set(match.group(1).split(", ")) <= {"propext", "Quot.sound"}, compiled.stdout

    audit = work / "Audit.lean"
    audit.write_text("""import InvocationEncoding

open InvocationEncoding
example (before after : List Bytes) (identity : Bytes) :
    insertAt (recordWithoutIdentity before after) (offset before) (token before after identity) =
      opening ++ fields (before ++ [identity] ++ after) ++ closing :=
  originalRecordBytes before after identity
""")
    rerun = check(work, [audit.name])
    assert rerun.returncode == 0, rerun.stdout + rerun.stderr

    misplaced = proof.replace("else if !after.isEmpty then identity ++ comma",
                               "else if !after.isEmpty then identity", 1)
    assert misplaced != proof
    mutant = work / "MissingSeparator.lean"
    mutant.write_text(misplaced)
    rejected = check(work, [mutant.name])
    assert rejected.returncode != 0 and "unsolved goals" in rejected.stdout, (
        rejected.stdout + rejected.stderr
    )

    out = {"format":"core038.endpoint152-invocation-byte-proof.v1",
           "source_sha256":sha256(source.encode()).hexdigest(),
           "extracted_method_sha256":sha256(method.encode()).hexdigest(),
           "model_sha256":sha256(proof.encode()).hexdigest(),
           "rust_source_guards":len(required), "lean_exit":compiled.returncode,
           "expected_theorem_type_audit_exit":rerun.returncode,
           "axiom_audit":compiled.stdout.strip().splitlines(),
           "rejected_control":"missing separator before a following field",
           "scope":"byte-list splice given the original ordered rendering of each quoted field"}
    print(json.dumps(out,indent=2))

if __name__ == "__main__":
    main()
