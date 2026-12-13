"""Verify the joined declaration and graph correspondence."""

import hashlib
import io
import json
import re
from pathlib import Path
import tarfile

FORMAT = "core038.joined-admission-graph634.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage634.tar.xz.part{slot:02d}"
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
            assert member.isfile() and member.name not in files and member.size <= 24 * 1024**2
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
    assert previous["commit"] == "20b9eedfa19ab967672a576500ebcbbda73ee553" and previous["byte_equal_files"] == 10
    previous_files = load("previous/publication/archive-index.json")["files"]
    subject = load("subject/subject.json")
    trial = load("subject/trial.json")
    scope = load("subject/scope.json")
    emitted = load("subject/result.json")
    assert scope["trial"] == emitted["trial"] == subject and emitted["exit"] == 0
    assert trial["tree"] == subject["tree"] == "b5aad2564a6825696806a0593fcfb8cc2a488465"
    assert trial["commit"] == subject["commit"] == "31e10ffa3a52dc1fbb8fda617f7ce80afe5e2273"
    assert subject["base_files_verified"] == trial["base_files_verified"] == 1683
    assert scope["start_from"] == ["crate::admit::admit_wire", "crate::admit::resolve::declarations",
                                    "crate::admit::graph::evaluation_order"]
    assert not {"crate::admit::graph::evaluation_order", "crate::wire::WExpr"}.intersection(scope["opaque"])
    assert set(trial["exact_sources"]) <= scope["exact_sources"].keys()
    for path, digest in scope["exact_sources"].items():
        data = files["subject/source/" + path]
        assert digest == {"blob": git_blob(data), "binding": binding(data)}
        if path in trial["exact_sources"]:
            assert digest == trial["exact_sources"][path]
            assert digest["binding"] == previous_files["subject/source/" + path]
    acquisition = load("subject/JoinedGraph634-receipt.json")
    assert acquisition["exit"] == 0 and acquisition["input_tree"] == subject["tree"]
    assert acquisition["intermediate"] == emitted["ir"]
    translation = load("subject/DirectJoinedGraph634-receipt.json")
    assert translation["exit"] == 0 and translation["stdout"] == binding(files["subject/DirectJoinedGraph634.stdout"])
    mount = load("proof/mount.json")
    for stage in ("TypesExternal", "Types", "FunsExternal", "Funs"):
        name = stage + ("_Template" if stage.endswith("External") else "") + ".lean"
        assert mount[stage]["original"] == emitted["products"][name] == binding(files[f"subject/generated/{name}"])
        verified = check_run("proof/logs", f"{stage}-escaped-diagnostic", 0)
        assert mount[stage]["mounted"] == verified["source"]
        assert verified["source"] == binding(files[f"proof/project/DirectJoinedGraph634/{stage}.lean"])
    assert binding(files["prior/graph/Funs.lean"]) == previous_files["subject/generated/Funs.lean"]
    assert b"def admit.graph.evaluation_order\n" in files["subject/generated/Funs.lean"]
    assert b"structure wire.WExpr where" in files["subject/generated/Types.lean"] or b"inductive wire.WExpr" in files["subject/generated/Types.lean"]

    def definitions(raw):
        return {key: body for key, body in re.findall(
            r"^(?:def|theorem) ([\w.]+)\n([\s\S]*?)(?=\n\n(?:/--|end behavior_core|@\[))", raw.decode(), re.M)}

    combined = definitions(files["subject/generated/Funs.lean"])
    compared = load("subject/body-comparison.json")
    assert compared["trial"] == subject
    for label, amount in (("declarations", 85), ("graph", 30)):
        prior = definitions(files[f"prior/{label}/Funs.lean"])
        if label == "graph":
            selected = {key for key in prior if key.startswith("admit.graph.")}
        else:
            selected = {key for key in prior if key == "admit.admit_wire" or key.startswith(
                ("admit.resolve.", "admit.validate_wire_profile"))}
        assert set(compared[label]) == selected and len(selected) == amount
        for key in selected:
            assert compared[label][key] == "equal" and prior[key] == combined[key]

    built = load("proof/proof-mount.json")
    assert built["roots"] == ["ResidentWireLayout", "NativeScheduleUniqueness", "NativeGraphOutcome"]
    assert len(built["modules"]) == 69
    for name, description in built["modules"].items():
        source = files[f"proof/project/{name}.lean"]
        assert check_run("proof/logs", name, 0)["source"] == description["mounted"] == binding(source)
    for name in ("WireLoopMonotonicity", "JoinedAdmissionGraph", "JoinedAdmissionChecks"):
        assert check_run("proof/logs", name, 0)["source"] == binding(files[f"proof/project/{name}.lean"])
    roots = load("proof/axioms.json")
    assert set(roots) == {
        "ResidentWireLayout.exactPublic", "NativeGraphOutcome.exact", "NativeScheduleUniqueness.unique",
        "JoinedAdmissionGraph.actualGraph", "JoinedAdmissionGraph.exactAtInput", "JoinedAdmissionGraph.withBoundedDeclarations",
        "JoinedAdmissionGraph.graphRoom", "JoinedAdmissionGraph.exact",
    }
    axioms = set().union(*map(set, roots.values()))
    assert not {"sorryAx", "admit.graph.evaluation_order", "admit.resolve.declarations", "wire.WExpr"}.intersection(axioms)
    check_run("proof/logs", "joined-admission-fresh-replay", 0, b"Fresh default kernel accepted 8 roots")
    check_run("proof/logs", "joined-admission-invalid-proof", 1, b"declaration type mismatch, 'JoinedAdmissionGraph.exact'")
    actual = {line.removeprefix("Declared axiom in closure ") for line in
              files["proof/logs/joined-admission-fresh-replay.log"].decode().splitlines()
              if line.startswith("Declared axiom in closure ")}
    assert actual == axioms
    print("Verified 115 matching definitions, 69 rebuilt proof modules, and 8 fresh roots in one extraction.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
