"""Acquire exact whole admission after changing the 0.8 name walk and byte identifier grammar."""

import json
import os
import resource
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).absolute().parent
LAB = ROOT.parent
OWNER = "crate::admit::admit_wire"
SOURCE_PATH = "crates/behavior-core/src/semantic/types.rs"
COMMIT = "ae316a7ae4d1e1a6d19cdbce369498aabdff9095"
TREE = "1a7dc7a4c8f363c3a968e25473dadf36116c379c"
TRANSLATION_WALL_SECONDS = 720

sys.path.insert(0, str(LAB / "admission226"))
import acquire
import replay


def snapshot():
    assert acquire.git("rev-parse", "HEAD").decode().strip() == COMMIT
    assert acquire.git("write-tree").decode().strip() == TREE
    assert acquire.git("diff", "--cached", "--name-only").decode().splitlines() == json.loads((LAB / "integrated272/composition.json").read_bytes())["paths"]
    assert not acquire.git("diff", "--name-only")
    kept = ("Cargo.toml", "Cargo.lock", "rust-toolchain.toml", "crates/behavior-core",
            "crates/behavior-tools", "crates/behavior-protocol")
    names = acquire.git("ls-files", "-z", "--", *kept).decode().split("\0")
    denied = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}
    pins = {}
    for name in filter(None, names):
        path = Path(name)
        assert not path.is_absolute() and ".." not in path.parts and not denied.intersection(path.parts)
        pins[name] = replay.digest(acquire.WORKTREE / name)
    return pins


def acquisition_limits():
    for category, bound in ((resource.RLIMIT_AS, 8 * 1024**3), (resource.RLIMIT_CPU, 640),
                            (resource.RLIMIT_FSIZE, 384 * 1024**2), (resource.RLIMIT_CORE, 0)):
        resource.setrlimit(category, (bound, bound))


def translation_limits():
    for category, bound in ((resource.RLIMIT_AS, 8 * 1024**3), (resource.RLIMIT_CPU, 640),
                            (resource.RLIMIT_FSIZE, 16 * 1024**2), (resource.RLIMIT_CORE, 0)):
        resource.setrlimit(category, (bound, bound))


def await_native_tests():
    receipt = LAB / "integrated272/all-core-tests.json"
    deadline = time.monotonic() + 980
    while time.monotonic() < deadline:
        try:
            outcome = json.loads(receipt.read_bytes())
        except (FileNotFoundError, json.JSONDecodeError):
            time.sleep(4)
            continue
        assert outcome["receipt"]["exit"] == 0 and outcome["tree"] == TREE
        return
    raise TimeoutError("bounded wait for the namespace variant's native tests")


def main():
    await_native_tests()
    replay.free()
    previous = LAB / "integrated272"
    replay.ROOT = acquire.ROOT = ROOT
    acquire.WORKTREE = previous / "source"
    acquire.SOURCE, acquire.TREE = COMMIT, TREE
    acquire.limits = acquisition_limits
    replay.release_limits = translation_limits
    start = snapshot()
    acquire.save("source-before.json", {"parent_commit": COMMIT, "tree": TREE, "files": start})
    for name in ("charon-cache", "generated"):
        (ROOT / name).mkdir(mode=0o700)
    for name in ("analysis-cargo", "host-tools", "translator", "target"):
        subprocess.run(["cp", "-a", "--reflink=auto", previous / name, ROOT / name], check=True, timeout=90)
    env = json.loads((LAB / "admission257/analysis-environment.json").read_bytes())
    for key, name in (("CARGO_HOME", "analysis-cargo"), ("CARGO_TARGET_DIR", "target"),
                      ("CHARON_CACHE_DIR", "charon-cache"), ("TMPDIR", "tmp")):
        env[key] = str(ROOT / name)
    env["PATH"] = str(ROOT / "host-tools") + os.pathsep + env["PATH"].split(os.pathsep, 1)[1]
    compiler = replay.digest(ROOT / "translator")
    assert compiler == replay.digest(previous / "translator")
    replay.save("scope.json", {"source": {"parent_commit": COMMIT, "tree": TREE}, "start_from": OWNER,
                               "acquisition_wall_seconds": 600, "translation_wall_seconds": TRANSLATION_WALL_SECONDS,
                               "acquisition_file_bytes": 384 * 1024**2, "translation_address_bytes": 8 * 1024**3,
                               "max_owned_bytes": 3 * 1024**3, "root_floor_bytes": replay.FLOORS["/"],
                               "data_floor_bytes": replay.FLOORS["/data"], "translator": compiler})
    try:
        code = acquire.run(OWNER, "whole-acquisition", env)
        if code:
            return
        native = ROOT / "whole-acquisition.llbc"
        ir_pin = replay.digest(native)
        receipt = json.loads((ROOT / "whole-acquisition-receipt.json").read_bytes())
        assert receipt["input_tree"] == TREE and receipt["intermediate"] == ir_pin
        document = json.loads(native.read_bytes())
        assert not document["has_errors"]
        ir = document["translated"]
        options = ir["options"]
        assert options["start_from"] == [OWNER] and options["include"] == options["exclude"] == options["opaque"] == []
        assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
        roots = ["::".join(part["Ident"][0] for part in row["item_meta"]["name"] if "Ident" in part)
                 for row in ir["fun_decls"] if row and row["item_meta"]["started_from"]]
        assert roots == ["behavior_core::admit::admit_wire"]
        [file] = [row for row in ir["files"] if row and row["crate_name"] == "behavior_core"
                  and row["name"].get("Local") == SOURCE_PATH]
        assert file["contents"].encode() == (acquire.WORKTREE / SOURCE_PATH).read_bytes()
        label = "whole274"
        subprocess.run(["cp", "--reflink=auto", native, ROOT / (label + ".llbc")], check=True, timeout=30)
        destination = ROOT / "generated"
        code = replay.safe_cmd(label, ["/translator", *replay.OPTIONS, "-dest", "/output", f"/{label}.llbc"],
                               destination, TRANSLATION_WALL_SECONDS)
        assert ir_pin == replay.digest(native)
        replay.save("result.json", {"source": {"parent_commit": COMMIT, "tree": TREE}, "input": ir_pin, "exit": code,
                                    "products": {file.name: replay.digest(file) for file in sorted(destination.iterdir())}})
    finally:
        assert snapshot() == start
        replay.save("source-after.json", {"parent_commit": COMMIT, "tree": TREE, "unchanged": True})


if __name__ == "__main__":
    main()
