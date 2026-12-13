"""Verify the independently published source, proof receipts and comparisons."""

import hashlib
import io
import json
import lzma
from pathlib import Path
import re
import tarfile

FORMAT = "core038.wire-decoder-entry546.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage546.tar.xz.part{slot:02d}"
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

    def json_file(path):
        return json.loads(files[path])

    route_dirs = ("decoder-route", "decoder-dispatch", "strict-decoder")
    labels = ("DecoderRoute546", "DecoderDispatch546", "StrictDecoder546", "VersionSelector546")
    source_paths = ("crates/behavior-core/src/admit/mod.rs", "crates/behavior-core/src/wire.rs")
    outcomes = {}
    for case, label, expected in zip((*route_dirs, "version-selector"), labels, (2, 2, 0, 0), strict=True):
        base = case + "/"
        trial = json_file(base + "subject.json")
        scope = json_file(base + "scope.json")
        result = json_file(base + "result.json")
        receipt = json_file(base + label + "-receipt.json")
        raw = files[base + label + ".llbc"]
        assert binding(raw) == result["ir"] == receipt["intermediate"]
        assert scope["trial"] == result["trial"] == trial and result["exit"] == expected
        assert receipt["input_tree"] == trial["tree"] and receipt["exit"] == 0
        ir = json.loads(raw)
        assert not ir["has_errors"]
        translation = ir["translated"]
        options = translation["options"]
        owners = ["crate::admit::admit"] if case in route_dirs else ["crate::wire::find_module_decoder"]
        assert options["start_from"] == owners and options["opaque"] == scope["opaque"]
        assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
        for source_path, archive_path in zip(source_paths, ("admit.rs", "wire.rs"), strict=True):
            if case == "version-selector" and archive_path == "admit.rs":
                continue
            [source] = [row for row in translation["files"] if row and row["crate_name"] == "behavior_core"
                        and row["name"].get("Local") == source_path]
            exact = files[base + archive_path]
            assert exact == source["contents"].encode()
            pin = scope["exact_sources"][source_path] if case in route_dirs else scope["exact_source"]
            assert binding(exact) == pin["binding"]
            assert hashlib.sha1(f"blob {len(exact)}\0".encode() + exact).hexdigest() == pin["blob"]
        if case in route_dirs:
            native = json_file(base + "native/native-result.json")
            profile = json_file(base + "native/profile-result.json")
            versions = json_file(base + "native/version-result.json")
            assert native["subject"] == profile["trial"] == versions["trial"] == trial
            assert native["graphs"] == 65536 and native["graph_run"]["exit"] == 0
            assert sum(row["cases"] for row in native["matrices"].values()) == 1752
            assert all(row["run"]["exit"] == 0 for row in native["matrices"].values())
            first, second = list(profile["native"].values())
            assert first["observation"] == second["observation"] and len(second["observation"]) == 5
            first, second = list(versions["native"].values())
            assert first["observation"] == second["observation"] and len(second["observation"]) == 28
            for role, record in versions["native"].items():
                version_log = files[base + f"native/receipts/{role}-versions.jsonl"]
                assert record["run"]["exit"] == 0 and record["run"]["log"] == binding(version_log)
                assert [json.loads(line) for line in version_log.splitlines()] == record["observation"]
            outcomes[case] = trial["tree"]

    route_failure = files["decoder-route/DirectDecoderRoute546.stdout"]
    dispatch_failure = files["decoder-dispatch/DirectDecoderDispatch546.stdout"]
    assert b"promoted_const" in route_failure and b"Could not match the contexts" in route_failure
    assert b"Could not match the contexts" in dispatch_failure and b"promoted_const" not in dispatch_failure
    strict = "strict-decoder/"
    for name in ("TypesExternal", "Types", "FunsExternal", "Funs"):
        raw_name = name + ("_Template" if name.endswith("External") else "") + ".lean"
        original = files[strict + "generated/" + raw_name]
        assert binding(original) == json_file(strict + "result.json")["products"][raw_name]
        mounted = json_file(strict + f"lean/logs/{name}-mapped-option.json")
        altered = files[strict + f"lean/project/DirectStrictDecoder546/{name}.lean"]
        assert mounted["exit"] == 0 and mounted["source"] == binding(altered)
        if name == "Funs":
            assert b"def wire.decode_module\n" in altered
            assert b"def wire.decode_strict_command_module\n" in altered
            assert b"def wire.checked_wire_lengths\n" in altered
            assert b"axiom " not in altered and b"sorry" not in altered
        if name == "FunsExternal":
            assert b"axiom core.option.Option.ok_or_else" in original
            assert b"axiom core.option.Option.ok_or_else" not in altered
            assert b"def core.option.Option.ok_or_else" in altered
    for name, code, marker in (
        ("boundary-fresh-replay", 0, b"Fresh default kernel accepted 8 roots"),
        ("boundary-rejected-replay", 1, b"declaration type mismatch"),
        ("ReboundHeaderProof", 1, b"find_module_decoder"),
    ):
        receipt = json_file(strict + "lean/logs/" + name + ".json")
        log = files[strict + "lean/logs/" + name + ".log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    control = json_file(strict + "lean/header-control.json")
    emitted = files[strict + "lean/project/DirectStrictDecoder546/Funs.lean"]
    assert control["emitted_source"] == binding(emitted)
    assert emitted.count(control["before"].encode()) == 1
    assert control["mutant"] == binding(files[strict + "lean/project/ReboundHeaderGate.lean"])
    assert control["after"].encode() in files[strict + "lean/project/ReboundHeaderGate.lean"]
    assert (folder / "strict-decoder.patch").read_bytes() == files[strict + "decoder-route.patch"]
    quality = json_file("quality/status.json")
    assert quality["subject"]["tree"] == json_file("decoder-route/subject.json")["base_tree"]
    return {"trials": outcomes, "native_reports_per_trial": 67293, "text_controls_per_trial": 28,
            "lean_roots": 8, "predecessor_quality_at_capture": quality["stage"]}


if __name__ == "__main__":
    import sys

    print(json.dumps(verify(Path(sys.argv[1]))))
