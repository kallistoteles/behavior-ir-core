"""Verify the exact combined Rust capture, mounted definitions and fresh Lean replay."""

import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import tarfile

ROOT = Path(__file__).resolve().parent
TREE = "f991097c41674442399c5141b2b660d536ddb47b"
COMMIT = "99f2e724b1f12222a1bbc53a0d779a8625e4dcf5"
PACKAGE = "DirectAssemblyWithModuleIdentities668"
RAW = PACKAGE.removeprefix("Direct")
MODULES = ("TypesExternal", "Types", "FunsExternal", "Funs")
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}
ROLES = ("LegacyCountLaw.exactCappedValue", "LegacyModuleBytes.exactEncodedRowCount",
         "ModuleHashBytes.rejectsOversizedTable", "ModuleHashBytes.exactTextRefusal",
         "ModuleIdentityPreimages.legacyCount", "ModuleIdentityPreimages.exactLegacyMap",
         "ModuleIdentityPreimages.exactCheckedMap", "ModuleConstruction.refusesBeforeIdentity",
         "ConstructedModulePreimages.exactBuildWithPreimages",
         "ConstructedModulePreimages.exactPublicAdmissionWithPreimages")


def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def read_archive():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.combined-module-identity669.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage669.tar.xz.part{position:02d}"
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
    load = lambda name: json.loads(files[name])
    subject = load("current/subject.json")
    assert subject["tree"] == TREE and subject["commit"] == COMMIT
    scope = load("current/scope-with-format.json")
    prior = load("previous/scope-with-format.json")
    result = load("current/result-with-format.json")
    assert subject == scope["trial"] == result["trial"] == prior["trial"]
    assert result["exit"] == 0
    assert scope["exact_sources"] == prior["exact_sources"]
    assert scope["compilers"] == prior["compilers"]
    assert scope["translator"] == load("previous/legacy-emitter-result.json")["compiler"] != prior["translator"]
    assert scope["start_from"] == prior["start_from"] + ["crate::admit::hash::module", "crate::admit::hash::module_v2"]
    assert scope["opaque"] == [name for name in prior["opaque"] if name not in scope["start_from"]]
    ir = files[f"current/{RAW}.llbc"]
    capture = load(f"current/{RAW}-receipt.json")
    assert binding(ir) == capture["intermediate"] == result["ir"] and capture["input_tree"] == TREE
    for name in (RAW, PACKAGE):
        receipt = load(f"current/{name}-receipt.json")
        assert receipt["exit"] == 0 and receipt["stop"] is None
        for stream in ("stdout", "stderr"):
            assert receipt[stream] == binding(files[f"current/{name}.{stream}"])
    document = json.loads(ir)
    assert not document["has_errors"]
    actual = document["translated"]
    options = actual["options"]
    assert options["start_from"] == scope["start_from"] and options["opaque"] == scope["opaque"]
    assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    for name, receipt in scope["exact_sources"].items():
        raw = files["source/" + name]
        assert receipt == {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "blob": blob(raw)} or receipt == {
            "blob": blob(raw), "binding": binding(raw)}
        [entry] = [row for row in actual["files"] if row and row["crate_name"] == "behavior_core"
                   and row["name"].get("Local") == name]
        assert entry["contents"].encode() == raw
    for name, digest in result["products"].items():
        assert binding(files["generated/" + name]) == digest


def defn(text, keyword, name):
    expression = rf"^{keyword}\s+{re.escape(name)}(?=\s).*?(?=\n\n)"
    [found] = re.findall(expression, text, re.M | re.S)
    return found


def compile_receipt(files, label, name):
    record = json.loads(files[f"proof/logs/{label}.json"])
    data = files[f"proof/project/{name}.lean"]
    assert record["exit"] == 0 and record["source"] == binding(data)
    assert record["log"] == binding(files[f"proof/logs/{label}.log"]) and record["product"]["bytes"] > 0


def verify_mount(files):
    mount = json.loads(files["proof/assembly-mount.json"])
    for name in MODULES:
        input_name = f"{name}{'_Template' if name.endswith('External') else ''}.lean"
        assert mount[name]["original"] == binding(files["generated/" + input_name])
        assert mount[name]["mounted"] == binding(files[f"proof/project/{PACKAGE}/{name}.lean"])
        compile_receipt(files, "combined-mount-" + name, f"{PACKAGE}/{name}")
    original = files["generated/Funs.lean"].decode()
    mounted = files[f"proof/project/{PACKAGE}/Funs.lean"].decode()
    external = files["generated/FunsExternal_Template.lean"].decode()
    for name in ("admit.hash.module", "admit.hash.module_v2", "admit.hash.module_loop.body",
                 "admit.hash.module_v2_loop.body", "admit.typecheck.build_module", "admit.admit_wire"):
        raw = defn(original, "def", name)
        now = defn(mounted, "def", name)
        assert not re.search(rf"^axiom\s+{re.escape(name)}(?=\s)", external, re.M)
        assert now.replace("Aeneas.Std.Result.ok", "ok") == raw, name
    updated = files[f"proof/project/{PACKAGE}/FunsExternal.lean"].decode()
    for symbol in ("core.str.Str.len", "core.str.Str.as_bytes", "U32.Insts.CoreConvertTryFromU64TryFromIntError.try_from",
                   "U64.Insts.CoreConvertTryFromUsizeTryFromIntError.try_from"):
        old = files["previous/DirectCheckedModuleIdentity664/FunsExternal.lean"].decode()
        modeled = files["previous/DirectCheckedModuleIdentityBytes664/FunsExternal.lean"].decode()
        assert defn(external, "axiom", symbol) == defn(old, "axiom", symbol)
        assert defn(updated, "def", symbol) == defn(modeled, "def", symbol)
    assert b"LegacyExactSizeIterator" in files["proof/project/LegacyExactSizeIteratorModel.lean"]


def verify_replay(files):
    for label, name in (
        ("combined-checked-identity-bounded", "CheckedModuleIdentityForBytes"),
        ("combined-checked-bytes-bounded", "ModuleHashBytes"),
        ("combined-legacy-bytes-bounded", "LegacyModuleBytes"),
        ("combined-map-preimages", "ModuleIdentityPreimages"),
        ("combined-build-preimages", "ConstructedModulePreimages"),
        ("ConstructedModuleChecks", "ConstructedModuleChecks"),
    ):
        compile_receipt(files, label, name)
    checked = files["proof/project/CheckedModuleIdentityForBytes.lean"]
    assert b"countMatches : " in checked and b"table.entries.length \xe2\x89\xa4 Usize.max" in checked
    roots = json.loads(files["proof/combined-proof-axioms.json"])
    closure = set(json.loads(files["proof/combined-kernel-axioms.json"])["closure"])
    assert set(roots) == set(ROLES) and "sorryAx" not in closure
    authorities = {"Classical.choice", "Quot.sound", "propext"}
    for module in ("TypesExternal", "FunsExternal"):
        file = files[f"proof/project/{PACKAGE}/{module}.lean"].decode()
        authorities.update(re.findall(r"^axiom\s+([\w.]+)", file, re.M))
    assert set().union(*(set(row) for row in roots.values())) <= closure <= authorities
    assert "behavior_core.admit.hash.module" not in closure and "behavior_core.admit.hash.module_v2" not in closure
    for label, exit_code, marker in (
        ("combined-identity-kernel", 0, f"Fresh default kernel accepted {len(ROLES)} roots"),
        ("combined-identity-wrong-proof", 1, "declaration type mismatch, 'ConstructedModulePreimages.exactPublicAdmissionWithPreimages'"),
    ):
        receipt = json.loads(files[f"proof/logs/{label}.json"])
        log = files[f"proof/logs/{label}.log"]
        assert receipt["exit"] == exit_code and receipt["log"] == binding(log) and marker.encode() in log


if __name__ == "__main__":
    files = read_archive()
    verify_capture(files)
    verify_mount(files)
    verify_replay(files)
    print("Verified both actual module encoders, joined public construction and ten fresh Lean roots.")
