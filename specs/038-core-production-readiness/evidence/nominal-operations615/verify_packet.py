"""Verify the the nominal operation fold and complete native observations."""

import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.nominal-operations615.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage615.tar.xz.part{slot:02d}"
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

    assert load("previous/remote-readback.json")["commit"] == "90b295aa1efa9004d99606856a18de0871ac9535"
    subject = load("candidate/subject.json")
    namespace = load("namespace/subject.json")
    assert subject["base_tree"] == namespace["tree"] == "187f78c420c53b0a283a8876924395a830ac728e"
    assert subject["tree"] == "4ccd09386d847672c2831205e60fd571f0f9944d"
    scope = load("proof/scope.json")
    emission = load("proof/result.json")
    assert subject == load("proof/subject.json") == scope["trial"] == emission["trial"]
    assert emission["exit"] == 0
    assert scope["start_from"] == [
        "crate::admit::resolve::parse_nominal_operations", "crate::admit::resolve::validate_public_item_names",
    ]
    for name in ("crates/behavior-core/src/admit/resolve.rs", "crates/behavior-core/src/semantic/types.rs"):
        raw = files["candidate/source/" + name]
        pin = scope["exact_sources"][name]
        assert pin["binding"] == binding(raw)
        assert pin["blob"] == hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    owner = "DirectNominalNamespace612"
    acquisition = load("proof/NominalNamespace612-receipt.json")
    translation = load(f"proof/{owner}-receipt.json")
    assert acquisition["exit"] == translation["exit"] == 0
    assert acquisition["input_tree"] == subject["tree"] and acquisition["intermediate"] == emission["ir"]
    assert translation["stdout"] == binding(files[f"proof/{owner}.stdout"])
    for part in ("Funs", "Types", "FunsExternal", "TypesExternal"):
        receipt = load(f"proof/lean/logs/{owner}-{part}.json")
        name = part + ("_Template" if part.endswith("External") else "") + ".lean"
        assert receipt["exit"] == 0
        assert receipt["source"] == binding(files[f"proof/generated/{name}"]) == emission["products"][name]
    compiled = load("proof/lean/logs/NominalOperations-exact-5.json")
    assert compiled["exit"] == 0 and compiled["source"] == binding(files["proof/lean/project/NominalOperations.lean"])
    names = {"NominalOperations.exactFlag", "NominalOperations.exactUnknown",
             "NominalOperations.exactLoop", "NominalOperations.exact"}
    roots = load("proof/lean/nominal-axioms.json")
    assert set(roots) == names
    axioms = set().union(*map(set, roots.values()))
    actual = files["proof/generated/Funs.lean"]
    for owner_item in ("admit.resolve.parse_nominal_operations", "admit.resolve.validate_public_item_names",
                       "admit.resolve.parse_nominal_operations_loop", "semantic.types.ops.parse"):
        assert f"def {owner_item}\n".encode() in actual or f"def {owner_item} (".encode() in actual
        assert owner_item not in axioms
    assert "sorryAx" not in axioms
    for label, exit_code, marker in (
        ("nominal-operations-fresh-replay", 0, b"Fresh default kernel accepted 4 roots"),
        ("nominal-operations-invalid-proof", 1, b"declaration type mismatch, 'NominalOperations.exact'"),
        ("nominal-flag-original", 0, b""),
        ("nominal-flag-altered", 1, b"8#u8"),
    ):
        receipt = load(f"proof/lean/logs/{label}.json")
        log = files[f"proof/lean/logs/{label}.log"]
        assert receipt["exit"] == exit_code and receipt["log"] == binding(log) and marker in log
    replayed = {line.removeprefix("Declared axiom in closure ")
                for line in files["proof/lean/logs/nominal-operations-fresh-replay.log"].decode().splitlines()
                if line.startswith("Declared axiom in closure ")}
    assert replayed == axioms
    assert "unknownIdentifier" not in files["proof/lean/logs/nominal-flag-altered.log"].decode()

    for stage, marker in (
        (606, b"traits/iterator.rs"), (608, b"set as non-endable"),
        (609, b"Could not match the contexts"), (611, b"Joining region abstractions containing shared loans"),
        (613, b"Nested borrows are not supported"), (614, b"Could not translate the body"),
    ):
        prefix = f"attempts/{stage}/"
        stem = f"DeclarationResolution{stage}"
        acquisition = load(prefix + stem + "-receipt.json")
        translation = load(prefix + "Direct" + stem + "-receipt.json")
        result = load(prefix + "result.json")
        stdout = files[prefix + "Direct" + stem + ".stdout"]
        assert acquisition["exit"] == 0 and acquisition["intermediate"] == result["ir"]
        assert result["exit"] == translation["exit"] == 2 and result["products"] == {}
        assert translation["stdout"] == binding(stdout) and marker in stdout
    assert load("attempts/609/result.json")["trial"] == namespace
    assert load("attempts/611/result.json")["trial"] == subject

    for folder_name, target in (("namespace", namespace), ("candidate", subject)):
        regression = load(f"{folder_name}/native/native-result.json")
        assert regression["subject"] == target
        assert regression["graphs"] == 65536 and regression["graph_run"]["exit"] == 0
        assert sum(cell["cases"] for cell in regression["matrices"].values()) == 1752
        assert all(cell["run"]["exit"] == 0 for cell in regression["matrices"].values())
        clippy = load(f"{folder_name}/native/receipts/locked-clippy.json")
        assert clippy["exit"] == 0 and clippy["log"] == binding(files[f"{folder_name}/native/receipts/locked-clippy.log"])

    def observations(prefix, corpus, expected_doc, result, raw, cases, refusals):
        assert len(load(prefix + corpus)) == len(expected_doc) == result["cases"] == cases
        assert result["input"] == binding(files[prefix + corpus])
        assert result["output"] == binding(raw)
        paths = set()
        errors = 0
        for row in map(json.loads, raw.splitlines()):
            path = row["path"]
            assert path not in paths
            paths.add(path)
            expected = expected_doc[path]
            errors += bool(expected)
            for route in ("text_admission", "wire_admission"):
                observation = row[route]
                report = json.loads(observation["report"])
                assert report["errors"] == expected
                assert report["ok"] == (observation["module_debug"] is not None) == (not expected)
        assert paths == expected_doc.keys() and errors == result["refusals"] == refusals

    candidate = "candidate/native/"
    match = load(candidate + "nominal-operations-candidate.json")
    ref = load(candidate + "nominal-operations-reference.json")
    assert match["source"] == subject
    assert match["binary"] == load(candidate + "native-result.json")["admission_binary"]
    assert match["output"] == ref["output"] and match["expectations"] == ref["expectations"]
    expected_nominal = load(candidate + "nominal-operations-expected.json")
    assert match["expectations"] == binding(files[candidate + "nominal-operations-expected.json"])
    nominal_rows = files[candidate + "receipts/nominal-operations-candidate.jsonl"]
    observations(candidate, "nominal-operations-corpus.json", {name: row["errors"] for name, row in expected_nominal.items()},
                 match, nominal_rows, 126, 14)
    flags = {}
    for row in map(json.loads, nominal_rows.splitlines()):
        mask = expected_nominal[row["path"]]["bitset"]
        if mask is not None:
            digest = json.loads(row["text_admission"]["report"])["items"]["nominal:Measure"]
            assert flags.setdefault(mask, digest) == digest
    assert len(set(flags.values())) == len(flags) == 16

    prefix = "namespace/native/"
    names_result = load(prefix + "public-names-result.json")
    names_ref = load(prefix + "reference-public-names.json")
    assert names_result["reference"] == names_ref and names_result["subject"] == namespace
    assert names_result["binary"] == load(prefix + "native-result.json")["admission_binary"]
    assert names_result["exact"] and names_ref["output"] == names_result["output"]
    observations(prefix, "public-names-corpus.json", load(prefix + "public-names-expected.json"),
                 names_ref, files[prefix + "receipts/current-public-names.jsonl"], 60, 58)
    print("Verified exact nominal fold, four fresh proof roots, 186 directed native comparisons and broad translation receipts.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
