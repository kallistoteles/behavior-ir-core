"""Verify the exact profile gate, in-memory admission composition and native results."""

import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.profile-admission603.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage603.tar.xz.part{slot:02d}"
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
    owner = "DirectProfileScanLoop601"
    assert load("previous/remote-readback.json")["commit"] == "9c5167dc5dd0b832095177ff1cad985b4eed37bd"
    assert subject == scope["trial"] == emitted["trial"] and emitted["exit"] == 0
    assert subject["tree"] == "231f1479bb3bc6ebe5558198168d2d570a0b8ade"
    assert subject["base_tree"] == "545ef354b28814a26f523f8528481150fa7046f4"
    assert scope["start_from"] == ["crate::admit::validate_wire_profile", "crate::admit::has_command_effects", "crate::admit::admit_wire"]
    source = subject["source"]["path"]
    rust = files["source/" + source]
    assert source == "crates/behavior-core/src/admit/mod.rs"
    assert binding(rust) == scope["exact_sources"][source]["binding"] == subject["source"]["binding"]
    assert hashlib.sha1(f"blob {len(rust)}\0".encode() + rust).hexdigest() == subject["source"]["blob"]
    receipt = load(owner + "-receipt.json")
    assert receipt["exit"] == 0 and receipt["stop"] is None and receipt["stdout"] == binding(files[owner + ".stdout"])
    earlier_owner = "DirectProfilePublicModule600"
    earlier = load("earlier/result.json")
    earlier_receipt = load("earlier/" + earlier_owner + "-receipt.json")
    earlier_stdout = files["earlier/" + earlier_owner + ".stdout"]
    assert earlier["trial"]["tree"] == subject["base_tree"] and earlier["exit"] == earlier_receipt["exit"] == 2
    assert earlier_receipt["stdout"] == binding(earlier_stdout) and b"could not find the information for item 'any'" in earlier_stdout
    mount = load("lean/mount.json")
    for module, pair in mount.items():
        raw = module + ("_Template" if module.endswith("External") else "") + ".lean"
        assert binding(files["generated/" + raw]) == emitted["products"][raw] == pair["original"]
        assert binding(files[f"lean/project/{owner}/{module}.lean"]) == pair["mounted"]
    transparent = {"admit.has_command_effects", "admit.has_command_effects_loop", "admit.AdmissionResult.failed",
                   "admit.validate_wire_profile", "admit.validate_command_wire_limits", "admit.admit_wire", "wire.checked_wire_lengths"}
    for name in transparent:
        assert ("crate::" + name.replace(".", "::")) not in scope["opaque"]
        assert f"def {name}\n".encode() in files["generated/Funs.lean"]
    roots = load("lean/axioms.json")
    assert set(roots) == {"ProfileScan.exactLoop", "ProfileScan.exact", "ProfileGate.exact", "LegacyProfileDiagnostic.exact",
                          "ProfileAdmission.earlyRefusal", "ProfileAdmission.exact"}
    axioms = set().union(*map(set, roots.values()))
    assert axioms.isdisjoint(transparent | {"admit.AdmissionError.new", "sorryAx",
                                            "core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.any"})
    for name, code, marker in (
        ("profile-admission-fresh-replay", 0, b"Fresh default kernel accepted 6 roots"),
        ("profile-admission-invalid-proof", 1, b"declaration type mismatch, 'ProfileAdmission.exact'"),
        ("profile-admission-inverted-emission", 1, "⊢ false = true".encode()),
    ):
        receipt = load(f"lean/logs/{name}.json")
        log = files[f"lean/logs/{name}.log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    replayed = {line.removeprefix("Declared axiom in closure ")
                for line in files["lean/logs/profile-admission-fresh-replay.log"].decode().splitlines()
                if line.startswith("Declared axiom in closure ")}
    assert replayed == axioms
    for module in ("ProfileScan", "ProfileGate", "LegacyProfileDiagnostic", "ProfileAdmission"):
        prefix = f"lean/logs/{module}-public"
        source_binding = binding(files[f"lean/project/{module}.lean"])
        compiled = [load(path) for path in files if path.startswith(prefix) and path.endswith(".json")]
        assert any(receipt["exit"] == 0 and receipt["source"] == source_binding for receipt in compiled)
    native = load("native/profile-result.json")
    assert (native["cases"], native["profiles"], native["complete_reports"]) == (141, 3, 423)
    assert native["driver"] == binding(files["native/profile_observations.rs"])
    assert native["arms"]["candidate"]["subject"] == subject
    assert native["arms"]["baseline"]["subject"]["tree"] == subject["base_tree"]
    baseline = files["native/receipts/baseline-profile-observations.jsonl"]
    candidate = files["native/receipts/candidate-profile-observations.jsonl"]
    assert baseline == candidate
    for arm in native["arms"].values():
        assert arm["run"]["exit"] == 0 and arm["run"]["log"] == binding(candidate)
    seen = set()
    diagnostic = "commands require the explicit 0.8 semantic profile"
    for row in map(json.loads, candidate.splitlines()):
        seen.add((row["actions"], row["placement"]))
        assert row["command"]["ok"] is True
        assert row["legacy_declared"]["ok"] is False and row["legacy_declared"]["errors"][0]["message"] == diagnostic
        assert row["legacy_scanned"]["ok"] == (row["placement"] is None)
        if row["placement"] is not None:
            assert row["legacy_scanned"]["errors"][0]["message"] == diagnostic
    assert seen == {(size, index) for size in (0, 1, 8, 128) for index in (None, *range(size))}
    regression = load("native/native-result.json")
    assert regression["subject"] == subject and regression["graphs"] == 65536 and regression["graph_run"]["exit"] == 0
    assert sum(matrix["cases"] for matrix in regression["matrices"].values()) == 1752
    assert all(matrix["run"]["exit"] == 0 for matrix in regression["matrices"].values())
    clippy = load("native/receipts/locked-clippy.json")
    assert clippy["exit"] == 0 and clippy["log"] == binding(files["native/receipts/locked-clippy.log"])
    assert "-D" in clippy["argv"] and "warnings" in clippy["argv"]
    print("Verified profile source correspondence, six fresh roots and 423 native admission reports.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
