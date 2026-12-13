"""Verify the frozen resident WAL comparison and recompute its ranked latencies."""

from hashlib import sha256
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.wal-transport-resident568.v1"
ROLES = ("baseline", "candidate", "candidate", "baseline")
PHASES = ("complete_ns", "prepare_ns", "commit_with_recovery_ns", "delivery_ns")
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir",
          "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage568.tar.xz.part{slot:02d}"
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


def quantiles(rows, name):
    durations = sorted(row[name] for row in rows)
    return {f"p{rank}": durations[(rank * len(durations) + 99) // 100 - 1] for rank in (50, 95)}


def audit(read_file):
    def load(name):
        return json.loads(read_file(name))

    profile = load("resident/profile.json")
    results = load("resident/results.json")
    admission = load("resident/admission.json")
    subject = load("subject.json")
    endpoints = load("resident/endpoints.json")["arms"]
    baseline_endpoint = load("prior-file-endpoints.json")["arms"]["candidate"]
    assert endpoints["baseline"] == baseline_endpoint
    assert endpoints == admission["endpoints"]
    assert endpoints["baseline"]["tree"] == subject["base_tree"]
    assert endpoints["candidate"]["tree"] == subject["tree"] == profile["runtime_tree"]
    assert endpoints["candidate"]["endpoint"]["sha256"] != endpoints["baseline"]["endpoint"]["sha256"]
    assert subject["base"] == profile["previous_candidate"] and subject["commit"] == profile["candidate"]
    for name, digest in load("harness-binding.json").items():
        assert binding(read_file("harness/" + name)) == digest
    build = [json.loads(line) for line in read_file("receipts/locked-release-build.log").splitlines()
             if line.startswith(b"{")]
    assert {"reason": "build-finished", "success": True} in build
    assert any(line.get("reason") == "build-script-executed" and
               line["package_id"].endswith("#libsqlite3-sys@0.39.1") and
               "static=sqlite3" in line["linked_libs"] for line in build)
    assert any(line.get("reason") == "compiler-artifact" and
               line["package_id"].endswith("#rusqlite@0.41.1") for line in build)
    assert admission["profile"] == binding(read_file("resident/profile.json"))
    assert admission["controller"] == binding(read_file("resident/measure.py"))
    assert admission["mount"][:3] == profile["mount"]
    assert results["status"] == "passed_scoped_exactness"
    assert not profile["production_qualification"]
    assert profile["targets_ns"] == {"p95": 65_000_000}
    assert profile["schedule"] == [["smoke", "candidate"], *[["n256-h8", role] for role in ROLES]]
    boots = set()
    cells = []
    for index, (case, role) in enumerate(profile["schedule"], 1):
        name = f"{index:02}-{case}-{role}"
        prefix = "resident/trials/" + name + "/"
        trial = results["trials"][name]
        completion = load(prefix + "completed.json")
        assert completion["name"] == name and completion["result"] == trial
        assert completion["tree"] == endpoints[role]["tree"]
        assert completion["endpoint"] == endpoints[role]["endpoint"]
        boots.add(completion["boot"])
        for action in ("run", "restart"):
            receipt = load(prefix + action + "-receipt.json")
            assert receipt["exit"] == 0 and receipt["stop"] is None
            assert completion["endpoint"]["path"] in receipt["argv"]
            for stream in ("stdout", "stderr"):
                assert receipt[stream] == binding(read_file(prefix + action + "." + stream))
        config = [2, 8, 0, 2] if case == "smoke" else [256, 8, 8, 128]
        expected_path = "resident/qualify191/expected/" + case + ".json"
        assert admission["inputs"][case]["configuration"] == config
        assert admission["inputs"][case]["original_products"] == binding(read_file(expected_path))
        expected = load(expected_path)
        products = load(prefix + "products.json")
        assert products == expected
        assert len(products) == trial["products"] == (21 if case == "smoke" else 692)
        capture = load(prefix + "work/case/result.json")
        restart = load(prefix + "work/case/restart-result.json")
        contract_path = prefix + "work/case/restart-contract.json"
        contract = load(contract_path)
        contract_binding = (load("resident/smoke-restart-binding.json")["published_member"]
                            if case == "smoke" else products["restart-contract.json"])
        assert contract_binding == binding(read_file(contract_path))
        assert restart["history"] == capture["final_history"] == contract["head"]
        assert restart["exact_original_response"] and restart["no_append"]
        assert restart["response_sha256"] == contract["response_sha256"] == products["responses/restarted.json"]["sha256"]
        assert trial["recoveries_without_append"] == 1
        assert capture["full_original_eight_observations"] and not capture["whole_product_complete"]
        assert not capture["debug_assertions"]
        assert [capture[field] for field in ("population", "initial_history", "warmup", "sample_count")] == config
        assert capture["all_samples"][config[2]:] == capture["samples"]
        assert len(capture["samples"]) == config[3]
        assert len(capture["all_samples"]) == trial["observations"] == sum(config[2:])
        for slot, row in enumerate(capture["all_samples"]):
            assert row["affected_entities"] == 1 and row["exact_reply_history_record_support"]
            assert row["file_syncs"] == row["directory_syncs"] == 1
            assert row["position"] == row["history"]["position"] == config[1] + slot + 1
            assert row["response_sha256"] == products[f"responses/response-{slot:04}.json"]["sha256"]
        measured = {phase: quantiles(capture["samples"], phase) for phase in PHASES}
        for phase in PHASES:
            assert measured[phase] == {"p" + rank: val for rank, val in trial["phase_quantiles_ns"][phase].items()}
        assert measured["complete_ns"] == {rank: capture[rank + "_ns"] for rank in ("p50", "p95")}
        cells.append({"name": name, "role": role, "quantiles_ns": measured,
                      "p95_met": measured["complete_ns"]["p95"] <= profile["targets_ns"]["p95"]})
    assert len(boots) == 1 and len(cells) == len(results["trials"])
    differences = [
        {phase: {rank: cells[wal]["quantiles_ns"][phase][rank] - cells[file]["quantiles_ns"][phase][rank]
                 for rank in ("p50", "p95")} for phase in PHASES}
        for file, wal in ((1, 2), (4, 3))
    ]
    return {"cells": cells, "configuration": [256, 8, 8, 128], "p95_limit_ns": 65_000_000,
            "candidate_minus_baseline_ns": differences, "production_qualification": False}


def verify(folder):
    files = load_bytes(folder)
    summary = audit(files.__getitem__)
    assert summary == json.loads(files["audit.json"])
    for row in summary["cells"]:
        print(row["name"], {rank: round(ns / 1e6, 3) for rank, ns in row["quantiles_ns"]["complete_ns"].items()})
    print("Verified five frozen product comparisons, fresh recoveries, and the ranked latencies.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
