"""Verify same-tree module-body correspondence and combined native observations."""

import hashlib
import io
import json
import re
from pathlib import Path
import tarfile

FORMAT = "core038.complete-wire-module594.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage594.tar.xz.part{slot:02d}"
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
    owner = "DirectModuleDecoderAssembly592"
    assert load("previous/remote-readback.json")["commit"] == "9df380cff60fd840963d989093fd38ded3daf536"
    assert subject == scope["trial"] == emitted["trial"] and emitted["exit"] == 0
    assert subject["commit"] == "4a07456d5bbe736eb8932126150b65ff136200ef"
    assert subject["tree"] == "d008a556bd670d5f7226eee09fc912eeb6e66457"
    assert scope["start_from"] == ["crate::wire::decode_module_body", "crate::wire::decode_module_reads"]
    source = subject["source"]["path"]
    rust = files["source/" + source]
    assert binding(rust) == scope["exact_sources"][source]["binding"] == subject["source"]["binding"]
    assert hashlib.sha1(f"blob {len(rust)}\0".encode() + rust).hexdigest() == subject["source"]["blob"]
    receipt = load(owner + "-receipt.json")
    assert receipt["exit"] == 0 and receipt["stop"] is None and receipt["stdout"] == binding(files[owner + ".stdout"])
    extracted = {"wire.decode_module_" + name for name in (
        "body", "commands", "enums", "nominals", "entities", "derived", "invariants", "constraints", "actions", "reads", "read_block",
    )}
    for name in extracted:
        assert ("crate::" + name.replace(".", "::")) not in scope["opaque"]
        assert f"def {name}\n".encode() in files["generated/Funs.lean"]
    for module, pair in mount.items():
        raw = module + ("_Template" if module.endswith("External") else "") + ".lean"
        assert binding(files["generated/" + raw]) == emitted["products"][raw] == pair["original"]
        assert binding(files[f"lean/project/{owner}/{module}.lean"]) == pair["mounted"]
    roots = load("lean/axioms.json")
    assert set(roots) == {"ActionDeclaration.exact", "ReadDeclaration.exactList", "ReadModuleBlock.exact", "ModuleClosingBody.exact", "CompleteWireModule.exact"}
    axioms = set().union(*map(set, roots.values()))
    assert axioms.isdisjoint(extracted | {"wire.decode_command_emission", "wire.Obj.new", "wire.Obj.get", "wire.Obj.opt",
                                         "wire.Obj.finish", "sorryAx"})
    for name, code, marker in (
        ("complete-wire-module-fresh-replay", 0, b"Fresh default kernel accepted 5 roots"),
        ("complete-wire-module-invalid-proof", 1, b"declaration type mismatch, 'CompleteWireModule.exact'"),
        ("complete-wire-module-wrong-profile", 1, b"CompleteWireModule.actionSlot rules false"),
    ):
        receipt = load(f"lean/logs/{name}.json")
        log = files[f"lean/logs/{name}.log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    replayed = {line.removeprefix("Declared axiom in closure ")
                for line in files["lean/logs/complete-wire-module-fresh-replay.log"].decode().splitlines()
                if line.startswith("Declared axiom in closure ")}
    assert replayed == axioms
    for module in ("ActionDeclaration", "ReadDeclaration", "ReadModuleBlock", "ModuleClosingBody", "CompleteWireModule"):
        prefix = f"lean/logs/{module}-public"
        source_binding = binding(files[f"lean/project/{module}.lean"])
        compiled = [load(path) for path in files if path.startswith(prefix) and path.endswith(".json")]
        assert any(receipt["exit"] == 0 and receipt["source"] == source_binding for receipt in compiled)
    comparison = load("native/native-result.json")
    assert comparison["subject"] == subject and comparison["graphs"] == 65536 and comparison["graph_run"]["exit"] == 0
    assert sum(matrix["cases"] for matrix in comparison["matrices"].values()) == 1752
    assert all(matrix["run"]["exit"] == 0 for matrix in comparison["matrices"].values())
    for label, count, refused in (("action", 68, 59), ("projection", 44, 12), ("combined-module", 13, 11)):
        native = load(f"native/{label}-result.json")
        suffix = "" if label == "combined-module" else "-observations"
        driver = "action_observations.rs" if label == "action" else "read_observations.rs"
        assert native.get("cases", native.get("observations")) == count and native["refusals"] == refused
        assert native.get("products", native.get("accepted")) == count - refused
        assert native["corpus"] == binding(files[f"native/{label}-corpus.json"])
        assert native["driver"] == binding(files[f"native/{driver}"])
        assert native["arms"]["candidate"]["subject"] == subject
        assert native["arms"]["baseline"]["subject"]["tree"] == "e488df7a89b628867c275e97495b8d06869170a8"
        baseline = files[f"native/receipts/baseline-{label}{suffix}.jsonl"]
        candidate = files[f"native/receipts/candidate-{label}{suffix}.jsonl"]
        assert baseline == candidate
        for name in ("baseline", "candidate"):
            assert native["arms"][name]["run"]["exit"] == 0 and native["arms"][name]["run"]["log"] == binding(candidate)
        observed = list(map(json.loads, candidate.splitlines()))
        cases = load(f"native/{label}-corpus.json")
        assert len(observed) == len(cases) == count
        for case, response in zip(cases, observed, strict=True):
            assert case["name"] == response["name"]
            if case["refusal"] is not None:
                assert response["wire"] == {"decode_error": case["refusal"]} and response["admission"]["ok"] is False
            elif label == "combined-module":
                assert response["admission"]["ok"] is True
                [action] = response["wire"]["module"]["actions"]
                [read] = response["wire"]["module"]["reads"]
                assert [effect["field"] for effect in action["effects"]] == ["done", "ready"]
                assert read["body"]["Project"]["items"] == [
                    {"Field": "Stored0"}, {"Derived": "Calculated1"}, {"Field": "Stored2"}, {"Derived": "Calculated3"}]
    clippy = load("native/receipts/locked-clippy.json")
    diagnostic = files["native/receipts/locked-clippy.log"]
    assert clippy["exit"] == 101 and clippy["log"] == binding(diagnostic)
    assert b"error: redundant closure" in diagnostic and b'decode_list(items, "$.reads"' in diagnostic
    linted = load("linted/subject.json")
    transferred = load("linted/emission-equivalence.json")
    assert transferred["original"] == subject and transferred["linted"] == linted
    assert linted["base"] == subject["commit"] and linted["base_tree"] == subject["tree"]
    linted_source = files["linted/source/" + source]
    attribute = (b"#[allow(\n    clippy::redundant_closure,\n"
                 b'    reason = "the Lean extraction requires an explicit callback rather than a higher-ranked function item"\n'
                 b")]\n")
    assert binding(linted_source) == linted["source"]["binding"]
    assert linted_source.count(attribute) == 1 and linted_source.replace(attribute, b"") == rust
    linted_emission = load("linted/result.json")
    assert linted_emission["exit"] == 0 and linted_emission["trial"] == linted
    assert set(transferred["modules"]) == {"Funs.lean", "FunsExternal_Template.lean", "Types.lean", "TypesExternal_Template.lean"}

    def without_span(match):
        return re.sub(r"(Source: 'crates/behavior-core/src/wire\.rs', lines )\d+:\d+-\d+:\d+", r"\g<1><span>", match[0])

    for name, pair in transferred["modules"].items():
        original = files[f"generated/{name}"]
        modified = files[f"linted/generated/{name}"]
        assert binding(original) == emitted["products"][name] == pair["old"]
        assert binding(modified) == linted_emission["products"][name] == pair["new"]
        left = re.sub(r"/-- [\s\S]*? -/", without_span, original.decode().replace("DirectModuleDecoderAssembly592.", "ModuleDecoder."))
        right = re.sub(r"/-- [\s\S]*? -/", without_span, modified.decode().replace("DirectLintedModuleDecoder596.", "ModuleDecoder."))
        assert left == right and binding(left.encode()) == pair["normalized"]
    lint_receipt = load("linted/native/receipts/locked-clippy.json")
    assert lint_receipt["exit"] == 0 and lint_receipt["log"] == binding(files["linted/native/receipts/locked-clippy.log"])
    lint_comparison = load("linted/native/native-result.json")
    assert lint_comparison["subject"] == linted
    assert lint_comparison["graphs"] == comparison["graphs"] and lint_comparison["graph_run"]["log"] == comparison["graph_run"]["log"]
    for label, matrix in comparison["matrices"].items():
        assert lint_comparison["matrices"][label]["run"]["log"] == matrix["run"]["log"]
    for label in ("action", "projection", "combined-module"):
        old = load(f"native/{label}-result.json")
        new = load(f"linted/native/{label}-result.json")
        assert new["arms"]["candidate"]["subject"] == linted
        assert new["arms"]["candidate"]["run"]["log"] == old["arms"]["candidate"]["run"]["log"]
    print("Verified same-tree module-body correspondence, five fresh roots and 125 native observations.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
