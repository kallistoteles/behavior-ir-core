"""Verify competing writer results and their original WAL products."""

from hashlib import sha256
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.wal-competing-writers573.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir",
          "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage573.tar.xz.part{slot:02d}"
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
            assert member.isfile() and path.as_posix() not in files and member.size <= 16 * 1024**2
            files[member.name] = data = tar.extractfile(member).read()
            assert binding(data) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files


def verify(folder):
    files = load_bytes(folder)

    def load(name):
        return json.loads(files[name])

    build = load("build.json")
    profile = load("profile.json")
    result = load("result.json")
    assert result["source"] == build["source"] == {"commit": profile["subject_commit"], "tree": profile["subject_tree"]}
    assert result["filesystem"] == profile["mount"]
    assert result["fixture_publication"] == profile["fixture_publication"]
    assert build["exit"] == 0 and build["log"] == binding(files["build.log"])
    consumed = load("resident-endpoints.json")["arms"]["candidate"]
    assert consumed["tree"] == profile["subject_tree"] and consumed["libraries"] == build["libraries"]
    for path, digest in build["harness"].items():
        assert binding(files[path]) == digest
    fixture = load("fixture/fault-outcomes.json")["outcomes"]["before-support"]
    assert fixture["native_receipt"] == "ABSENT" and fixture["before"] == fixture["after"]
    expected = load("reference.json")
    assert expected == load("reference.stdout") and not files["reference.stderr"]
    assert expected["a"] == load("fixture/expected.json")
    assert expected["a"]["parent"] == expected["b"]["parent"] and expected["a"]["head"] != expected["b"]["head"]
    assert list(result["trials"]) == ["a-before-b", "b-before-a", "simultaneous"] == profile["scopes"]
    event = "journal-00000000000000000009.json"
    supports = {role: f"operation-wal573-writer-{role}.json" for role in ("a", "b")}
    trusted_db = None
    for schedule, row in result["trials"].items():
        prefix = "runs/" + schedule + "/"
        assert row == load(prefix + "result.json")
        winner = row["winner"]
        loser = "b" if winner == "a" else "a"
        if schedule != "simultaneous":
            assert schedule.startswith(winner)
        assert row["writers"][winner] == {"writer": winner, "outcome": "applied", "history": expected[winner]["head"]}
        assert row["writers"][loser] == {"writer": loser, "outcome": "conflict", "code": "STATE_CONFLICT"}
        for role, name in supports.items():
            assert files[prefix + role + ".ready"] == b"MARK before-cas\n"
            assert not files[prefix + role + ".stderr"]
            assert load(prefix + role + ".stdout") == row["writers"][role]
            payload = files[prefix + "published/" + name]
            support = json.loads(payload)
            assert support["parent"] == expected[role]["parent"]
            assert support["observation"] == expected[role]["expected_response"]
            assert binding(payload) == row["published"][name]
        original, supported, published = (row[key] for key in ("origin", "both_supports", "published"))
        assert original == fixture["after"]
        assert supported.keys() - original.keys() == set(supports.values())
        assert published.keys() - supported.keys() == {event}
        assert all(published[name] == digest for name, digest in supported.items())
        assert all(supported[name] == digest for name, digest in original.items())
        accepted = files[prefix + "published/" + event]
        assert binding(accepted) == published[event] and json.loads(accepted)["record"] == expected[winner]["expected_transition"]
        inspected = {"winner": winner, "history": expected[winner]["head"], "recovered_exactly": True,
                     "loser_refusal": "SESSION_OPERATION_CONFLICT", "no_append": True}
        assert row["reopened"] == inspected == load(prefix + "inspect.stdout")
        assert not files[prefix + "inspect.stderr"]
        trusted_db = trusted_db or row["origin_database"]
        assert trusted_db == row["origin_database"]
    print("Verified three competing writer schedules, six original supports, and three exact fresh recoveries.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
