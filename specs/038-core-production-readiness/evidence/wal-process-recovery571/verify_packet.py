"""Verify the current WAL interruption evidence and recovery product bindings."""

from hashlib import sha256
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.wal-process-recovery571.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir",
          "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage571.tar.xz.part{slot:02d}"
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

    build = load("fault-build.json")
    outcome = load("fault-outcomes.json")
    profile = load("profile.json")
    assert build["source"] == outcome["source"] == {
        "commit": profile["subject_commit"], "tree": profile["subject_tree"]
    }
    arm = load("resident-endpoints.json")["arms"]["candidate"]
    assert arm["libraries"] == build["libraries"] and arm["tree"] == profile["subject_tree"]
    assert not outcome["qualifies_device_power_loss"] and not profile["physical_power_loss"]
    assert outcome["filesystem"] == profile["mount"][1:]
    assert build["exit"] == 0 and build["log"] == binding(files["build.log"])
    original_source = load("archive-binding.json")
    for path, digest in build["harness"].items():
        original = files["archive/" + path]
        assert original_source[path] == binding(original)
        if path.endswith("/main.rs"):
            assert original.count(b"JournalBackend::open(journal)?") == 2
            original = original.replace(b"JournalBackend::open(journal)?", b"JournalBackend::open_wal_study(journal)?")
        assert original == files[path] and digest == binding(files[path])
    expected = {
        "clean": ("accepted", 0, "RECOVERED_NO_APPEND", 11, 11),
        "before-support": ("absent", 86, "ABSENT", 9, 9),
        "after-support": ("support-only", 86, "RETRIED_ONCE", 10, 11),
        "after-event": ("accepted", 86, "RECOVERED_NO_APPEND", 11, 11),
    }
    assert outcome["outcomes"].keys() == expected.keys()
    event = "journal-00000000000000000009.json"
    support = "operation-wal-native-200.json"
    clean = outcome["outcomes"]["clean"]["after"]
    for phase, (mode, exit_code, receipt, old, new) in expected.items():
        prefix = "faults/" + phase + "/"
        row = outcome["outcomes"][phase]
        assert row == load(prefix + "outcome.json")
        assert row["filesystem"] == outcome["filesystem"]
        assert (row["mode"], row["capture_exit"], row["native_receipt"]) == (mode, exit_code, receipt)
        expected_diagnostic = (f"fault boundary {phase}\n".encode() if exit_code else b"")
        assert files[prefix + "capture.err"] == expected_diagnostic
        assert files[prefix + "recovery.out"] == (receipt + "\n").encode() and not files[prefix + "recovery.err"]
        reference = [line.removeprefix(b"REFERENCE ") for line in files[prefix + "capture.out"].splitlines()
                     if line.startswith(b"REFERENCE ")]
        assert reference == [files[prefix + "expected.json"].removesuffix(b"\n")]
        assert files[prefix + "expected.json"] == files["faults/clean/expected.json"]
        before, after = row["before"], row["after"]
        assert (len(before), len(after)) == (old, new)
        assert (support in before) == (mode != "absent")
        assert (event in before) == (mode == "accepted")
        assert after.keys() - before.keys() == ({event} if mode == "support-only" else set())
        assert all(digest == after[name] for name, digest in before.items())
        assert all(digest == clean[name] for name, digest in after.items())
    print("Verified three abrupt exits, a clean control, and the original response and Journal bindings.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
