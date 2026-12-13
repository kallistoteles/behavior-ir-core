"""Verify action declaration correspondence, replay and exact native observations."""

import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.action-declarations593.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage593.tar.xz.part{slot:02d}"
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
    assert load("previous/remote-readback.json")["commit"] == "9cef360cc8453bdb59a6b075e56592ad9a41e21d"
    assert load("extraction/remote-readback.json")["commit"] == "893319ab7368aa85fa26c4c2bb8b80f980745e41"
    earlier = load("extraction/publication/archive-index.json")["files"]
    assert subject == scope["trial"] == emitted["trial"] and emitted["exit"] == 0
    assert subject["tree"] == "300d162ed1dfd0fcd3c34a70805b5bcf1afcfd86"
    assert earlier["action/subject.json"] == binding(files["subject.json"])
    assert earlier["action/entry/" + owner + "-receipt.json"] == binding(files[owner + "-receipt.json"])
    assert load(owner + "-receipt.json")["exit"] == 0
    assert scope["start_from"] == ["crate::wire::decode_module_actions", "crate::wire::partition_action_effects", "crate::wire::decode_command_emission"]
    declarations = {"wire.decode_module_actions", "wire.decode_command_emission", "wire.partition_action_effects", "wire.partition_action_effects_loop"}
    for name in declarations:
        assert ("crate::" + name.replace(".", "::")) not in scope["opaque"]
        assert f"def {name}\n".encode() in files["generated/Funs.lean"]
    for module, pair in mount.items():
        raw = module + ("_Template" if module.endswith("External") else "") + ".lean"
        assert binding(files["generated/" + raw]) == emitted["products"][raw] == pair["original"]
        assert binding(files[f"lean/project/{owner}/{module}.lean"]) == pair["mounted"]
    roots = load("lean/axioms.json")
    assert set(roots) == {"ActionPartition.exact", "CommandEmission.exact", "ActionDeclaration.exactEntry", "ActionDeclaration.exact"}
    axioms = set().union(*map(set, roots.values()))
    assert axioms.isdisjoint(declarations | {"wire.decode_list", "wire.Obj.new", "wire.Obj.get", "wire.Obj.opt",
                                            "wire.Obj.finish", "sorryAx"})
    for name, code, marker in (
        ("scoped-actions-fresh-replay", 0, b"Fresh default kernel accepted 4 roots"),
        ("scoped-actions-invalid-proof", 1, b"declaration type mismatch, 'ActionDeclaration.exact'"),
        ("scoped-actions-lost-guard", 1, "⊢ False".encode()),
    ):
        receipt = load(f"lean/logs/{name}.json")
        log = files[f"lean/logs/{name}.log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    replayed = {line.removeprefix("Declared axiom in closure ")
                for line in files["lean/logs/scoped-actions-fresh-replay.log"].decode().splitlines()
                if line.startswith("Declared axiom in closure ")}
    assert replayed == axioms
    for module in ("ActionPartition", "CommandEmission", "ActionDeclaration"):
        prefix = f"lean/logs/{module}-public"
        source = binding(files[f"lean/project/{module}.lean"])
        compiled = [load(path) for path in files if path.startswith(prefix) and path.endswith(".json")]
        assert any(receipt["exit"] == 0 and receipt["source"] == source for receipt in compiled)
    native = load("native/action-result.json")
    assert native["cases"] == 68 and native["refusals"] == 59 and native["products"] == 9
    assert native["corpus"] == binding(files["native/action-corpus.json"])
    assert native["driver"] == binding(files["native/action_observations.rs"])
    assert native["arms"]["candidate"]["subject"] == subject
    assert native["arms"]["baseline"]["subject"]["tree"] == "e488df7a89b628867c275e97495b8d06869170a8"
    baseline = files["native/receipts/baseline-action-observations.jsonl"]
    candidate = files["native/receipts/candidate-action-observations.jsonl"]
    assert baseline == candidate
    for name in ("baseline", "candidate"):
        assert native["arms"][name]["run"]["exit"] == 0 and native["arms"][name]["run"]["log"] == binding(candidate)
    for case, response in zip(load("native/action-corpus.json"), map(json.loads, candidate.splitlines()), strict=True):
        assert response["name"] == case["name"]
        if case["refusal"] is not None:
            assert response["wire"] == {"decode_error": case["refusal"]} and response["admission"]["ok"] is False
        else:
            [action] = response["wire"]["module"]["actions"]
            ordered = case["action"]
            assert [effect["field"] for effect in action["effects"]] == ordered["sets"]
            assert [next(iter(effect)) for effect in action["lifecycle"]] == ordered["lifecycle"]
            assert [effect["command"] for effect in action["command_effects"]] == ordered["emits"]
    print("Verified exact action declarations, four fresh proof roots and 68 native observations.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
