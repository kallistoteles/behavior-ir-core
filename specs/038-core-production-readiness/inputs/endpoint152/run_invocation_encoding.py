"""Compile the old and new exact invocation encoding methods with pinned serde."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import subprocess

HERE = Path(__file__).absolute().parent
MIB = 1024**2
DEPS = Path("/var/tmp/behavior-ir-core036-v2/w039/target/release/deps")
RUSTC = "/nix/store/6w2dzfizkrgkjz3bgb9mm8y0fb4pmizq-rust-minimal-1.98.1/bin/rustc"
BWRAP = "/nix/store/dk88liwfgr1c3zgv1ic54kd01x58if5q-bubblewrap-0.13.1/bin/bwrap"
LINKER = "/nix/store/z4c6k0mrlkwl3s4w9ysxc8vq1wylm3ms-gcc-wrapper-15.3.0/bin/cc"
LIBS = {
    "serde": ("libserde-181e2bbbfb2ab4e4.rlib", "2189b8953a122bd2a125dba467518b70a5e609a3d2e079de7565629abec1c7d3"),
    "serde_json": ("libserde_json-30d4ecabb5419899.rlib", "fb6f536b4a53822d4954af91679c2b51f191ede452261acf6e3c0a8a995c013a"),
    "sha2": ("libsha2-712c41dfb3dc9ff2.rlib", "593340698ed9b1b67dbb31b700379988d672debf6928bf4df68c56018b70dba5"),
    "thiserror": ("libthiserror-95163b2631cd35c7.rlib", "927bda4798f3db17bea8876e850c15b68e0288ce525c57156a7a4516134afc83"),
}
CONTROLS = {
    "misplaced_identity": ("text.insert_str(identity_offset, &identity_field);",
                           "text.insert_str(1, &identity_field);"),
    "incorrect_inner_bytes": ("text.push_str(inner_text);", 'text.push_str("null");'),
    "stale_after_metadata": ("let mut result = finish_record(record.json)?;",
                             "let mut result = finish_record(record.json)?; result.evaluated_text = record.evaluated_text;"),
}

def digest(p):
    with p.open("rb") as f:
        data = f.read(32 * MIB + 1)
    assert len(data) <= 32 * MIB
    return sha256(data).hexdigest()

def exported_source(path):
    body = path.read_text()
    def section(start, stop):
        at = body.index(start)
        return body[at:body.index(stop, at+len(start))]
    structure = section("pub struct InvocationRecord", "impl InvocationRecord")
    getters = section("    pub fn as_json(&self) -> &Json {\n        &self.json\n    }\n    pub fn to_json_string", "    pub fn outcome_kind")
    methods = section("fn finish_record(", "/// Checks document and statically")
    metadata = section("pub fn with_intent_metadata(", "/// Shared transport boundary")
    error = section('#[derive(Debug, thiserror::Error)]\npub enum TransportError', '#[derive(Debug, Clone)]\npub struct RequestedInvocation')
    derive = '#[derive(Clone)]\n' if 'impl std::fmt::Debug' in structure else '#[derive(Debug, Clone)]\n'
    return ('use serde_json::{Value as Json, json};\n' + error + derive + structure
            + 'impl InvocationRecord {\n'+getters+'}\n'+methods+metadata).replace(
                "\nfn finish_evaluated_record(", "\npub(super) fn finish_evaluated_record(", 1)

def limit():
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    for key, n in [(resource.RLIMIT_AS, 1536 * MIB), (resource.RLIMIT_CPU, 55),
                   (resource.RLIMIT_CORE, 0), (resource.RLIMIT_FSIZE, 16 * MIB)]:
        resource.setrlimit(key, (n, n))

def run(args, work):
    prefix = [BWRAP, "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
              "--dev", "/dev", "--proc", "/proc", "--ro-bind", "/nix/store", "/nix/store",
              "--ro-bind", str(DEPS), str(DEPS), "--bind", str(work), str(work),
              "--chdir", str(work), "--setenv", "TMPDIR", str(work), "--"]
    return subprocess.run(prefix + args, preexec_fn=limit, text=True, capture_output=True, timeout=60)

def main():
    parser = ArgumentParser(description=__doc__)
    for name in ("before", "after", "canonical", "finish", "activate"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    for path, digest_value in LIBS.values():
        assert digest(DEPS / path) == digest_value
    assert digest(args.finish) == "e63752171783d89bc47142c0d02d700ca9755ef97c6112a94008c6907c1971f3"
    assert digest(args.activate) == "4dafe05216b7e08e7433dc7d5ff92d4bcbdffd29d0c7af538133ab1da443375f"
    assert digest(args.canonical) == "6cd69b54c554c89e155cd4adcd9959832ab4b3a9d211a4b2c0ceeb1aba3fa8e3"
    work = HERE / "encoding-probe"
    work.mkdir(exist_ok=True, mode=0o700)
    assert os.path.ismount("/dev/shm") and os.statvfs(work).f_bavail * os.statvfs(work).f_frsize >= 96 * MIB
    (work / "main.rs").write_bytes((HERE / "invocation_encoding_probe.rs").read_bytes())
    original = exported_source(args.before)
    (work / "before.rs").write_text(original)
    (work / "canonical.rs").write_bytes(args.canonical.read_bytes())
    (work / "finish.json").write_bytes(args.finish.read_bytes())
    (work / "activate.json").write_bytes(args.activate.read_bytes())
    source = exported_source(args.after)
    result = {}
    controls = {}
    for tag in ("original", *CONTROLS):
        body = source
        if tag in CONTROLS:
            old, new = CONTROLS[tag]
            assert body.count(old) == 1
            body = body.replace(old, new)
        (work / "after.rs").write_text(body)
        binary = work / tag
        compile_args = [RUSTC, "--edition=2024", "-Awarnings", "-Copt-level=3",
                        "-Ccodegen-units=8", f"-Clinker={LINKER}", "-L", f"dependency={DEPS}",
                        str(work / "main.rs"), "-o", str(binary)]
        for name, (path, _) in LIBS.items():
            compile_args += ["--extern", f"{name}={DEPS / path}"]
        compiled = run(compile_args, work)
        if compiled.returncode:
            raise RuntimeError(compiled.stderr)
        cmd = [str(binary), str(work / "finish.json"), str(work / "activate.json")]
        output = run(cmd if tag == "original" else cmd + ["--compare-only"], work)
        if tag == "original":
            assert output.returncode == 0, output.stderr[:500]
            result = json.loads(output.stdout)
        else:
            assert output.returncode == 101 and "bytes differ" in output.stderr[:500], output.stderr[:300]
            controls[tag] = "caught by comparison"
    result["controls"] = controls
    result["format"] = "core038.endpoint152-invocation-encoding-probe.v1"
    result["bindings"] = {name: digest(getattr(args,name)) for name in (
        "before", "after", "canonical", "finish", "activate"
    )}
    result["extracted_methods"] = {"before": sha256(original.encode()).hexdigest(),
                                   "after": sha256(source.encode()).hexdigest()}
    result["scope"] = "native extracted methods with pinned dependencies; excludes engine execution and persistence"
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
