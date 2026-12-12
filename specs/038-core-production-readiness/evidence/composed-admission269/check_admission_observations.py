"""Compare complete admission observations across the composed admission change."""

import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).absolute().parent
LAB = ROOT.parent
RESIDENT = LAB / "admission258"
PUBLICATION = "2127399e4ff6c600a8f367e5dabab52f85eb3e7e"
ARCHIVE = "specs/038-core-production-readiness/evidence/admission-numeric-formats231/archive-index.json"

sys.path.insert(0, str(RESIDENT))
import build_libraries as build


def read(path):
    return json.loads(path.read_bytes())


def main():
    index = json.loads(subprocess.check_output(["git", "-C", LAB / "git", "cat-file", "blob",
                                                f"{PUBLICATION}:{ARCHIVE}"], timeout=30))["files"]
    frozen = ("admission_probe082_main.rs", "admission_probe082.rs", "corpus.json")
    for name in frozen:
        original = LAB / "admission231" / name
        assert build.binding(original) == index[name]
        shutil.copyfile(original, ROOT / name)
    inputs = ROOT / "corpus.json"
    assert len(read(inputs)) == 202

    source = read(ROOT / "composition.json")
    staged = read(ROOT / "native-typing.json")
    assert staged["variant"] == source
    native = read(RESIDENT / "libraries.json")["candidate"]
    assert native["commit"] == source["base"] and native["result"]["exit"] == 0
    base = read(RESIDENT / "endpoints.json")["arms"]["candidate"]
    assert base["tree"] == native["tree"]
    artifacts = [json.loads(line) for line in (ROOT / "native-build.log").read_text().splitlines() if line.startswith("{")]
    [serde] = [Path(name) for row in artifacts if row.get("reason") == "compiler-artifact"
               and row["target"]["name"] == "serde_json" for name in row["filenames"] if name.endswith(".rlib")]
    build.ROOT = ROOT
    environment = build.env(ROOT / "native-target")
    results = {}
    for arm, core, json_lib in (("baseline", base["libraries"]["behavior_core"], base["libraries"]["serde_json"]),
                               ("variant", staged["library"], {"path": str(serde), **build.binding(serde)})):
        for library in (core, json_lib):
            assert build.binding(Path(library["path"])) == {key: library[key] for key in ("bytes", "sha256")}
        assert Path(core["path"]).parent == Path(json_lib["path"]).parent
        binary = ROOT / (arm + "-admission")
        args = [build.TOOLS / "rustc", "--edition=2024", "-C", "opt-level=3", "-C", f"linker={build.LINKER}",
                "-L", f"dependency={Path(core['path']).parent}", "--extern", f"behavior_core={core['path']}",
                "--extern", f"serde_json={json_lib['path']}", ROOT / frozen[0], "-o", binary]
        compilation = build.run_bounded(args, ROOT, environment, ROOT / (arm + "-admission-build.log"), timeout=120)
        assert compilation["exit"] == 0, compilation
        run = build.run_bounded([binary, inputs], ROOT, environment, ROOT / (arm + "-admission-run.log"), timeout=90)
        assert run["exit"] == 0, run
        results[arm] = {"compile": compilation, "run": run, "executable": build.binding(binary), "core": core}
    assert results["baseline"]["executable"] != results["variant"]["executable"]
    before = (ROOT / "baseline-admission-run.log").read_bytes()
    after = (ROOT / "variant-admission-run.log").read_bytes()
    assert before == after
    assert len(before.splitlines()) == 202
    (ROOT / "admission-observations.json").write_text(json.dumps({"variant": source, "scenarios": 202,
        "baseline": {"commit": native["commit"], "tree": native["tree"]}, "fixture_publication": PUBLICATION,
        "inputs": {name: index[name] for name in frozen}, "arms": results}, indent=2) + "\n")
    print("The two distinct binaries returned identical complete admission records for all 202 cases.")


if __name__ == "__main__":
    main()
