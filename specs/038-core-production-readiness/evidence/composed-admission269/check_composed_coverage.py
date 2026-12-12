"""Compare graph and numeric behavior of the composed admission variant."""

import json
from pathlib import Path
import subprocess
import sys

from run_variant_native import build, LAB, read, RESIDENT, ROOT

PUBLICATION = "97213fc578a9b44ce8aba8290439466103558598"
EVIDENCE = "specs/038-core-production-readiness/evidence/"


def get_index(evidence):
    raw = subprocess.check_output(["git", "-C", LAB / "git", "cat-file", "blob",
                                   f"{PUBLICATION}:{EVIDENCE}{evidence}/archive-index.json"], timeout=30)
    return json.loads(raw)["files"]


def graph_oracle():
    pins = get_index("admission-control-flow227")
    script = LAB / "admission227/graphs.py"
    assert build.binding(script) == pins["graphs.py"]
    code = script.read_text()
    imports = 'from stage import ROOT, LAB, VARIANT, PROFILE, describe\n\nsys.path.insert(0, str(LAB / "resident221"))\nimport build_libraries as build\n\nbuild.ROOT = ROOT'
    assert code.count(imports) == 1 and code.count('name = "probe-" + role') == 1
    code = code.replace(imports, 'from run_variant_native import ROOT, build\n\nVARIANT = ROOT / "source"\ndescribe = build.binding\nbuild.ROOT = ROOT')
    code = code.replace('name = "probe-" + role', 'name = role + "-admission"')
    path = ROOT / "graphs.py"
    path.write_text(code)
    subprocess.run([sys.executable, "-B", path], cwd=ROOT, timeout=220, check=True)
    result = read(ROOT / "native-graphs.json")
    assert result["cases"] == 512 and result["expected_orders"] == 25 and result["valid_cycle_witness_cases"] == 487
    return {"donor": pins["graphs.py"], "executed": build.binding(path), "matrix": result}


def numeric_matrix(staged):
    pins = get_index("admission-numeric-formats231")
    donor = LAB / "admission231"
    source = ROOT / "numeric_public.rs"
    source.write_bytes((donor / source.name).read_bytes())
    expected_record = donor / "numeric-public.json"
    assert build.binding(source) == pins[source.name] and build.binding(expected_record) == pins[expected_record.name]
    expected = read(expected_record)["baseline"]["products"]
    resident = read(RESIDENT / "endpoints.json")["arms"]["candidate"]
    libraries = {"baseline": resident["libraries"]["behavior_core"], "composed": staged["library"]}
    environment = build.env(ROOT / "native-target")
    results = {}
    for arm, library in libraries.items():
        path = Path(library["path"])
        assert build.binding(path) == {key: library[key] for key in ("bytes", "sha256")}
        binary = ROOT / (arm + "-numeric")
        argv = [build.TOOLS / "rustc", "--edition=2024", "-C", "opt-level=3", "-C", f"linker={build.LINKER}",
                "-L", f"dependency={path.parent}", "--extern", f"behavior_core={path}", source, "-o", binary]
        compiled = build.run_bounded(argv, ROOT, environment, ROOT / (arm + "-numeric-build.log"), timeout=120)
        assert compiled["exit"] == 0
        tested = build.run_bounded([binary], ROOT, environment, ROOT / (arm + "-numeric-run.log"), timeout=90)
        assert tested["exit"] == 0 and tested["log"] == expected
        results[arm] = {"compile": compiled, "run": tested, "executable": build.binding(binary), "library": library}
    assert results["baseline"]["executable"] != results["composed"]["executable"]
    lines = (ROOT / "composed-numeric-run.log").read_bytes().splitlines()
    assert lines[-1] == b"cases 271453 90 69660" and len(lines) == 271453 + 90 + 69660 + 1
    return {"decimal_short": 271453, "decimal_boundaries": 90, "rounding": 69660, "harness": pins[source.name], "results": results}


def main():
    composed = read(ROOT / "composition.json")
    staged = read(ROOT / "native-typing.json")
    assert staged["variant"] == read(ROOT / "admission-observations.json")["variant"] == composed
    build.ROOT = ROOT
    graphs = graph_oracle()
    print("The independent graph oracle and both native binaries agree on 512 complete graphs.", flush=True)
    numbers = numeric_matrix(staged)
    print("Both native binaries match the archived 341,203 numeric outcomes.", flush=True)
    (ROOT / "extended-coverage.json").write_text(json.dumps({"variant": composed, "graph": graphs,
                                                             "numeric": numbers}, indent=2) + "\n")


if __name__ == "__main__":
    main()
