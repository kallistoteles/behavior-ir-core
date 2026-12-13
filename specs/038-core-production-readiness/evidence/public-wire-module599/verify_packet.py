"""Verify same-tree public admission, linted emission equivalence and exact dispatch observations."""

import hashlib
import io
import json
import re
from pathlib import Path
import tarfile

FORMAT = "core038.public-wire-module599.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage599.tar.xz.part{slot:02d}"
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
    owner = "DirectPublicModuleAssembly595"
    assert load("previous/remote-readback.json")["commit"] == "0f9055aec2c13a43f29546f32ba6bdc41cb01363"
    assert subject == scope["trial"] == emitted["trial"] and emitted["exit"] == 0
    assert subject["tree"] == "d008a556bd670d5f7226eee09fc912eeb6e66457"
    roots = ["crate::admit::admit", "crate::admit::validate_command_wire_limits"]
    assert scope["start_from"] == roots
    linted = load("linted/subject.json")
    lint_scope = load("linted/scope.json")
    lint_emission = load("linted/result.json")
    assert linted == lint_scope["trial"] == lint_emission["trial"] and lint_emission["exit"] == 0
    assert linted["tree"] == "545ef354b28814a26f523f8528481150fa7046f4" and linted["base_tree"] == subject["tree"]
    assert lint_scope["start_from"] == roots and lint_scope["opaque"] == scope["opaque"]
    for prefix, section, label in (("", scope, owner), ("linted/", lint_scope, "DirectLintedPublicModule597")):
        receipt = load(prefix + label + "-receipt.json")
        assert receipt["exit"] == 0 and receipt["stop"] is None
        assert receipt["stdout"] == binding(files[prefix + label + ".stdout"])
        for path, bound in section["exact_sources"].items():
            value = files[prefix + "source/" + path]
            assert binding(value) == bound["binding"]
            assert hashlib.sha1(f"blob {len(value)}\0".encode() + value).hexdigest() == bound["blob"]
    attribute = (b"#[allow(\n    clippy::redundant_closure,\n"
                 b'    reason = "the Lean extraction requires an explicit callback rather than a higher-ranked function item"\n'
                 b")]\n")
    wire = "source/crates/behavior-core/src/wire.rs"
    modified = files["linted/" + wire]
    assert modified.count(attribute) == 1 and modified.replace(attribute, b"") == files[wire]
    admit = "source/crates/behavior-core/src/admit/mod.rs"
    assert files[admit] == files["linted/" + admit]
    for module, pair in mount.items():
        raw = module + ("_Template" if module.endswith("External") else "") + ".lean"
        assert binding(files["generated/" + raw]) == emitted["products"][raw] == pair["original"]
        assert binding(files[f"lean/project/{owner}/{module}.lean"]) == pair["mounted"]
    transfer = load("linted/emission-equivalence.json")
    assert transfer["original"] == subject and transfer["linted"] == linted
    assert set(transfer["modules"]) == {"Funs.lean", "FunsExternal_Template.lean", "Types.lean", "TypesExternal_Template.lean"}

    def normalize(value, module):
        def drop_span(match):
            return re.sub(r"(Source: 'crates/behavior-core/src/wire\.rs', lines )\d+:\d+-\d+:\d+", r"\g<1><span>", match[0])

        return re.sub(r"/-- [\s\S]*? -/", drop_span, value.decode().replace(module + ".", "ModuleDecoder.")).encode()

    for name, pair in transfer["modules"].items():
        original = files[f"generated/{name}"]
        modified = files[f"linted/generated/{name}"]
        assert binding(original) == emitted["products"][name] == pair["old"]
        assert binding(modified) == lint_emission["products"][name] == pair["new"]
        before = normalize(original, owner)
        after = normalize(modified, "DirectLintedPublicModule597")
        assert before == after and binding(before) == pair["normalized"]
    declarations = {"wire.decode_module_" + name for name in (
        "body", "commands", "enums", "nominals", "entities", "derived", "invariants", "constraints", "actions", "reads", "read_block",
    )}
    declarations |= {"admit.admit", "admit.admit_wire", "wire.decode_module", "wire.decode_strict_command_module", "wire.checked_wire_lengths"}
    for name in declarations:
        assert ("crate::" + name.replace(".", "::")) not in scope["opaque"]
        assert f"def {name}\n".encode() in files["generated/Funs.lean"]
    theorem_roots = load("lean/axioms.json")
    assert set(theorem_roots) == {"CompleteWireModule.exact", "CheckedModuleClosingRoute.afterVersion", "CheckedModuleClosingRoute.strictExact",
                                  "CheckedModuleClosingRoute.exact", "TextAdmission.textDecodeRefusal", "PublicWireModule.exact"}
    axioms = set().union(*map(set, theorem_roots.values()))
    assert axioms.isdisjoint(declarations | {"wire.Obj.new", "wire.Obj.get", "wire.Obj.opt", "wire.Obj.finish", "sorryAx"})
    for name, code, marker in (
        ("public-wire-module-fresh-replay", 0, b"Fresh default kernel accepted 6 roots"),
        ("public-wire-module-invalid-proof", 1, b"declaration type mismatch, 'PublicWireModule.exact'"),
        ("public-wire-module-wrong-text", 1, b'wire.decode_module (toStr "$"'),
    ):
        receipt = load(f"lean/logs/{name}.json")
        log = files[f"lean/logs/{name}.log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    replayed = {line.removeprefix("Declared axiom in closure ")
                for line in files["lean/logs/public-wire-module-fresh-replay.log"].decode().splitlines()
                if line.startswith("Declared axiom in closure ")}
    assert replayed == axioms
    for module in ("CheckedModuleClosingRoute", "CompleteWireModule", "PublicWireModule"):
        receipt = load(f"lean/logs/{module}-public1.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"lean/project/{module}.lean"])
    record = load("linted/native/public-dispatch-result.json")
    assert (record["observations"], record["refusals"], record["accepted"]) == (16, 11, 5)
    assert record["corpus"] == binding(files["linted/native/public-dispatch-corpus.json"])
    assert record["driver"] == binding(files["linted/native/read_observations.rs"])
    assert record["arms"]["linted"]["subject"] == linted
    baseline = files["linted/native/receipts/baseline-public-dispatch.jsonl"]
    compared = files["linted/native/receipts/linted-public-dispatch.jsonl"]
    assert baseline == compared
    for row in record["arms"].values():
        assert row["run"]["exit"] == 0 and row["run"]["log"] == binding(compared)
    for case, response in zip(load("linted/native/public-dispatch-corpus.json"), map(json.loads, compared.splitlines()), strict=True):
        assert response["name"] == case["name"]
        if case["error"] is not None:
            assert case["error"] in response["wire"]["decode_error"] and response["admission"]["ok"] is False
        else:
            assert response["wire"]["module"]["profile"] == case["profile"] and response["admission"]["ok"] is True
    print("Verified same-tree public admission, six fresh roots and 16 native dispatch observations.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
