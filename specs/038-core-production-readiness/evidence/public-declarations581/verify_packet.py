"""Verify public declaration decoding, proof replay and exact native observations."""

import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.public-declarations581.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage581.tar.xz.part{slot:02d}"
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

    subject = load("source/subject.json")
    scope = load("source/scope.json")
    translation = load("source/result.json")
    previous = load("source/remote-readback.json")
    previous_archive = load("source/publication/archive-index.json")
    assert previous["commit"] == "603c65d20fc3d4aa5da79b6d78de1fcb981a8c8d"
    assert subject == scope["trial"] == translation["trial"]
    assert subject["commit"] == "a4a26247c32c06f9a6f268862b1dda8ce4534f74"
    assert subject["tree"] == "e488df7a89b628867c275e97495b8d06869170a8"
    assert translation["exit"] == 0
    assert scope["start_from"] == ["crate::admit::admit", "crate::admit::validate_command_wire_limits"]
    declarations = ("commands", "enums", "nominals", "entities", "derived", "invariants", "constraints")
    names = {"wire.decode_module_" + field for field in declarations}
    assert {"crate::" + name.replace(".", "::") for name in names}.isdisjoint(scope["opaque"])
    mounted = load("source/lean/mount.json")
    for module in ("Funs", "Types"):
        name = f"{module}.lean"
        raw = f"generated/{name}"
        copy = f"lean/project/DirectModuleWithInvariantEagerLookup580/{name}"
        assert binding(files["source/" + raw]) == mounted[module]["original"] == translation["products"][name]
        assert binding(files[copy]) == mounted[module]["mounted"]
        assert binding(files[copy]) == previous_archive["files"][copy]
    for name in names:
        assert f"def {name}\n".encode() in files["source/generated/Funs.lean"]

    roots = load("lean/axioms.json")
    assert set(roots) == {
        "DeclarationSlots.Slot.next", "DerivedDeclarations.exact", "InvariantSection.exact",
        "ConstraintDeclarations.exact", "CheckedDeclarationRoute.afterVersion", "DeclarationBody.exact",
        "PublicAllDeclarations.exact",
    }
    axioms = set().union(*map(set, roots.values()))
    assert axioms.isdisjoint(names | {"admit.admit", "wire.decode_module", "wire.decode_module_body",
                                      "wire.Obj.get", "wire.Obj.opt", "sorryAx"})
    for name, code, marker in (
        ("public-all-declarations-fresh-replay", 0, b"Fresh default kernel accepted 7 roots"),
        ("public-all-declarations-invalid-proof", 1, b"declaration type mismatch, 'PublicAllDeclarations.exact'"),
        ("public-all-declarations-missing-slot", 1, "≤ Usize.max".encode()),
    ):
        receipt = load(f"lean/logs/{name}.json")
        log = files[f"lean/logs/{name}.log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    replayed = {line.removeprefix("Declared axiom in closure ")
                for line in files["lean/logs/public-all-declarations-fresh-replay.log"].decode().splitlines()
                if line.startswith("Declared axiom in closure ")}
    assert replayed == axioms
    for module in ("DeclarationSlots", "DeclarationBody", "CheckedDeclarationRoute", "PublicAllDeclarations"):
        prefix = f"lean/logs/{module}-public"
        successes = [load(path) for path in files if path.startswith(prefix) and path.endswith(".json") and load(path)["exit"] == 0]
        assert len(successes) == 1 and successes[0]["source"] == binding(files[f"lean/project/{module}.lean"])

    native = load("native/result.json")
    assert native["observations"] == 86 and native["refusals"] == 81 and native["mixed_products"] == 5
    assert native["corpus"] == binding(files["native/corpus.json"])
    assert native["driver"] == binding(files["native/declaration_observations.rs"])
    assert native["arms"]["candidate"]["subject"] == subject
    assert native["arms"]["baseline"]["subject"]["tree"] == "1d3a1c56aec5e38c7e0ec1c086f28690de0cdfe8"
    baseline = files["native/receipts/baseline.jsonl"]
    candidate = files["native/receipts/candidate.jsonl"]
    assert baseline == candidate
    for name in ("baseline", "candidate"):
        assert native["arms"][name]["run"]["exit"] == 0
        assert native["arms"][name]["run"]["log"] == binding(files[f"native/receipts/{name}.jsonl"])
    cases = load("native/corpus.json")
    observations = list(map(json.loads, candidate.splitlines()))
    assert len({case["name"] for case in cases}) == 86
    for case, observation in zip(cases, observations, strict=True):
        assert case["name"] == observation["name"]
        if "refusal" in case:
            assert observation["wire"] == {"decode_error": case["refusal"]}
            assert observation["admission"]["ok"] is False
        else:
            assert observation["admission"]["ok"] is True
            for field, names in case["declarations"].items():
                assert [item["name"] for item in observation["wire"]["module"][field]] == names
    print("Verified the public-entry source, seven proof roots and 86 full native observations.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
