"""Run the archived public typing and derived-trait matrices on the composed source variant."""

import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).absolute().parent
LAB = ROOT.parent
RESIDENT = LAB / "admission258"
PUBLICATION = "2127399e4ff6c600a8f367e5dabab52f85eb3e7e"
EVIDENCE = "specs/038-core-production-readiness/evidence/operator-families-and-traits244/"

sys.path.insert(0, str(RESIDENT))
import build_libraries as build


def read(path):
    return json.loads(path.read_bytes())


def main():
    index = json.loads(subprocess.check_output(["git", "-C", LAB / "git", "cat-file", "blob",
                                                f"{PUBLICATION}:{EVIDENCE}archive-index.json"], timeout=30))["files"]
    variant = read(ROOT / "composition.json")
    runtime_worktree = ROOT / "source"
    def git(*args):
        return subprocess.check_output(["git", "-C", runtime_worktree, *args], timeout=30)
    assert git("rev-parse", "HEAD").decode().strip() == variant["base"]
    assert git("write-tree").decode().strip() == variant["tree"]
    assert git("diff", "--cached", "--name-only").decode().splitlines() == variant["paths"]
    assert not git("diff", "--name-only")
    build.ROOT = ROOT
    target_dir = ROOT / "native-target"
    for old, new in ((LAB / "integrated267/cargo", ROOT / "cargo"), (LAB / "integrated267/native-target", target_dir)):
        subprocess.run(["cp", "-a", "--reflink=auto", old, new], check=True, timeout=60)
    env = build.env(target_dir)
    argv = [build.TOOLS / "cargo", "build", "--release", "--offline", "--locked", "--jobs", "2", "-p",
            "behavior-core", "--message-format=json"]
    native = build.run_bounded(argv, runtime_worktree, env, ROOT / "native-build.log", timeout=720)
    assert native["exit"] == 0, native
    artifacts = [json.loads(line) for line in (ROOT / "native-build.log").read_text().splitlines() if line.startswith("{")]
    [core] = [Path(name) for row in artifacts if row.get("reason") == "compiler-artifact"
              and row["target"]["name"] == "behavior_core" for name in row["filenames"] if name.endswith(".rlib")]
    assert core.parent == target_dir / "release"
    core = core.parent / "deps" / next(path.name for path in (core.parent / "deps").glob("libbehavior_core-*.rlib")
                                       if build.binding(path) == build.binding(core))
    reference = {"path": str(core), **build.binding(core)}
    independent = read(LAB / "integrated266/native-typing.json")
    assert independent["source"]["commit"] == variant["base"]
    assert independent["library"]["sha256"] != reference["sha256"]
    results = {}
    for label, src, record in (("typing", "typing_matrix.rs", "typing-matrix-result.json"),
                                ("traits", "traits/trait_matrix.rs", "traits/trait-matrix-result.json")):
        published = LAB / "admission244"
        assert build.binding(published / src) == index[src]
        assert build.binding(published / record) == index[record]
        expected = read(published / record)
        assert expected["source"] == index[src]
        target = ROOT / Path(src).name
        shutil.copyfile(published / src, target)
        binary = ROOT / (label + "-matrix")
        argv = [build.TOOLS / "rustc", "--edition=2024", "-C", "opt-level=3", "-C", f"linker={build.LINKER}",
                "-L", f"dependency={core.parent}", "--extern", f"behavior_core={core}", target, "-o", binary]
        compiled = build.run_bounded(argv, ROOT, env, ROOT / (label + "-build.log"), timeout=120)
        assert compiled["exit"] == 0, compiled
        run = build.run_bounded([binary], ROOT, env, ROOT / (label + "-run.log"), timeout=30)
        assert run["exit"] == 0, run
        control = expected["arms"]["candidate"]
        assert run["log"] == control["run"]["log"] == independent["matrices"][label]["run"]["log"]
        assert build.binding(binary) != control["binary"]
        counts = {key: value for key, value in expected.items() if isinstance(value, int)}
        results[label] = {"counts": counts, "harness": index[src], "build": compiled, "run": run,
                          "binary": build.binding(binary), "baseline": index[record]}
        print(label, counts, "matched the published output", flush=True)
    assert git("write-tree").decode().strip() == variant["tree"] and not git("diff", "--name-only")
    (ROOT / "native-typing.json").write_text(json.dumps({"variant": variant, "library": reference, "native_build": native,
                                                         "reference_publication": PUBLICATION, "matrices": results},
                                                        indent=2) + "\n")


if __name__ == "__main__":
    main()
