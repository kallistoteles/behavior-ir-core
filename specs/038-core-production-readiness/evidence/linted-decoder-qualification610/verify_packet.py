"""Verify the source and runtime qualification receipts for stage 610."""

import hashlib
import io
import json
from math import ceil
from pathlib import Path
from statistics import median
import tarfile

FORMAT = "core038.linted-decoder-qualification610.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage610.tar.xz.part{slot:02d}"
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

    qualification = record("qualification.json")
    subject = record("canonical/subject.json")
    result = record("canonical/canonical-result.json")
    assert subject == result["subject"] == qualification["subject"]
    assert subject["tree"] == "545ef354b28814a26f523f8528481150fa7046f4"
    assert subject["commit"] == "4bcc937134d81c78381062fed30331a9bdcc19ec"
    assert qualification["canonical"] == result
    assert result["receipt"] == record("canonical/receipts/canonical.json")
    assert result["receipt"]["status"] == "finished" and result["receipt"]["exit"] == 0
    assert result["receipt"]["stop"] is None
    assert result["receipt"]["wall_seconds"] <= record("canonical/profile.json")["canonical_wall_seconds"]
    assert result["receipt"]["max_sampled_bytes"] <= record("canonical/profile.json")["owned_limit_bytes"]
    assert record("previous/remote-readback.json")["commit"] == "a244af962a8e4fe1f16aa067c53b633cc391b1b1"
    assert record("previous/assembly-qualification.json")["subject"]["commit"] == "5be69936189cdb58a855503d3593af4ab3896f8d"
    rust = files["canonical/source/" + subject["source"]["path"]]
    assert binding(rust) == subject["source"]["binding"]
    assert hashlib.sha1(f"blob {len(rust)}\0".encode() + rust).hexdigest() == subject["source"]["blob"]
    log = files["canonical/receipts/canonical.log"]
    assert binding(log) == qualification["canonical_log"] and log.rstrip().endswith(b"gates: OK")
    assert len(result["steps"]) == 13
    assert result["steps"]["cargo test"] == {"passed": 1797, "ignored": 29}
    assert result["steps"]["external consumer"] == {"passed": 143, "ignored": 0}
    assert record("canonical/profile.json")["candidate_tree"] == subject["tree"]
    resident = "resident/"
    audit = record(resident + "audit.json")
    scope = record(resident + "profile.json")
    assert audit["source"] == {key: subject[key] for key in ("commit", "tree")}
    assert scope["runtime_tree"] == subject["tree"] and scope["candidate"] == subject["commit"]
    contract = record(resident + "performance-contract.json")
    threshold = contract["statistics"]["p95_limit_ns"]
    assert threshold == scope["targets_ns"]["p95"] == qualification["p95_limit_ns"] == audit["p95_limit_ns"] == 65_000_000
    assert audit["contract_binding"] == qualification["contract"] == binding(files[resident + "performance-contract.json"])
    assert audit["measured_trials"] == len(qualification["resident_cells"]) == 5
    assert not qualification["whole_release_qualified"] and not audit["whole_release_qualified"]
    boot = record(resident + "admission.json")
    previous_boot = record("prior/admission.json")
    assert all(boot[key] == value == previous_boot[key] for key, value in qualification["host"].items())
    assert boot["profile"] == binding(files[resident + "profile.json"])
    assert boot["endpoints"] == record(resident + "endpoints.json")["arms"]
    launch = record("launcher-recovery.json")
    assert launch["quality"]["exit"] == result["receipt"]["exit"]
    assert launch["quality"]["wall_seconds"] == result["receipt"]["wall_seconds"]
    assert launch["quality"]["gate_count"] == len(result["steps"])
    assert launch["earlier_launches_measured_samples"] == 0
    assert launch["measurement_mount"] == boot["mount"]
    release = record(resident + "libraries.json")["candidate"]
    assert release["tree"] == subject["tree"] and release["commit"] == subject["commit"]
    assert release["result"]["exit"] == 0
    assert release["lock"] == binding(files["canonical/source/Cargo.lock"])
    assert release["result"]["log"] == binding(files["canonical/receipts/locked-release-build.log"])

    previous = record("prior/audit.json")
    assert previous["contract_binding"] == audit["contract_binding"]
    previous_cells = {row["trial"]: row for row in previous["trials"]}
    measured = {row["trial"]: row for row in qualification["resident_cells"]}
    runs = record(resident + "results.json")
    assert runs["status"] == "passed_scoped_exactness"
    assert len(runs["trials"]) == len(audit["trials"]) == len(scope["schedule"]) == 6
    for row in audit["trials"]:
        trial = row["trial"]
        base = resident + f"trials/{trial}/"
        assert row["config"] == previous_cells[trial]["config"]
        assert record(base + "products.json") == record(resident + f"qualify191/expected/{row['case']}.json")
        committed = record(base + "completed.json")
        assert committed["tree"] == subject["tree"] and committed["endpoint"] == boot["endpoints"]["candidate"]["endpoint"]
        assert committed["result"] == runs["trials"][trial]
        for action in ("run", "restart"):
            receipt = record(base + f"{action}-receipt.json")
            assert receipt["exit"] == 0 and receipt["stop"] is None
        restart = record(base + "work/case/restart-result.json")
        assert restart["no_append"] and restart["exact_original_response"]
        reading = record(base + "work/case/result.json")
        assert not reading["debug_assertions"]
        assert [reading[name] for name in ("population", "initial_history", "warmup", "sample_count")] == row["config"]
        assert reading["samples"] == reading["all_samples"][reading["warmup"]:]
        assert reading["full_original_eight_observations"]
        assert reading["final_history"] == restart["history"]
        if row["smoke"]:
            continue
        evidence = measured[trial]
        samples = sorted(reading["samples"], key=lambda sample: sample["complete_ns"])
        assert len(samples) == 128 and reading["warmup"] == 8
        assert all(sample["exact_reply_history_record_support"] and sample["affected_entities"] == 1 for sample in samples)
        p50 = samples[ceil(len(samples) * 0.50) - 1]["complete_ns"]
        position = ceil(len(samples) * 0.95) - 1
        p95 = samples[position]["complete_ns"]
        assert p50 == row["p50_ns"] == evidence["p50_ns"]
        assert p95 == row["p95_ns"] == evidence["p95_ns"]
        assert (p95 <= threshold) == row["p95_target_met"] == evidence["p95_met"]
        assert evidence["above_target"] == sum(sample["complete_ns"] > threshold for sample in samples)
        assert evidence["prior_assembly_p95_ns"] == previous_cells[trial]["p95_ns"]
        for phase in ("prepare_ns", "commit_with_recovery_ns", "delivery_ns"):
            assert evidence["phase_median_ns"][phase] == {
                "tail": median(sample[phase] for sample in samples[position:]),
                "rest": median(sample[phase] for sample in samples[:position]),
            }
    passes = sum(row["p95_met"] for row in measured.values())
    assert passes == qualification["p95_passes"] == audit["calculated_passes"]
    print(f"Verified 13 canonical gates, six exact restarts and {passes}/5 cohorts within 65 ms p95.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
