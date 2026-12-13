"""Verify the public text admission and exact profile gate correspondence and native results."""

import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.profiled-public-wire604.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage604.tar.xz.part{slot:02d}"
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
    owner = "DirectPublicProfileLoop602"
    assert load("previous/remote-readback.json")["commit"] == "ca7d22c8be8423207c734624a95b1a08c6ce0af0"
    assert subject == scope["trial"] == emitted["trial"] and emitted["exit"] == 0
    assert subject["tree"] == "231f1479bb3bc6ebe5558198168d2d570a0b8ade"
    assert scope["start_from"] == ["crate::admit::admit", "crate::admit::validate_command_wire_limits"]
    assert set(scope["exact_sources"]) == {"crates/behavior-core/src/admit/mod.rs", "crates/behavior-core/src/wire.rs"}
    for path, source in scope["exact_sources"].items():
        raw = files["source/" + path]
        assert binding(raw) == source["binding"]
        assert hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() == source["blob"]
    receipt = load(owner + "-receipt.json")
    assert receipt["exit"] == 0 and receipt["stop"] is None
    assert receipt["stdout"] == binding(files[owner + ".stdout"])
    for module, pair in load("lean/mount.json").items():
        raw = module + ("_Template" if module.endswith("External") else "") + ".lean"
        assert binding(files["generated/" + raw]) == emitted["products"][raw] == pair["original"]
        assert binding(files[f"lean/project/{owner}/{module}.lean"]) == pair["mounted"]
    transparent = {
        "admit.admit", "admit.admit_wire", "admit.decode", "admit.validate_wire_profile",
        "admit.has_command_effects", "admit.has_command_effects_loop",
        "admit.validate_command_wire_limits", "wire.checked_wire_lengths",
        "wire.decode_module", "wire.decode_strict_command_module", "wire.decode_module_body",
        "wire.decode_module_actions", "wire.decode_module_read_block",
    }
    for name in transparent:
        assert "crate::" + name.replace(".", "::") not in scope["opaque"]
        assert f"def {name}\n".encode() in files["generated/Funs.lean"]
    roots = load("lean/axioms.json")
    assert set(roots) == {
        "ProfileScan.exact", "LegacyProfileDiagnostic.exact", "ProfileAdmission.exactGate",
        "ProfileAdmission.earlyRefusal", "PublicWireModule.exact", "ProfiledPublicWire.exact",
    }
    axioms = set().union(*map(set, roots.values()))
    permitted = set().union(*(
        set(axioms) for prior in ("profile", "decoder")
        for axioms in load(f"previous/{prior}-axioms.json").values()
    ))
    assert axioms <= permitted and axioms.isdisjoint(transparent | {"sorryAx", "admit.AdmissionError.new"})
    for name, code, marker in (
        ("profiled-public-wire-fresh-replay", 0, b"Fresh default kernel accepted 6 roots"),
        ("profiled-public-wire-invalid-proof", 1, b"declaration type mismatch, 'ProfiledPublicWire.exact'"),
        ("profiled-public-wire-wrong-text", 1, b'wire.decode_module (toStr "$"'),
    ):
        receipt = load(f"lean/logs/{name}.json")
        log = files[f"lean/logs/{name}.log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    replayed = {line.removeprefix("Declared axiom in closure ")
                for line in files["lean/logs/profiled-public-wire-fresh-replay.log"].decode().splitlines()
                if line.startswith("Declared axiom in closure ")}
    assert replayed == axioms
    for module in ("PublicWireModule", "ProfileAdmission", "ProfiledPublicWire"):
        prefix = f"lean/logs/{module}-public"
        source_binding = binding(files[f"lean/project/{module}.lean"])
        compiled = [load(path) for path in files if path.startswith(prefix) and path.endswith(".json")]
        assert any(receipt["exit"] == 0 and receipt["source"] == source_binding for receipt in compiled)
    native = load("native/public-dispatch-result.json")
    assert (native["observations"], native["refusals"], native["accepted"]) == (16, 11, 5)
    assert native["driver"] == binding(files["native/read_observations.rs"])
    assert native["corpus"] == binding(files["native/public-dispatch-corpus.json"])
    assert native["arms"]["candidate"]["subject"] == subject
    assert native["arms"]["baseline"]["subject"]["tree"] == subject["base_tree"]
    baseline = files["native/receipts/baseline-public-dispatch.jsonl"]
    candidate = files["native/receipts/candidate-public-dispatch.jsonl"]
    assert baseline == candidate
    for arm in native["arms"].values():
        assert arm["run"]["exit"] == 0 and arm["run"]["log"] == binding(candidate)
    rows = list(map(json.loads, candidate.splitlines()))
    assert len({row["name"] for row in rows}) == 16
    assert sum(row["admission"]["ok"] for row in rows) == 5
    print("Verified exact public wire and profile correspondence, six fresh roots and 16 native observations.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
