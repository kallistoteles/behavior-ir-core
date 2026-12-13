"""Verify read declaration correspondence, replay and exact projection observations."""

import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.read-declarations591.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage591.tar.xz.part{slot:02d}"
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
    owner = "DirectReadDeclarationEntry588"
    assert load("previous/remote-readback.json")["commit"] == "1b8f7a07806173478522fcfff8fa7c67f29be85e"
    assert load("extraction/remote-readback.json")["commit"] == "893319ab7368aa85fa26c4c2bb8b80f980745e41"
    earlier = load("extraction/publication/archive-index.json")["files"]
    assert subject == scope["trial"] == emitted["trial"] and emitted["exit"] == 0
    assert subject["commit"] == "5592949bc3376838b675b35c092e7186722450eb"
    assert subject["tree"] == "c009c1f9f5350f1945c1f9ace42f742a6648df78"
    assert earlier["read/subject.json"] == binding(files["subject.json"])
    assert earlier["read/entry/" + owner + "-receipt.json"] == binding(files[owner + "-receipt.json"])
    assert load(owner + "-receipt.json")["exit"] == 0
    assert scope["start_from"] == ["crate::wire::decode_module_read_block", "crate::wire::decode_module_reads"]
    declarations = {"wire.decode_module_read_block", "wire.decode_module_reads", "wire.decode_read", "wire.decode_read_body", "wire.decode_item"}
    for name in declarations:
        assert ("crate::" + name.replace(".", "::")) not in scope["opaque"]
        assert f"def {name}\n".encode() in files["generated/Funs.lean"]
    for module, pair in mount.items():
        raw = module + ("_Template" if module.endswith("External") else "") + ".lean"
        assert binding(files["generated/" + raw]) == emitted["products"][raw] == pair["original"]
        assert binding(files[f"lean/project/{owner}/{module}.lean"]) == pair["mounted"]
    roots = load("lean/axioms.json")
    assert set(roots) == {
        "ReadObject.exactOpt", "ReadObject.exactFinish", "ProjectionItem.exact", "ProjectionItem.exactList",
        "ReadBody.exact", "ReadDeclaration.exact", "ReadDeclaration.exactList", "ReadModuleBlock.exact",
    }
    axioms = set().union(*map(set, roots.values()))
    assert axioms.isdisjoint(declarations | {"wire.decode_list", "wire.Obj.new", "wire.Obj.get", "wire.Obj.opt",
                                            "wire.Obj.finish", "sorryAx"})
    for name, code, marker in (
        ("scoped-reads-fresh-replay", 0, b"Fresh default kernel accepted 8 roots"),
        ("scoped-reads-invalid-proof", 1, b"declaration type mismatch, 'ReadModuleBlock.exact'"),
        ("scoped-reads-lost-derived-tag", 1, b"none.some.String.isFalse"),
    ):
        receipt = load(f"lean/logs/{name}.json")
        log = files[f"lean/logs/{name}.log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    replayed = {line.removeprefix("Declared axiom in closure ")
                for line in files["lean/logs/scoped-reads-fresh-replay.log"].decode().splitlines()
                if line.startswith("Declared axiom in closure ")}
    assert replayed == axioms
    for module in ("ReadObject", "ProjectionItem", "ReadBody", "ReadDeclaration", "ReadModuleBlock"):
        prefix = f"lean/logs/{module}-public"
        source = binding(files[f"lean/project/{module}.lean"])
        compiled = [load(path) for path in files if path.startswith(prefix) and path.endswith(".json")]
        assert any(receipt["exit"] == 0 and receipt["source"] == source for receipt in compiled)
    native = load("native/projection-result.json")
    assert native["cases"] == 44 and native["refusals"] == 12 and native["products"] == 32
    assert native["corpus"] == binding(files["native/projection-corpus.json"])
    assert native["driver"] == binding(files["native/read_observations.rs"])
    assert native["arms"]["candidate"]["subject"] == subject
    assert native["arms"]["baseline"]["subject"]["tree"] == "e488df7a89b628867c275e97495b8d06869170a8"
    baseline = files["native/receipts/baseline-projection-observations.jsonl"]
    candidate = files["native/receipts/candidate-projection-observations.jsonl"]
    assert baseline == candidate
    for name in ("baseline", "candidate"):
        assert native["arms"][name]["run"]["exit"] == 0 and native["arms"][name]["run"]["log"] == binding(candidate)
    coverage = {"0.7": set(), "0.8": set()}
    for case, response in zip(load("native/projection-corpus.json"), map(json.loads, candidate.splitlines()), strict=True):
        name = response["name"]
        assert name == case["name"]
        if case["refusal"] is not None:
            assert response["wire"] == {"decode_error": case["refusal"]} and response["admission"]["ok"] is False
            assert "$.reads[0].body.project.items[130]" in case["refusal"]
        else:
            assert response["admission"]["ok"] is True
            [read] = response["wire"]["module"]["reads"]
            ordered = read["body"]["Project"]["items"]
            assert ordered == case["items"]
            coverage[name.split("/")[0]].add(tuple(next(iter(item)) for item in ordered))
    assert all(len(kinds) == 16 for kinds in coverage.values())
    print("Verified exact read declarations, eight fresh roots and 44 native projection observations.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
