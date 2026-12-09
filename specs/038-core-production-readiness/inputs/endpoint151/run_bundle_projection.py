"""Compile and compare the two exact evidence validators in an isolated source probe."""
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
CORE = Path("/dev/shm/core038-replay144-retry")
RUSTC = "/nix/store/6w2dzfizkrgkjz3bgb9mm8y0fb4pmizq-rust-minimal-1.98.1/bin/rustc"
BWRAP = "/nix/store/dk88liwfgr1c3zgv1ic54kd01x58if5q-bubblewrap-0.13.1/bin/bwrap"
LINKER = "/nix/store/z4c6k0mrlkwl3s4w9ysxc8vq1wylm3ms-gcc-wrapper-15.3.0/bin/cc"
LIBS = {
    "behavior_core": (CORE / "libbehavior_core.rlib", "082d6e5bbdeb8c4c80b8d62362b01cd7c006e1f6c06152f68c7739ad94d9d743"),
    "serde": (DEPS / "libserde-181e2bbbfb2ab4e4.rlib", "2189b8953a122bd2a125dba467518b70a5e609a3d2e079de7565629abec1c7d3"),
    "serde_json": (DEPS / "libserde_json-30d4ecabb5419899.rlib", "fb6f536b4a53822d4954af91679c2b51f191ede452261acf6e3c0a8a995c013a"),
    "sha2": (DEPS / "libsha2-712c41dfb3dc9ff2.rlib", "593340698ed9b1b67dbb31b700379988d672debf6928bf4df68c56018b70dba5"),
}
CONTROLS = {
    "skip_identity_order": (
        '        ordered(\n            evidence.identities.as_deref().unwrap_or(&[]),\n'
        '            "read_facts.identities",\n            |a, b| (&a.entity, &a.id).cmp(&(&b.entity, &b.id)),\n        )?;\n',
        "",
    ),
    "skip_query_digest": ("if query.result_hash != expected {", "if false {"),
}

def digest(p):
    with p.open("rb") as f:
        data = f.read(32 * MIB + 1)
    assert len(data) <= 32 * MIB
    return sha256(data).hexdigest()

def limit():
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    for key, n in [(resource.RLIMIT_AS, 1536 * MIB), (resource.RLIMIT_CPU, 55),
                   (resource.RLIMIT_CORE, 0), (resource.RLIMIT_FSIZE, 16 * MIB)]:
        resource.setrlimit(key, (n, n))

def production_body(path):
    body = path.read_text()
    end = body.index("#[cfg(test)]\n#[allow(clippy::unwrap_used, clippy::expect_used)]\nmod tests")
    return body[:end]

def run(args, work):
    prefix = [BWRAP, "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
              "--dev", "/dev", "--proc", "/proc", "--ro-bind", "/nix/store", "/nix/store"]
    for folder in (CORE, DEPS):
        prefix += ["--ro-bind", str(folder), str(folder)]
    prefix += ["--bind", str(work), str(work), "--chdir", str(work),
               "--setenv", "TMPDIR", str(work), "--"]
    return subprocess.run(prefix + args, preexec_fn=limit, text=True, capture_output=True, timeout=60)

def main():
    parser = ArgumentParser(description=__doc__)
    for name in ("before", "after", "hashing", "package", "manifest", "finish", "activate"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    for path, digest_value in LIBS.values():
        assert digest(path) == digest_value
    assert digest(args.finish) == "e63752171783d89bc47142c0d02d700ca9755ef97c6112a94008c6907c1971f3"
    assert digest(args.activate) == "4dafe05216b7e08e7433dc7d5ff92d4bcbdffd29d0c7af538133ab1da443375f"
    work = HERE / "projection-probe"
    work.mkdir(exist_ok=True, mode=0o700)
    assert os.path.ismount("/dev/shm") and os.statvfs(work).f_bavail * os.statvfs(work).f_frsize >= 96 * MIB
    (work / "main.rs").write_bytes((HERE / "bundle_projection_probe.rs").read_bytes())
    (work / "before.rs").write_text(production_body(args.before))
    (work / "hashing.rs").write_bytes(args.hashing.read_bytes())
    (work / "package.json").write_bytes(args.package.read_bytes())
    (work / "manifest.json").write_bytes(args.manifest.read_bytes())
    (work / "finish.json").write_bytes(args.finish.read_bytes())
    (work / "activate.json").write_bytes(args.activate.read_bytes())
    source = production_body(args.after)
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
                        "-L", f"dependency={CORE}", str(work / "main.rs"), "-o", str(binary)]
        for name, (path, _) in LIBS.items():
            compile_args += ["--extern", f"{name}={path}"]
        compiled = run(compile_args, work)
        if compiled.returncode:
            raise RuntimeError(compiled.stderr)
        cmd = [str(binary), str(work / "package.json"), str(work / "manifest.json"), str(work / "finish.json"), str(work / "activate.json")]
        output = run(cmd if tag == "original" else cmd + ["--compare-only"], work)
        if tag == "original":
            assert output.returncode == 0, output.stderr
            result = json.loads(output.stdout)
        else:
            assert output.returncode == 101 and "evidence projection differs" in output.stderr, output.stderr
            controls[tag] = "caught by comparison"
    result["controls"] = controls
    result["format"] = "core038.endpoint151-bundle-projection-probe.v1"
    result["bindings"] = {name: digest(getattr(args,name)) for name in (
        "before", "after", "hashing", "package", "manifest", "finish", "activate"
    )}
    result["compiled_core_reused"] = LIBS["behavior_core"][1]
    result["scope"] = "actual source for evidence checking and projection with the pinned compatible Core library"
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
