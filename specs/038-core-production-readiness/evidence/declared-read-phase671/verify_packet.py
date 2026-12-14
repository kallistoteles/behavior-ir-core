"""Verify the exact combined Rust capture, mounted definitions and fresh Lean replay."""

import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import tarfile
from textwrap import dedent, indent

ROOT = Path(__file__).resolve().parent
TREE = "f991097c41674442399c5141b2b660d536ddb47b"
COMMIT = "99f2e724b1f12222a1bbc53a0d779a8625e4dcf5"
PACKAGE = "DirectAdmissionSemanticBoundaries670"
RAW = PACKAGE.removeprefix("Direct")
MODULES = ("TypesExternal", "Types", "FunsExternal", "Funs")
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}
ROLES = ('ReadNamespace.exactScan', 'ReadNamespace.exactActionNames', 'ReadNamespace.exactDerivedNames', 'ReadNamespace.exactPriority', 'DeclaredReadAdmission.exactStep', 'DeclaredReadAdmission.exactLoop', 'DeclaredReadAdmission.exactDeclaredReads')


def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def read_archive():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.declared-read-phase671.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage671.tar.xz.part{position:02d}"
        piece = (ROOT / row["name"]).read_bytes()
        assert 0 < len(piece) <= 90000 and binding(piece) == row["binding"]
        parts.append(piece)
    archive = b"".join(parts)
    assert binding(archive) == index["archive"] and len(archive) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:xz") as tar:
        for member in tar:
            path = PurePosixPath(member.name)
            assert not path.is_absolute() and ".." not in path.parts and not DENIED.intersection(path.parts)
            assert member.isfile() and member.name not in files and member.size <= 24 * 1024**2
            data = tar.extractfile(member).read()
            assert binding(data) == index["files"][member.name]
            files[member.name] = data
    assert files.keys() == index["files"].keys()
    return files


def verify_capture(files):
    load = lambda path: json.loads(files[path])
    subject = load("current/subject.json")
    assert subject["tree"] == TREE
    scope = load("current/scope-with-format.json")
    result = load("current/result-with-format.json")
    assert scope["trial"] == result["trial"] == subject and result["exit"] == 0
    assert scope["start_from"] == ["crate::admit::typecheck::declared_reads", "crate::admit::typecheck::check_representability"]
    assert "crate::admit::typecheck::read_item" in scope["opaque"]
    assert not set(scope["start_from"]).intersection(scope["opaque"])
    raw = files[f"current/{RAW}.llbc"]
    capture = load(f"current/{RAW}-receipt.json")
    assert capture["exit"] == 0 and capture["input_tree"] == TREE and capture["intermediate"] == result["ir"] == binding(raw)
    for name in (RAW, PACKAGE):
        receipt = load(f"current/{name}-receipt.json")
        assert receipt["exit"] == 0 and receipt["stop"] is None
        for stream in ("stdout", "stderr"):
            assert receipt[stream] == binding(files[f"current/{name}.{stream}"])
    ir = json.loads(raw)
    assert not ir["has_errors"]
    options = ir["translated"]["options"]
    assert options["start_from"] == scope["start_from"] and options["opaque"] == scope["opaque"]
    assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    for name, receipt in scope["exact_sources"].items():
        source = files["source/" + name]
        assert receipt == {"blob": blob(source), "binding": binding(source)}
        [entry] = [row for row in ir["translated"]["files"] if row and row["crate_name"] == "behavior_core"
                   and row["name"].get("Local") == name]
        assert entry["contents"].encode() == source
    for name, digest in result["products"].items():
        assert binding(files["generated/" + name]) == digest
    return subject


def verify_mount(files):
    load = lambda name: json.loads(files[name])
    mount = load("proof/mount.json")
    for name in MODULES:
        input_name = f"{name}{'_Template' if name.endswith('External') else ''}.lean"
        raw = files["generated/" + input_name]
        mounted = files[f"proof/project/{PACKAGE}/{name}.lean"]
        assert mount[name] == {"raw": binding(raw), "mounted": binding(mounted)}
        if name == "TypesExternal":
            for old, new in (
                (b"axiom alloc.collections.btree.map.BTreeMap (K : Type _) (V : Type _) (A :\n  Type _) : Type",
                 "structure alloc.collections.btree.map.BTreeMap (K : Type u) (V : Type v) (A : Type w) where\n"
                 "  entries : List (K × V)"),
                (b"axiom alloc.collections.btree.map.Values (K : Type _) (V : Type _) : Type",
                 "structure alloc.collections.btree.map.Values (K : Type u) (V : Type v) where\n"
                 "  remaining : List V"),
                (b"axiom serde_json.map.Map (K : Type _) (V : Type _) : Type",
                 "structure serde_json.map.Map (K : Type u) (V : Type v) where\n"
                 "  entries : List (K × V)"),
            ):
                assert raw.count(old) == 1
                raw = raw.replace(old, new.encode())
        assert raw == mounted
        compile_receipt(files, f"semantic-positive-{name}", f"{PACKAGE}/{name}")
    rebind = files["previous/ReadNamespace.lean"].replace(
        b"public import DirectReadNamespace654.Funs", f"public import {PACKAGE}.Funs".encode())
    assert rebind == files["proof/project/ReadNamespace.lean"]
    body = files["generated/Funs.lean"].decode()
    start = body.index("def admit.typecheck.admit_declared_read")
    stop = body.index("/-- [behavior_core::admit::typecheck::declared_reads]", start)
    body = body[start:stop]
    duplicate = body[body.index("      let a ←"):body.index("      let ae ←")]
    position = body.index("  | some what =>")
    conflict = body[body.index("    let a ←", position):body.index("    let ae ←", position)]
    captured_formatters = files["proof/project/ReadDiagnosticFormatting.lean"].decode()
    assert indent(dedent(duplicate), "  ") in captured_formatters
    assert indent(dedent(conflict), "  ") in captured_formatters
    for label, module in (
        ("semantic-read-namespace", "ReadNamespace"),
        ("ReadDiagnosticFormatting", "ReadDiagnosticFormatting"),
        ("declared-read-phase-checked", "DeclaredReadAdmission"),
        ("DeclaredReadChecks", "DeclaredReadChecks"),
    ):
        compile_receipt(files, label, module)


def compile_receipt(files, label, name):
    record = json.loads(files[f"proof/logs/{label}.json"])
    data = files[f"proof/project/{name}.lean"]
    assert record["exit"] == 0 and record["source"] == binding(data)
    assert record["log"] == binding(files[f"proof/logs/{label}.log"]) and record["product"]["bytes"] > 0


def verify_replay(files):
    roots = json.loads(files["proof/declared-read-proof-axioms.json"])
    assert set(roots) == set(ROLES)
    closure = set(json.loads(files["proof/declared-read-kernel-axioms.json"])["closure"])
    allowed = {"Classical.choice", "Quot.sound", "propext"}
    for module in ("TypesExternal", "FunsExternal"):
        file = files[f"proof/project/{PACKAGE}/{module}.lean"].decode()
        allowed.update(re.findall(r"^axiom\s+([\w.]+)", file, re.M))
    assert set().union(*(set(row) for row in roots.values())) <= closure <= allowed
    assert "sorryAx" not in closure
    for label, code, marker in (
        ("declared-read-kernel", 0, f"Fresh default kernel accepted {len(ROLES)} roots"),
        ("declared-read-wrong-proof", 1, "declaration type mismatch, 'DeclaredReadAdmission.exactDeclaredReads'"),
    ):
        receipt = json.loads(files[f"proof/logs/{label}.json"])
        log = files[f"proof/logs/{label}.log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker.encode() in log


def verify_native(files, subject):
    load = lambda path: json.loads(files[path])
    results = load("current/read-native-result.json")
    assert results["subject"] == subject
    assert load("previous/670-readback.json")["commit"] == "aeca8c245beb98fcb58f1c9121ae73636aa911cc"
    parents = load("previous/native-refusal-result.json")
    assert parents["subject"] == subject and parents["observed"]["original"]["executable"] == results["observer"]
    assert results["fixture"] == binding(files["source/tests/fixtures/reads/modules/lab.json"])
    folder = "current/checked-read-fixtures/"
    cases = load(folder + "read-cases.json")
    assert results["corpus"] == binding(files[folder + "read-cases.json"])
    expected = results["expected_diagnostics"]
    raw = files[folder + "read-observed.jsonl"]
    assert results["observed"] == binding(raw)
    reports = {}
    for fixture, row in zip(cases, map(json.loads, raw.splitlines()), strict=True):
        label = fixture["path"]
        assert label == row["path"] and row["wire_admission"] == row["text_admission"]
        report = json.loads(row["text_admission"]["report"])
        assert report["errors"] == expected[label] and report["ok"] == (expected[label] == [])
        if expected[label]:
            assert not report["items"] and not report["evaluation_order"] and "behavior_version" not in report
            assert row["text_admission"]["module_debug"] is None
        reports[label] = report
    assert len(reports) == 14 and sum(report["ok"] for report in reports.values()) == results["accepted"] == 4
    assert len(reports) - results["accepted"] == results["refused"] == 10
    for version in ("0.7", "0.8"):
        assert reports[version+"/valid"] == reports[version+"/reversed-read-order"]
        assert reports[version+"/invalid-without-duplicate"]["errors"][0]["code"] == "UNKNOWN_PARAM"
    for role, subject_name in (("actions", "start_culture"), ("derived", "ph_avg")):
        old = reports["0.7/" + role + "-namespace-skips-item-body"]["errors"]
        current = reports["0.8/" + role + "-namespace-skips-item-body"]["errors"]
        assert old[0]["code"] == "DUPLICATE_CAPABILITY" and subject_name in old[0]["message"]
        assert current[0]["code"] == "DUPLICATE_NAME" and current[0]["message"] == f"`{subject_name}` is declared more than once"
    assert reports["0.7/invalid-first-then-same-name"]["errors"][0]["code"] == "UNKNOWN_PARAM"
    assert reports["0.8/invalid-first-then-same-name"]["errors"][0]["code"] == "DUPLICATE_NAME"


if __name__ == "__main__":
    files = read_archive()
    verified = verify_capture(files)
    verify_mount(files)
    verify_replay(files)
    verify_native(files, verified)
    print("Verified seven fresh declared-read proofs and 14 native observations across both profiles.")
