"""Verify the independent native lifecycle identity oracle and exact join diagnostic."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile


def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def unpack(root):
    index = json.loads((root / "archive-index.json").read_bytes())
    assert index["format"] == "core038.lifecycle-identity404.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage404.tar.xz.part{number:02}"
        part = (root / item["name"]).read_bytes()
        assert 0 < len(part) <= 45_000 and binding(part) == item["binding"]
        payload.extend(part)
    assert binding(payload) == index["archive"] and len(payload) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=BytesIO(payload), mode="r:xz") as archive:
        for member in archive:
            path = PurePosixPath(member.name)
            assert member.isfile() and member.size <= 32 * 1024**2
            assert not path.is_absolute() and ".." not in path.parts
            assert member.name not in files and member.name in index["files"]
            files[member.name] = archive.extractfile(member).read()
            assert binding(files[member.name]) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files


def verify(root):
    files = unpack(root)

    def read(name):
        return json.loads(files[name])

    plan = read("native/identity-result.json")
    assert plan["release_tree"] == "6380aa7156439f62404ac45faeab2ddeb52e4929"
    assert plan["candidate_tree"] == "df4a48f86a4ced29d79b7fc19e15fb1d05d953b3"
    assert plan["corpus"] == binding(files["native/corpus.json"])
    assert plan["observations"]["release"]["executable"] != plan["observations"]["candidate"]["executable"]
    assert files["native/release.jsonl"] == files["native/candidate.jsonl"]
    for role, subject, prior in (
        ("release", plan["release_tree"], "frozen-release.json"),
        ("candidate", plan["candidate_tree"], "frozen-candidate.json"),
    ):
        frozen = read("native/" + prior)
        pin = plan["observations"][role]
        assert frozen["tree"] == subject and frozen["library"] == pin["library"]
        assert pin["link"]["exit"] == pin["run"]["exit"] == 0
        assert pin["run"]["log"] == binding(files[f"native/{role}.jsonl"])
        assert pin["link"]["log"] == binding(files[f"native/{role}-lifecycle_identity_observations-compile.log"])
    cases = read("native/corpus.json")
    output = [json.loads(row) for row in files["native/release.jsonl"].splitlines()]
    stats = dict(modules=len(cases), accepted_modules=0, refused_modules=0, creation_hashes=0, removal_hashes=0,
                 order_controls=0, domain_controls=0, count_controls=0, empty_creations=0)

    def frame(name):
        payload = name.encode("utf-8")
        return len(payload).to_bytes(4, "big") + payload

    create = b"behavior.effect.create.v1\0"
    remove = b"behavior.effect.remove.v1\0"
    recomputed = []
    for case, evidence in zip(cases, output, strict=True):
        assert case["path"] == evidence["path"]
        if "refusal" in evidence:
            assert not case["path"].startswith("positive-")
            stats["refused_modules"] += 1
            continue
        stats["accepted_modules"] += 1
        source = json.loads(case["text"])
        names = {row["name"]: [field["name"] for field in row["fields"]] for row in source["entities"]}
        assert {item["name"] for item in evidence["actions"]} == {item["name"] for item in source["actions"]}
        for action in evidence["actions"]:
            [definition] = [item for item in source["actions"] if item["name"] == action["name"]]
            assert [item["entity"] for item in action["creates"]] == [row["create"] for row in definition["effects"] if "create" in row]
            assert [item["parameter"] for item in action["removes"]] == [row["remove"] for row in definition["effects"] if "remove" in row]
            for item in action["creates"]:
                pairs = item["fields"]
                assert [name for name, _ in pairs] == names[item["entity"]]
                seed = bytes(item["identity"])
                assert len(seed) == 32 and all(len(value) == 32 for _, value in pairs)
                head = frame(item["entity"]) + seed
                count = len(pairs).to_bytes(4, "big")
                rows = [frame(name) + bytes(value) for name, value in pairs]
                body = head + count + b"".join(rows)
                actual = bytes(item["hash"])
                assert sha256(create + body).digest() == actual
                assert sha256(remove + body).digest() != actual
                assert sha256(create + head + (len(pairs)+1).to_bytes(4, "big") + b"".join(rows)).digest() != actual
                if len(rows) > 1:
                    assert sha256(create + head + count + b"".join(rows[::-1])).digest() != actual
                    stats["order_controls"] += 1
                stats["empty_creations"] += not pairs
                stats["creation_hashes"] += 1
                stats["domain_controls"] += 1
                stats["count_controls"] += 1
                recomputed.append(dict(path=case["path"], action=action["name"], kind="create",
                                       preimage=body.hex(), digest=actual.hex()))
            for item in action["removes"]:
                body = frame(item["parameter"])
                actual = bytes(item["hash"])
                assert sha256(remove + body).digest() == actual and sha256(create + body).digest() != actual
                stats["removal_hashes"] += 1
                stats["domain_controls"] += 1
                recomputed.append(dict(path=case["path"], action=action["name"], kind="remove",
                                       preimage=body.hex(), digest=actual.hex()))
    assert stats == plan["summary"] == dict(modules=184, accepted_modules=35, refused_modules=149, creation_hashes=39,
                                         removal_hashes=4, order_controls=30, domain_controls=43, count_controls=39,
                                         empty_creations=4)
    assert recomputed == read("native/expected.json")
    variants = {(row["path"], row["action"]): row["digest"] for row in recomputed}
    for width in (0, 1, 2, 7, 16, 32, 64):
        for direction in (0, 1):
            assert variants[(f"positive-{width}-{direction}-0", "open_account")] == variants[
                (f"positive-{width}-{direction}-1", "open_account")]
        assert (variants[(f"positive-{width}-0-0", "open_account")] ==
                variants[(f"positive-{width}-1-0", "open_account")]) == (width < 2)
    result = read("join/result.json")
    acquisition = read("join/whole-acquisition-receipt.json")
    run = read("join/Lifecycle399-receipt.json")
    assert result["source"]["tree"] == "6369c4f861ddc2ee15881be7405a3decc982068b"
    assert result["exit"] == run["exit"] == 2 and acquisition["exit"] == 0 and result["products"] == {}
    for stream in ("stdout", "stderr"):
        assert run[stream] == binding(files[f"join/Lifecycle399.{stream}"])
    assert b"InterpJoin.ml, line 1571" in files["join/Lifecycle399.stdout"]
    assert b"lines 2148:16-2167:17" in files["join/Lifecycle399.stdout"]
    assert result["input"] == binding(files["join/Lifecycle399.llbc"]) == acquisition["intermediate"]
    captured = read("join/Lifecycle399.llbc")
    assert captured["has_errors"] is False
    options = captured["translated"]["options"]
    assert options["start_from"] == ["crate::admit::typecheck::lifecycle"]
    assert options["opaque"] == ["crate::admit::typecheck::_::expr", "crate::pretty::text"]
    assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    return {"native_identity_comparison": stats, "whole_lifecycle_translation": "join-refused"}


if __name__ == "__main__":
    print(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent))
