"""Verify and independently recalculate the current WAL sync trace."""

from hashlib import sha256
import io
import json
import re
from statistics import median
from pathlib import Path
import tarfile

FORMAT = "core038.wal-sync-trace574.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir",
          "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage574.tar.xz.part{slot:02d}"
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


TRACE_ROOT = Path("/var/tmp/behavior-ir-core036-v2/w039/tmp") / "case"
SYNC = re.compile(r"^(\d+)\s+(\d+\.\d+)\s+(fsync|fdatasync)"
                  r"\(\d+<([^>]*)>\)\s+=\s+0\s+<(\d+\.\d+)>$")
SIGNAL = re.compile(r"^\d+\s+\d+\.\d+\s+--- SIGCHLD \{.*\} ---$")


def nanos(value):
    sec, frac = value.split(".")
    assert len(frac) <= 9
    return (int(sec) * 10**9) + int(frac.ljust(9, "0"))


def trace_rows(text):
    rows = []
    for line in text.splitlines():
        if SIGNAL.fullmatch(line):
            continue
        match = SYNC.fullmatch(line)
        assert match, f"unrecognized trace row {line}"
        raw_pid, start, syscall, path, duration = match.groups()
        row = {"pid": int(raw_pid), "timestamp_ns": nanos(start),
               "syscall": syscall, "path": str(Path(path)), "wall_ns": nanos(duration)}
        assert not rows or row["timestamp_ns"] >= rows[-1]["timestamp_ns"]
        rows.append(row)
    return rows


def marker(rows, path):
    return next(i for i, row in enumerate(rows) if row["path"] == str(path))


def pair(rows, index, directory):
    folder = rows[index + 1]
    assert folder["path"] == str(directory)
    assert rows[index]["pid"] == folder["pid"]
    return folder


def partition(rows, samples):
    journal = TRACE_ROOT / "journal"
    observations = TRACE_ROOT / "observations"
    responses = TRACE_ROOT / "responses"
    labels = {str(journal / "behavior.sqlite3-wal"): "wal", str(journal / "behavior.sqlite3"): "database",
              str(journal): "journal_directory"}
    previous = -1
    main_pid = None
    results = []
    for index, sample in enumerate(samples):
        assert sample["index"] == index
        reference = marker(rows, observations / f"reference-{index:04}.json.gz")
        response = marker(rows, responses / f"response-{index:04}.json")
        actual = marker(rows, observations / f"actual-{index:04}.json.gz")
        assert previous < reference < response < actual
        reference_dir = pair(rows, reference, observations)
        response_dir = pair(rows, response, responses)
        actual_dir = pair(rows, actual, observations)
        main_pid = main_pid if main_pid is not None else response_dir["pid"]
        assert main_pid == response_dir["pid"] and main_pid not in (reference_dir["pid"], actual_dir["pid"])
        commit_rows = rows[reference + 2:response]
        post_delivery_rows = rows[response + 2:actual]
        assert sum(row["path"] == str(journal / "behavior.sqlite3-wal") for row in commit_rows) >= 2
        for row in (*commit_rows, *post_delivery_rows):
            assert row["pid"] == main_pid and row["path"] in labels
        commit_syncs = {label: sum(row["wall_ns"] for row in commit_rows if labels[row["path"]] == label)
                        for label in labels.values()}
        commit_counts = {label: sum(labels[row["path"]] == label for row in commit_rows)
                         for label in labels.values()}
        delivery_sync = rows[response]["wall_ns"] + response_dir["wall_ns"]
        commit_sync = sum(commit_syncs.values())
        assert commit_sync <= sample["commit_with_recovery_ns"]
        assert delivery_sync <= sample["delivery_ns"]
        assert commit_sync + delivery_sync <= sample["complete_ns"]
        results.append({
            "index": index,
            "complete_ns": sample["complete_ns"],
            "commit_ns": sample["commit_with_recovery_ns"],
            "delivery_ns": sample["delivery_ns"],
            "commit_sync_ns": commit_sync,
            "commit_sync_ns_by_target": commit_syncs,
            "commit_calls_by_target": commit_counts,
            "delivery_sync_ns": delivery_sync,
            "complete_minus_syncs_ns": sample["complete_ns"] - commit_sync - delivery_sync,
            "commit_minus_syncs_ns": sample["commit_with_recovery_ns"] - commit_sync,
            "post_delivery_journal_sync_ns": sum(row["wall_ns"] for row in post_delivery_rows),
            "post_delivery_journal_calls": len(post_delivery_rows),
        })
        previous = actual + 1
    return results


def contrast(rows, warmup):
    rows = sorted(rows[warmup:], key=lambda sample: sample["complete_ns"])
    tail = rows[-7:]
    rest = rows[:-7]
    keys = ("complete_ns", "commit_ns", "delivery_ns", "commit_sync_ns", "delivery_sync_ns",
            "commit_minus_syncs_ns", "complete_minus_syncs_ns", "post_delivery_journal_sync_ns")
    return {key: {
        "ordinary_median_ns": median(row[key] for row in rest),
        "tail_median_ns": median(row[key] for row in tail),
        "p95_ns": sorted(row[key] for row in rows)[(95 * len(rows) + 99) // 100 - 1],
    } for key in keys}


def check_negative_controls(rows, samples):
    response_dir = marker(rows, TRACE_ROOT / "responses/response-0135.json") + 1
    first_commit = marker(rows, TRACE_ROOT / "observations/reference-0000.json.gz") + 2
    for altered in (rows[:response_dir] + rows[response_dir + 1:],
                    [*rows[:first_commit], {**rows[first_commit], "path": str(TRACE_ROOT / "responses")},
                     *rows[first_commit + 1:]]):
        try:
            partition(altered, samples)
        except (AssertionError, IndexError, StopIteration):
            continue
        raise AssertionError("an invalid sync partition was accepted")


def verify(folder):
    files = load_bytes(folder)

    def load(name):
        return json.loads(files[name])

    result = load("result.json")
    analysis = load("analysis.json")
    profile = load("profile.json")
    assert result["scope"] == profile
    assert not profile["primary_latency_qualification"] and not profile["protected_artifact_access"]
    assert profile["configuration"] == [256, 8, 8, 128]
    assert profile["prior_evidence_publication"] == "6fa569f6440c7375a18fba80d00f83e9f220caf4"
    arm = load("resident-endpoints.json")["arms"]["candidate"]
    assert result["endpoint"] == arm["endpoint"] and result["tree"] == arm["tree"]
    exact = result["exact"]
    assert exact["products"] == 692 and exact["observations"] == 136 and exact["recoveries_without_append"] == 1
    assert load("candidate/products.json") == load("frozen-products.json")
    trace = files["candidate/work/syscalls.txt"]
    assert result["trace"] == analysis["trace"] == binding(trace)
    capture = load("candidate/work/case/result.json")
    restart = load("candidate/work/case/restart-result.json")
    assert capture["final_history"] == restart["history"] and restart["no_append"] and restart["exact_original_response"]
    assert capture["full_original_eight_observations"] and not capture["whole_product_complete"]
    assert len(capture["all_samples"]) == 136 and capture["warmup"] == 8
    for verb in ("run", "restart"):
        path = "candidate/" + verb
        receipt = load(path + "-receipt.json")
        assert receipt["exit"] == 0 and receipt["stop"] is None
        assert receipt["stdout"] == binding(files[path + ".stdout"])
        assert receipt["stderr"] == binding(files[path + ".stderr"])
        assert result["endpoint"]["path"] in receipt["argv"]
        assert (profile["strace"] in receipt["argv"]) == (verb == "run")
    rows = trace_rows(trace.decode())
    assert len(rows) == analysis["rows"]
    parts = partition(rows, capture["all_samples"])
    assert parts == analysis["operations"] and contrast(parts, 8) == analysis["metrics"]
    check_negative_controls(rows, capture["all_samples"])
    print("Verified 136 durability windows, exact original products and the fresh recovered response.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
