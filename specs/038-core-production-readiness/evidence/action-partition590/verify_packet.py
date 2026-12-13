"""Verify the exact action effect partition and kernel controls."""

import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.action-partition590.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage590.tar.xz.part{slot:02d}"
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

    subject = load("subject.json")
    scope = load("scope.json")
    emitted = load("result.json")
    mount = load("lean/mount.json")
    owner = "DirectActionDeclarationEntry589"
    assert load("previous/remote-readback.json")["commit"] == "893319ab7368aa85fa26c4c2bb8b80f980745e41"
    previous = load("previous/publication/archive-index.json")["files"]
    assert subject == scope["trial"] == emitted["trial"] and emitted["exit"] == 0
    assert subject["tree"] == "300d162ed1dfd0fcd3c34a70805b5bcf1afcfd86"
    assert previous["action/subject.json"] == binding(files["subject.json"])
    assert previous["action/entry/" + owner + "-receipt.json"] == binding(files[owner + "-receipt.json"])
    assert load(owner + "-receipt.json")["exit"] == 0
    assert "crate::wire::partition_action_effects" in scope["start_from"]
    assert "crate::wire::partition_action_effects" not in scope["opaque"]
    for module, pair in mount.items():
        raw = module + ("_Template" if module.endswith("External") else "") + ".lean"
        assert binding(files["generated/" + raw]) == emitted["products"][raw] == pair["original"]
        assert binding(files[f"lean/project/{owner}/{module}.lean"]) == pair["mounted"]
    assert b"def wire.partition_action_effects_loop.body\n" in files["generated/Funs.lean"]
    roots = load("lean/axioms.json")
    assert set(roots) == {"ActionPartition.stable", "ActionPartition.exactLoop", "ActionPartition.exact"}
    axioms = set().union(*map(set, roots.values()))
    assert axioms <= {"Classical.choice", "Quot.sound", "propext", "wire.WExpr"}
    for name, code, marker in (
        ("action-partition-fresh-replay", 0, b"Fresh default kernel accepted 3 roots"),
        ("action-partition-invalid-proof", 1, b"declaration type mismatch, 'ActionPartition.exact'"),
        ("action-partition-reversed-field-order", 1, b"reverse"),
    ):
        receipt = load(f"lean/logs/{name}.json")
        log = files[f"lean/logs/{name}.log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    replayed = {line.removeprefix("Declared axiom in closure ")
                for line in files["lean/logs/action-partition-fresh-replay.log"].decode().splitlines()
                if line.startswith("Declared axiom in closure ")}
    assert replayed == axioms
    print("Verified the emitted action partition, three fresh proof roots and both negative controls.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
