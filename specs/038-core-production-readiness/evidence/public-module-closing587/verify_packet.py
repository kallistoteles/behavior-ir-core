"""Verify public read and closure correspondence with the exact source and native trials."""

import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.public-module-closing587.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage587.tar.xz.part{slot:02d}"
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
    previous = load("previous/remote-readback.json")
    previous_archive = load("previous/publication/archive-index.json")
    assert previous["commit"] == "c072898d66de9eab05ef5ebd9dcc8c91f93c313b"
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
    for name in names | {"wire.decode_module_read_block", "wire.Obj.finish"}:
        assert f"def {name}\n".encode() in files["source/generated/Funs.lean"]

    roots = load("lean/axioms.json")
    assert set(roots) == {
        "BoundedReadBlock.exactOpt", "BoundedReadBlock.exact", "DeclarationFields.exactClosure",
        "CheckedModuleClosingRoute.afterVersion", "ModuleClosingBody.exact", "PublicModuleClosing.exact",
    }
    axioms = set().union(*map(set, roots.values()))
    assert axioms.isdisjoint(names | {"admit.admit", "wire.decode_module", "wire.decode_module_body",
                                      "wire.Obj.get", "wire.Obj.opt", "wire.Obj.finish",
                                      "wire.decode_module_read_block", "sorryAx"})
    for name, code, marker in (
        ("public-module-closing-fresh-replay", 0, b"Fresh default kernel accepted 6 roots"),
        ("public-module-closing-invalid-proof", 1, b"declaration type mismatch, 'PublicModuleClosing.exact'"),
        ("public-module-closing-missing-reads", 1, b"case true.none"),
    ):
        receipt = load(f"lean/logs/{name}.json")
        log = files[f"lean/logs/{name}.log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    replayed = {line.removeprefix("Declared axiom in closure ")
                for line in files["lean/logs/public-module-closing-fresh-replay.log"].decode().splitlines()
                if line.startswith("Declared axiom in closure ")}
    assert replayed == axioms
    for module in ("ModuleClosingBody", "CheckedModuleClosingRoute", "PublicModuleClosing"):
        prefix = f"lean/logs/{module}-public"
        successful = [load(path) for path in files if path.startswith(prefix) and path.endswith(".json") and load(path)["exit"] == 0]
        assert len(successful) == 1 and successful[0]["source"] == binding(files[f"lean/project/{module}.lean"])
    for attempt, name, marker in (
        ("583", "DirectModuleWithActions583", b"found an occurrence of a lifetime constraint relating"),
        ("584", "DirectModuleWithActionCallbacks584", b"Joining region abstractions containing shared loans"),
    ):
        prefix = "earlier-action/" + attempt + "/"
        result = load(prefix + "result.json")
        receipt = load(prefix + name + "-receipt.json")
        printed = files[prefix + name + ".stdout"]
        assert result["exit"] == receipt["exit"] == 2 and receipt["stdout"] == binding(printed) and marker in printed
    for label, expected_cases, expected_refusals in (("read", 60, 52), ("action", 68, 59)):
        native = load(f"{label}/native/{label}-result.json")
        comparison = load(f"{label}/native/native-result.json")
        trial = load(f"{label}/subject.json")
        assert comparison["subject"] == native["arms"]["candidate"]["subject"] == trial
        assert load(f"{label}/scope.json")["trial"] == trial
        assert comparison["graphs"] == 65536 and comparison["graph_run"]["exit"] == 0
        assert sum(matrix["cases"] for matrix in comparison["matrices"].values()) == 1752
        assert all(matrix["run"]["exit"] == 0 for matrix in comparison["matrices"].values())
        assert native["cases"] == expected_cases and native["refusals"] == expected_refusals
        assert native["products"] == expected_cases - expected_refusals
        assert native["arms"]["baseline"]["subject"] == subject
        assert native["corpus"] == binding(files[f"{label}/native/{label}-corpus.json"])
        assert native["driver"] == binding(files[f"{label}/native/{label}_observations.rs"])
        baseline = files[f"{label}/native/receipts/baseline-{label}-observations.jsonl"]
        candidate = files[f"{label}/native/receipts/candidate-{label}-observations.jsonl"]
        assert baseline == candidate
        for name in ("baseline", "candidate"):
            assert native["arms"][name]["run"]["exit"] == 0 and native["arms"][name]["run"]["log"] == binding(candidate)
        cases = load(f"{label}/native/{label}-corpus.json")
        assert len({case["name"] for case in cases}) == expected_cases
        for wanted, measured in zip(cases, map(json.loads, candidate.splitlines()), strict=True):
            assert wanted["name"] == measured["name"]
            if wanted["refusal"] is not None:
                assert measured["wire"] == {"decode_error": wanted["refusal"]}
                assert measured["admission"]["ok"] is False
            elif label == "read":
                assert measured["admission"]["ok"] is True
                assert [item["name"] for item in measured["wire"]["module"]["reads"]] == wanted["reads"]
            else:
                [action] = measured["wire"]["module"]["actions"]
                assert [item["field"] for item in action["effects"]] == wanted["action"]["sets"]
                assert [next(iter(item)) for item in action["lifecycle"]] == wanted["action"]["lifecycle"]
    for label, owner, starts in (
        ("read", "DirectReadDeclarationEntry588", ["crate::wire::decode_module_read_block", "crate::wire::decode_module_reads"]),
        ("action", "DirectActionDeclarationEntry589", ["crate::wire::decode_module_actions", "crate::wire::partition_action_effects", "crate::wire::decode_command_emission"]),
    ):
        prefix = label + "/entry/"
        scope = load(prefix + "scope.json")
        result = load(prefix + "result.json")
        receipt = load(prefix + owner + "-receipt.json")
        subject = load(label + "/subject.json")
        assert subject == result["trial"] == scope["trial"]
        assert result["exit"] == receipt["exit"] == 0
        assert receipt["stdout"] == binding(files[prefix + owner + ".stdout"])
        assert b"Generated: /output/Funs.lean" in files[prefix + owner + ".stdout"]
        ir = files[prefix + owner + ".llbc"]
        assert binding(ir) == result["ir"]
        translated = json.loads(ir)["translated"]
        assert translated["options"]["start_from"] == scope["start_from"] == starts
        assert translated["options"]["opaque"] == scope["opaque"]
        for name in ("Funs.lean", "Types.lean"):
            assert result["products"][name] == binding(files[prefix + "generated/" + name])
        for owner in starts:
            declaration = owner.replace("crate::", "").replace("::", ".")
            assert ("def " + declaration + "\n").encode() in files[prefix + "generated/Funs.lean"]
    print("Verified public read-block and closure correspondence, six proof roots and 128 full native observations.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
