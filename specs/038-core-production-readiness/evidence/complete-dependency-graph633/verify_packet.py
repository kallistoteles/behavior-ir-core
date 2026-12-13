"""Verify the graph outcome correspondence and the independent exhaustive native matrix."""

import hashlib
import io
import json
import re
from pathlib import Path
import tarfile

from check_graph_matrix import check as verify_graph_matrix

FORMAT = "core038.complete-dependency-graph633.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage633.tar.xz.part{slot:02d}"
        piece = (folder / item["name"]).read_bytes()
        assert 0 < len(piece) <= 45000 and binding(piece) == item["binding"]
        pieces.append(piece)
    archive = b"".join(pieces)
    assert binding(archive) == index["archive"] and len(archive) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:xz") as tar:
        for member in tar:
            path = Path(member.name)
            assert not path.is_absolute() and ".." not in path.parts and not DENIED.intersection(path.parts)
            assert member.isfile() and member.name not in files and member.size <= (32 if member.name == "native/graph-observed.jsonl" else 24) * 1024**2
            files[member.name] = data = tar.extractfile(member).read()
            assert binding(data) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files



def verify(folder):
    files = load_bytes(folder)

    def load(name):
        return json.loads(files[name])

    def git_blob(data):
        return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()

    def check_run(directory, name, exit_code, marker=b""):
        receipt = load(f"{directory}/{name}.json")
        log = files[f"{directory}/{name}.log"]
        assert receipt["exit"] == exit_code and receipt["log"] == binding(log) and marker in log
        return receipt

    previous = load("previous/remote-readback.json")
    assert previous["commit"] == "41d6bddb85dd9a29d9b358c87f08f9262282a1d2" and previous["byte_equal_files"] == 7
    previous_files = load("previous/publication/archive-index.json")["files"]
    trial = load("subject/trial.json")
    stored = load("subject/result.json")
    assert stored["trial"] == trial and stored["exit"] == 0
    assert trial["tree"] == "b5aad2564a6825696806a0593fcfb8cc2a488465"
    assert trial["commit"] == "31e10ffa3a52dc1fbb8fda617f7ce80afe5e2273"
    assert trial["base_files_verified"] == 1683
    for path, digest in trial["exact_sources"].items():
        data = files["subject/source/" + path]
        assert digest == {"blob": git_blob(data), "binding": binding(data)}
        if "graph.rs" not in path:
            assert digest["binding"] == previous_files["subject/source/" + path]
    scope = load("subject/scope.json")
    assert scope["trial"] == trial and scope["start_from"] == ["crate::admit::graph::evaluation_order"]
    acquisition = load("subject/GraphRebind632-receipt.json")
    assert acquisition["exit"] == 0 and acquisition["input_tree"] == trial["tree"]
    assert acquisition["intermediate"] == stored["ir"]
    translation = load("subject/DirectGraph632-receipt.json")
    assert translation["exit"] == 0 and translation["stdout"] == binding(files["subject/DirectGraph632.stdout"])
    original = load("original/result.json")
    compared = load("subject/comparison.json")
    assert original["exit"] == 0 and original["trial"]["graph"] == trial["graph"]
    assert compared["prior"] == original["trial"] and compared["trial"] == trial
    metadata = re.compile(r"(?m)^([ \t]*)Source: '[^'\n]+'(?:, lines [0-9:-]+)?[ \t]*(-/)?$")

    def normalize(raw, label):
        return metadata.sub(lambda match: match[1] + "Source metadata" + (" " + match[2] if match[2] else ""),
                            raw.decode().replace(label, "GraphExtraction"))

    components = ("TypesExternal_Template.lean", "Types.lean", "FunsExternal_Template.lean", "Funs.lean")
    assert set(compared["components"]) == set(components)
    for component in components:
        left = files[f"original/generated/{component}"]
        right = files[f"subject/generated/{component}"]
        actual = compared["components"][component]
        assert actual["prior"] == binding(left) == original["products"][component]
        assert actual["current"] == binding(right) == stored["products"][component]
        old = normalize(left, "DirectCycle521")
        new = normalize(right, "DirectGraph632")
        assert old == new and actual["equal"]
        assert actual["prior_normalized"] == actual["current_normalized"] == binding(new.encode())
    assert compared["diff"] == binding(files["subject/generated.diff"]) == binding(b"")

    bound = load("binding.json")
    emitted = files["subject/generated/Funs.lean"]
    mount = files["original/NativeGraphAlongsideRegistry.lean"]
    assert bound["trial"] == trial and bound["emitted"] == binding(emitted) and bound["previous_mount"] == binding(mount)
    assert len(bound["matched"]) == 23 and "admit.graph.find_cycles" in bound["matched"]
    for symbol, digest in bound["matched"].items():
        pattern = r"^def " + re.escape(symbol) + r"\n[\s\S]*?(?=\n\n(?:/--|end behavior_core))"
        definitions = [re.findall(pattern, block.decode(), re.MULTILINE) for block in (emitted, mount)]
        assert definitions[0] == definitions[1] and len(definitions[0]) == 1
        assert binding(definitions[0][0].encode()) == digest

    diagnostic_binding = load("diagnostics/direct-binding.json")
    assert diagnostic_binding["emitted"] == bound["emitted"]
    for module in ("DirectCycleGenerated", "NativeCyclicSourceReport"):
        assert check_run("diagnostics/logs", module, 0)["source"] == binding(files[f"diagnostics/project/{module}.lean"])
    check_run("diagnostics/logs", "cycle-report-replay-fresh-kernel", 0, b"Fresh default kernel accepted 8 roots")
    check_run("diagnostics/logs", "cycle-report-replay-substituted-proof", 1,
              b"declaration type mismatch, 'NativeCyclicSourceReport.exactRefusal'")
    assert check_run("model/logs", "DependencySearchCompleteness", 0)["source"] == binding(
        files["model/project/DependencySearchCompleteness.lean"])
    roots = load("proof/axioms.json")
    assert set(roots) == {
        "DependencySearchCompleteness.exhaustedCannotReturn", "IncompleteSearchControl.cannotSkipNeighbor",
        "NativeCycleCoverage.processed", "NativeCycleCoverageExpansion.exactExpansion",
        "NativeCycleCompleteness.exactSearch", "NativeCycleCompleteness.exactPath", "NativeCycleGateComplete.exactGate",
        "NativeDependencyRanking.ranks", "NativeScheduleUniqueness.unique", "NativeGraphOutcome.exact",
    }
    axioms = set().union(*map(set, roots.values()))
    assert "sorryAx" not in axioms and not any(name.startswith("admit.graph.find_cycles") for name in axioms)
    assert "admit.graph.path_back_to" not in axioms
    modules = ("NativeCycleCoverage", "NativeCycleCoverageExpansion", "NativeCycleCompleteness",
               "NativeCycleGateComplete", "NativeDependencyRanking", "NativeGraphOutcome", "NativeScheduleUniqueness",
               "IncompleteSearchControl", "CompleteGraphChecks")
    for module in modules:
        assert check_run("proof/logs", module, 0)["source"] == binding(files[f"proof/project/{module}.lean"])
    check_run("proof/logs", "complete-graph-fresh-replay", 0, b"Fresh default kernel accepted 10 roots")
    check_run("proof/logs", "complete-graph-invalid-proof", 1, b"declaration type mismatch, 'NativeGraphOutcome.exact'")
    actual = {line.removeprefix("Declared axiom in closure ") for line in
              files["proof/logs/complete-graph-fresh-replay.log"].decode().splitlines()
              if line.startswith("Declared axiom in closure ")}
    assert actual == axioms

    matrix = files["native/graph-observed.jsonl"]
    result = load("native/fresh-graph-result.json")
    native = load("native/original-native-result.json")
    assert result["subject"] == native["subject"] and result["subject"]["tree"] == trial["tree"]
    assert result["observation"] == result["baseline"] == native["graph_run"]["log"] == binding(matrix)
    assert result["probe"] == native["graph_binary"] and result["exit"] == 0
    assert result["stderr"] == binding(files["native/graph-stderr.log"]) == binding(b"")
    assert result["graphs"] == native["graphs"] == 65536
    assert (folder / "check_graph_matrix.py").read_bytes() == files["native/check_graph_matrix.py"]
    independent = verify_graph_matrix(matrix)
    assert independent == load("native/independent-graph-result.json")
    assert independent["graphs"] == 65536 and independent["acyclic"] == 543 and independent["diagnostics"] == 147441
    print("Verified 10 fresh graph roots, 8 replayed diagnostic roots, 65,536 graphs and 147,441 exact cycle diagnostics.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
