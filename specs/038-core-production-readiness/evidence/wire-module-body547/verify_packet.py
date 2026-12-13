"""Verify the source bindings, native equivalence and proof receipts for stage 547."""

import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.wire-module-body547.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage547.tar.xz.part{slot:02d}"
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
            assert member.isfile() and member.name not in files and member.size <= 16 * 1024**2
            files[member.name] = data = tar.extractfile(member).read()
            assert binding(data) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files


def verify(folder):
    files = load_bytes(folder)

    def record(path):
        return json.loads(files[path])

    scopes = {
        "module-body": ("ModuleBody547", 2),
        "module-reads": ("ModuleReads547", 2),
        "module-scoped": ("ModuleScoped547", 2),
        "module-assembly": ("ModuleAssembly547", 0),
        "reads-helper": ("ReadsHelper547", 0),
    }
    subjects = {}
    for role, (label, exit_code) in scopes.items():
        base = f"{role}/"
        trial = record(base + "subject.json")
        scope = record(base + "scope.json")
        receipt = record(base + f"{label}-receipt.json")
        result = record(base + "result.json")
        assert trial == scope["trial"] == result["trial"]
        assert receipt["input_tree"] == trial["tree"] and receipt["exit"] == 0
        assert receipt["intermediate"] == result["ir"] and result["exit"] == exit_code
        subjects[role] = trial
        root = "crate::wire::decode_module_read_block" if role == "reads-helper" else "crate::admit::admit"
        assert scope["start_from"] == [root]
        for path, leaf in (
            ("crates/behavior-core/src/wire.rs", "wire.rs"),
            ("crates/behavior-core/src/admit/mod.rs", "admit.rs"),
        ):
            if role == "reads-helper" and leaf == "admit.rs":
                continue
            pin = scope["exact_source"] if role == "reads-helper" else scope["exact_sources"][path]
            source = files[base + leaf]
            assert binding(source) == pin["binding"]
            assert hashlib.sha1(f"blob {len(source)}\0".encode() + source).hexdigest() == pin["blob"]
            ir_file = base + f"{label}.llbc"
            if ir_file in files:
                assert binding(files[ir_file]) == result["ir"]
                ir = record(ir_file)
                assert not ir["has_errors"]
                translation = ir["translated"]
                options = translation["options"]
                assert options["start_from"] == [root] and options["opaque"] == scope["opaque"]
                assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
                [extracted] = [entry for entry in translation["files"] if entry and
                               entry["crate_name"] == "behavior_core" and entry["name"].get("Local") == path]
                assert extracted["contents"].encode() == source
        if exit_code:
            assert b"Could not match the contexts" in files[base + f"Direct{label}.stdout"]
        for name, digest in result["products"].items():
            path = base + f"generated/{name}"
            if path in files:
                assert binding(files[path]) == digest
    assert subjects["module-body"]["base_tree"] == "fd73148b2a5c28d9fdb1cd9a63ce5f61ec35d3ae"
    assert subjects["module-reads"]["base_tree"] == subjects["module-body"]["tree"]
    assert subjects["module-assembly"]["base_tree"] == subjects["module-reads"]["tree"]
    assert subjects["module-reads"]["tree"] == subjects["module-scoped"]["tree"] == subjects["reads-helper"]["tree"]

    previous_complete = None
    previous_focused = None
    for role in ("module-body", "module-reads", "module-assembly"):
        base = f"{role}/native/"
        native = record(base + "native-result.json")
        order = record(base + "module-order-result.json")
        profile = record(base + "profile-result.json")
        assert native["subject"] == order["trial"] == profile["trial"] == subjects[role]
        assert native["graphs"] == 65536 and native["graph_run"]["exit"] == 0
        assert sum(row["cases"] for row in native["matrices"].values()) == 1752
        assert all(row["run"]["exit"] == 0 for row in native["matrices"].values())
        first, second = list(profile["native"].values())
        assert first["observation"] == second["observation"] and len(second["observation"]) == 5
        first, second = list(order["native"].values())
        assert first["observation"] == second["observation"] and len(second["observation"]) == 104
        for variant, outcome in order["native"].items():
            log = files[base + f"receipts/{variant}-module-order.jsonl"]
            assert outcome["run"]["exit"] == 0 and outcome["run"]["log"] == binding(log)
            assert outcome["observation"] == [json.loads(line) for line in log.splitlines()]
        complete = (native["graph_run"]["log"],
                    {label: row["run"]["log"] for label, row in native["matrices"].items()})
        if previous_complete is not None:
            assert complete == previous_complete and second["observation"] == previous_focused
        previous_complete = complete
        previous_focused = second["observation"]

    base = "reads-helper/lean/"
    for name in ("TypesExternal", "Types", "FunsExternal", "Funs"):
        mounted = record(base + f"logs/{name}-mounted.json")
        assert mounted["exit"] == 0
        assert mounted["source"] == binding(files[base + f"project/DirectReadsHelper547/{name}.lean"])
    reads = record(base + "logs/ModuleReadBlock-bind.json")
    assert reads["exit"] == 0 and reads["source"] == binding(files[base + "project/ModuleReadBlock.lean"])
    for label, expected, marker in (
        ("reads-fresh-replay", 0, b"Fresh default kernel accepted 3 roots"),
        ("reads-rejected-replay", 1, b"declaration type mismatch, 'ModuleReadBlock.exact'"),
    ):
        log = files[base + f"logs/{label}.log"]
        receipt = record(base + f"logs/{label}.json")
        assert receipt["exit"] == expected and receipt["log"] == binding(log) and marker in log
    assembly = "module-assembly/lean/"
    for name in ("TypesExternal", "Types", "FunsExternal", "Funs"):
        mounted = record(assembly + f"logs/{name}-escaped-diagnostic.json")
        source = files[assembly + f"project/DirectModuleAssembly547/{name}.lean"]
        assert mounted["exit"] == 0 and mounted["source"] == binding(source)
    boundary = record(assembly + "logs/ModuleAssemblyBoundary.json")
    assert boundary["exit"] == 0
    assert boundary["source"] == binding(files[assembly + "project/ModuleAssemblyBoundary.lean"])
    for label, expected, marker in (
        ("assembly-fresh-replay", 0, b"Fresh default kernel accepted 3 roots"),
        ("assembly-rejected-replay", 1, b"declaration type mismatch, 'ModuleAssemblyBoundary.firstCommandError'"),
    ):
        log = files[assembly + f"logs/{label}.log"]
        receipt = record(assembly + f"logs/{label}.json")
        assert receipt["exit"] == expected and receipt["log"] == binding(log) and marker in log
    quality = record("quality/status.json")
    assert quality["tree"] == "71b9b94c40add89303002bf015da0e46ad2aa6db"
    assert quality["workspace_tests"] == {"passed": 1797, "ignored": 29, "failed": 0}
    assert quality["log"] == binding(files["quality/canonical.log"])
    if "canonical_result" in quality:
        canonical = quality["canonical_result"]
        assert canonical["subject"]["tree"] == quality["tree"]
        assert canonical["subject"]["commit"] == quality["commit"]
        assert len(canonical["steps"]) == 13
        assert files["quality/canonical.log"].rstrip().endswith(b"gates: OK")
    print("Three source trials preserved 67,293 reference admission reports and 104 focused cases each.")
    print("The extracted read block passed three fresh-kernel roots and the rejected substitution control.")
    print("The assembly profile and first-refusal boundaries passed three fresh-kernel roots.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
