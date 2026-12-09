"""Probe the frozen competing-writer case using the retained Stage 145 build."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import subprocess

HERE = Path(__file__).absolute().parent
BASE = Path("/dev/shm/core038-endpoint145-build")
CORE = Path("/dev/shm/core038-replay144-retry")
DEPS = Path("/var/tmp/behavior-ir-core036-v2/w039/target/release/deps")
OUTPUT_MOUNT = "/var/tmp/behavior-ir-core036-v2/w039/tmp"
BWRAP = "/nix/store/dk88liwfgr1c3zgv1ic54kd01x58if5q-bubblewrap-0.13.1/bin/bwrap"
MIB = 1024**2
FORBIDDEN = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json"}

def read(path, limit=32*MIB):
    assert not FORBIDDEN.intersection(path.parts)
    with path.open("rb") as stream:
        data = stream.read(limit+1)
    assert len(data) <= limit
    return data

def verify(data, expected):
    assert len(data) == expected["bytes"] and sha256(data).hexdigest() == expected["sha256"]

def limit():
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    for key, n in [(resource.RLIMIT_AS, 1536 * MIB), (resource.RLIMIT_CPU, 100),
                   (resource.RLIMIT_CORE, 0), (resource.RLIMIT_FSIZE, 16 * MIB)]:
        resource.setrlimit(key, (n, n))

def sandbox(work, argv, products=None):
    prefix = [BWRAP, "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
              "--dev", "/dev", "--proc", "/proc", "--ro-bind", "/nix/store", "/nix/store"]
    for folder in (CORE, DEPS, BASE):
        prefix += ["--ro-bind", str(folder), str(folder)]
    prefix += ["--bind", str(work), str(work), "--chdir", str(work),
               "--setenv", "TMPDIR", str(work), "--setenv", "TZ", "UTC"]
    if products is not None:
        prefix += ["--bind", str(products), OUTPUT_MOUNT]
    return subprocess.run(prefix + ["--"] + argv, preexec_fn=limit, text=True,
                          capture_output=True, timeout=115)

def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--without-delivery-controls", action="store_true")
    args = parser.parse_args()
    receipt_raw = read(BASE / "result.json", limit=MIB)
    receipt = json.loads(receipt_raw)
    assert receipt["status"] == "passed"
    compile_ref = receipt["commands"]["build-candidate_endpoint079"]["argv"]
    exact_command = compile_ref[compile_ref.index("--") + 1:]
    work = HERE / ("competing-probe" if args.without_delivery_controls else "competing-probe-delivery")
    work.mkdir(mode=0o700)
    assert os.path.ismount("/dev/shm") and os.statvfs(work).f_bavail * os.statvfs(work).f_frsize >= 96 * MIB
    for name in ("observation.rs", "capture.rs", "ld8.rs", "main.rs"):
        content = read(BASE / "src" / name, limit=MIB)
        old = [row for key,row in receipt["inputs"].items() if key.endswith("/src/" + name)]
        assert len(old) == 1
        verify(content, old[0])
        if name == "main.rs":
            text = content.decode()
            assert text.count("mod ld8;") == 1
            text = text.replace("mod ld8;", "mod ld8;\nmod competing;")
            needle = 'Some("restart")if args.len()==3=>restart(Path::new(&args[2])),'
            assert text.count(needle) == 1
            text = text.replace(needle, needle
                + 'Some("compete")if args.len()==3=>competing::run_competing(Path::new(&args[2])),'
                + 'Some("reconcile-competing")if args.len()==3=>competing::reconcile_competing(Path::new(&args[2])),')
            content = text.encode()
        (work / name).write_bytes(content)
    source_name = "competing-initial.rs" if args.without_delivery_controls else "competing.rs"
    case_source = read(HERE / source_name, limit=MIB)
    (work / "competing.rs").write_bytes(case_source)

    checked_libraries = {}
    paths = [name.split("=",1)[1] for prev,name in zip(exact_command,exact_command[1:]) if prev=="--extern"]
    paths += [receipt["artifacts"][name]["path"] for name in ("behavior_core", "behavior_verify")]
    for lib in sorted(set(paths)):
        assert lib.startswith((str(BASE)+"/",str(CORE)+"/",str(DEPS)+"/"))
        saved = receipt["bindings"][lib]
        verify(read(Path(lib)), saved)
        checked_libraries[Path(lib).name] = saved["sha256"]
    assert f"{BASE}/src/main.rs" in exact_command and f"{BASE}/endpoint" in exact_command
    output = work / "competing"
    cmd = [str(work / "main.rs") if v == f"{BASE}/src/main.rs"
           else str(output) if v == f"{BASE}/endpoint"
           else "-Cmetadata=competing152" if v.startswith("-Cmetadata=")
           else v for v in exact_command]
    built = sandbox(work, cmd)
    assert built.returncode == 0, built.stderr[:2000]
    products = work / "products"
    products.mkdir(mode=0o700)
    case = "competing152"
    for phase in ("compete", "reconcile-competing"):
        probe = sandbox(work, [str(output), phase, f"{OUTPUT_MOUNT}/{case}"], products=products)
        assert probe.returncode == 0, probe.stderr[:2000]
    result = {"format":"core038.endpoint152-competing-writer-probe.v1",
              "binary_sha256":sha256(read(output)).hexdigest(),
              "build_receipt_sha256":sha256(receipt_raw).hexdigest(),
              "case_source_sha256":sha256(case_source).hexdigest(),
              "libraries":checked_libraries, "storage": "isolated tmpfs",
              "exact_source_release": "Stage 145 retained library cohort",
              "root_owned_scope_used": False, "frozen_filesystem_qualified": False}
    for local in ("compete-result.json", "compete-restart.json", "restart-result.json"):
        result[local] = json.loads(read(products / case / local, limit=MIB))
    print(json.dumps(result,indent=2))

if __name__ == "__main__":
    main()
