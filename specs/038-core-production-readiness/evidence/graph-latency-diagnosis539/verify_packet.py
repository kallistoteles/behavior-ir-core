"""Verify the independently published source, proof receipts and comparisons."""

import hashlib
import io
import json
from math import ceil
from pathlib import Path
import re
import tarfile

FORMAT = "core038.graph-latency-diagnosis539.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage539.tar.xz.part{slot:02d}"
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


CELLS = ("n256-h8", "n256-h128")
ORDER = ("baseline", "candidate", "candidate", "baseline")
TREES = {"baseline": "6380aa7156439f62404ac45faeab2ddeb52e4929",
         "candidate": "4e4d08f01c3e906771434fac7e30c6c6325212ba"}


def verify(folder):
    files = load_bytes(folder)

    def read(name):
        return json.loads(files[name])

    audit = read("comparison/audit.json")
    assert audit["primary_qualification"] is False and audit["source_trees"] == TREES
    profile = read("comparison/profile.json")
    assert profile["targets_ns"] == {"p95": 65_000_000}
    assert profile["schedule"] == [[cell, role] for cell in CELLS for role in ORDER]
    admission = read("comparison/admission.json")
    endpoint = admission["endpoints"]
    assert {role: row["tree"] for role, row in endpoint.items()} == TREES
    assert endpoint["baseline"]["endpoint"]["sha256"] != endpoint["candidate"]["endpoint"]["sha256"]
    assert endpoint["baseline"]["dependencies"] == endpoint["candidate"]["dependencies"]
    assert len(audit["measured_trials"]) == 8
    for pos, (row, (cell, role)) in enumerate(zip(audit["measured_trials"], profile["schedule"], strict=True), 1):
        assert row["cell"] == cell and row["role"] == role
        assert row["trial"] == f"{pos:02}-{cell}-{role}"
        prefix = "comparison/trials/" + row["trial"]
        raw = read(prefix + "/work/case/result.json")
        assert (raw["population"], raw["initial_history"]) == (256, 8 if cell == "n256-h8" else 128)
        assert len(raw["samples"]) == 128 and raw["warmup"] == 8
        assert raw["samples"] == raw["all_samples"][8:] and raw["full_original_eight_observations"]
        assert read(prefix + "/products.json") == read(f"comparison/expected/{cell}.json")
        assert read(prefix + "/completed.json")["endpoint"] == endpoint[role]["endpoint"]
        assert read(prefix + "/completed.json")["tree"] == TREES[role]
        recovery = read(prefix + "/work/case/restart-result.json")
        assert recovery["exact_original_response"] and recovery["no_append"]
        ordered = sorted(row["complete_ns"] for row in raw["samples"])
        assert row["p50_ns"] == ordered[ceil(len(ordered)/2) - 1]
        assert row["p95_ns"] == ordered[ceil(len(ordered)*95/100) - 1]
        assert row["samples_over_65ms"] == sum(value > 65_000_000 for value in ordered)

    if "trace/audit.json" in files:
        trace = read("trace/audit.json")
        assert trace["scope"]["primary_latency_qualification"] is False
        for role, item in trace["runs"].items():
            assert item["tree"] == TREES[role]
            assert item["exact"]["observations"] == 2 and item["exact"]["recoveries_without_append"] == 1
            assert item["trace"] == binding(files[f"trace/{role}/work/syscalls.txt"])
            body = read(f"trace/{role}/work/case/result.json")
            for row, observed in zip(item["measures"], body["all_samples"], strict=True):
                assert row["complete_ns"] == observed["complete_ns"] and row["position"] == observed["position"]
                barriers = row["barriers"]
                assert all(x["reported_wall_ns"] == x["file_ns"] + x["directory_ns"] for x in barriers.values())
                commits = sum(barriers[label]["reported_wall_ns"] for label in ("recovery_support", "transition_publication"))
                delivery = barriers["response_delivery"]["reported_wall_ns"]
                assert commits <= observed["commit_with_recovery_ns"] and delivery <= observed["delivery_ns"]
                assert row["complete_minus_traced_product_barriers_ns"] == row["complete_ns"] - commits - delivery
            assert set(item["controls"]) == {"missing_final_barrier", "journal_reread_as_second_publication"}
    return len(files)


if __name__ == "__main__":
    import sys
    print(f"Verified {verify(Path(sys.argv[1]))} evidence records for the interleaved comparison.")
