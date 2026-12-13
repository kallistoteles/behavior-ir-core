"""Verify the source bindings and composed proof receipts for stage 551."""

import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.ordered-list551.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage551.tar.xz.part{slot:02d}"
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

    def record(name):
        return json.loads(files[name])

    location = "crates/behavior-core/src/wire.rs"
    subjects = {}
    for role, label, expected, version in (
        ("list-decoder", "WireListDecoder551", 2, "original"),
        ("list-ordered", "OrderedListDecoder551", 0, "candidate"),
    ):
        base = f"{role}/"
        subject = record(base + "subject.json")
        scope = record(base + "scope.json")
        result = record(base + "result.json")
        capture = record(base + f"{label}-receipt.json")
        emission = record(base + f"Direct{label}-receipt.json")
        assert result["trial"] == scope["trial"] == subject and result["exit"] == emission["exit"] == expected
        assert capture["input_tree"] == subject["tree"] and capture["exit"] == 0
        raw = files[base + f"{label}.llbc"]
        assert binding(raw) == result["ir"] == capture["intermediate"]
        ir = json.loads(raw)
        assert not ir["has_errors"]
        translation = ir["translated"]
        options = translation["options"]
        assert options["start_from"] == ["crate::wire::decode_list"] and options["opaque"] == []
        assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
        [source] = [row for row in translation["files"]
                    if row and row["crate_name"] == "behavior_core" and row["name"].get("Local") == location]
        rust = files[f"{version}/{location}"]
        assert source["contents"].encode() == rust
        assert binding(rust) == scope["exact_sources"][location]["binding"] == subject["source"]["binding"]
        assert hashlib.sha1(f"blob {len(rust)}\0".encode() + rust).hexdigest() == subject["source"]["blob"]
        for path, digest in result["products"].items():
            assert binding(files[base + "generated/" + path]) == digest
        subjects[version] = subject
    assert subjects["original"]["tree"] == "4d83d67745aee32bc76a52f053634beb4f5ae5f1"
    assert subjects["candidate"]["base_tree"] == subjects["original"]["tree"]
    assert subjects["candidate"]["tree"] == "d5700c0ecc138a5844cc7483d35c69566b473240"
    assert b"could not find the information for item 'collect'" in files["list-decoder/DirectWireListDecoder551.stdout"]
    emitted = files["list-ordered/generated/Funs.lean"]
    assert b"def wire.decode_list\n" in emitted and b"def wire.decode_list_loop.body\n" in emitted
    assert (folder / "ordered-list.patch").read_bytes() == files["ordered-list.patch"]

    for module in ("TypesExternal", "Types", "FunsExternal", "Funs"):
        compiled = record(f"lean/logs/{module}-mounted.json")
        source = files[f"lean/project/DirectOrderedListDecoder551/{module}.lean"]
        assert compiled["exit"] == 0 and compiled["source"] == binding(source)
    for module, label in (
        ("OrderedListDecoder", "OrderedListDecoder-checked-order"),
        ("OrderedListDecoderChecks", "OrderedListDecoderChecks"),
    ):
        compiled = record(f"lean/logs/{label}.json")
        assert compiled["exit"] == 0 and compiled["source"] == binding(files[f"lean/project/{module}.lean"])
    axioms = record("lean/axioms.json")
    assert set(axioms) == {"OrderedListDecoder.nextItem", "OrderedListDecoder.exact", "OrderedListDecoder.exactFirstRefusal"}
    assert "wire.decode_list" not in set(axioms["OrderedListDecoder.exact"])
    for label, code, message in (
        ("list-fresh-replay", 0, b"Fresh default kernel accepted 3 roots"),
        ("list-rejected-replay", 1, b"declaration type mismatch, 'OrderedListDecoder.exactFirstRefusal'"),
    ):
        receipt = record(f"lean/logs/{label}.json")
        log = files[f"lean/logs/{label}.log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and message in log

    before = record("original/native-result.json")
    after = record("native/native-result.json")
    assert before["subject"] == subjects["original"] and after["subject"] == subjects["candidate"]
    assert before["graphs"] == after["graphs"] == 65536
    assert before["graph_run"]["log"] == after["graph_run"]["log"]
    assert before["graph_run"]["exit"] == after["graph_run"]["exit"] == 0
    assert before["matrices"].keys() == after["matrices"].keys()
    assert sum(result["cases"] for result in after["matrices"].values()) == 1752
    for name in after["matrices"]:
        actual = after["matrices"][name]
        previous = before["matrices"][name]
        assert actual["cases"] == previous["cases"] and actual["run"]["exit"] == previous["run"]["exit"] == 0
        assert actual["run"]["log"] == previous["run"]["log"]
    focused = record("native/list-first-error-result.json")
    assert focused["subject"] == subjects["candidate"] and focused["cases"] == 65
    assert focused["fixture"] == binding(files["native/list_first_error.rs"])
    raw = files["native/receipts/ordered-list-first-error.jsonl"]
    assert files["native/receipts/assembly-list-first-error.jsonl"] == raw
    for role in ("assembly", "ordered"):
        assert focused["results"][role]["run"]["exit"] == 0
        assert focused["results"][role]["run"]["log"] == binding(raw)
    lines = [json.loads(line) for line in raw.splitlines()]
    assert len(lines) == len({row["case"] for row in lines}) == 65
    print("Verified three ordered-list theorem roots, rejected substitution, 67,288 reference reports and 65 focused cases.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
