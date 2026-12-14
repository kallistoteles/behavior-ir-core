"""Verify the source and runtime qualification receipts for stage 610."""

import hashlib
import io
import json
import re
from math import ceil
from pathlib import Path
from statistics import median
import tarfile

FORMAT = "core038.formatted-resident-journal667.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage667.tar.xz.part{slot:02d}"
        piece = (folder / item["name"]).read_bytes()
        assert 0 < len(piece) <= 90000 and binding(piece) == item["binding"]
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

    qualification = record("qualification/resident-independent-audit.json")
    subject = record("canonical/subject.json")
    result = record("canonical/canonical-result.json")
    assert subject == result["subject"] == qualification["subject"]
    assert subject["tree"] == "f991097c41674442399c5141b2b660d536ddb47b"
    assert subject["commit"] == "99f2e724b1f12222a1bbc53a0d779a8625e4dcf5"
    assert qualification["canonical"] == result["receipt"]
    assert result["receipt"] == record("canonical/receipts/canonical.json")
    assert result["receipt"]["status"] == "finished" and result["receipt"]["exit"] == 0
    assert result["receipt"]["stop"] is None
    assert result["receipt"]["wall_seconds"] <= record("canonical/profile.json")["canonical_wall_seconds"]
    assert result["receipt"]["max_sampled_bytes"] <= record("canonical/profile.json")["owned_limit_bytes"]
    assert record("qualification/remote-readback.json")["commit"] == "112a28de559cc556d49311ef686a0a0774e28639"
    rust = files["canonical/source/" + subject["source"]["path"]]
    assert binding(rust) == subject["source"]["binding"]
    assert hashlib.sha1(f"blob {len(rust)}\0".encode() + rust).hexdigest() == subject["source"]["blob"]
    log = files["canonical/receipts/canonical.log"]
    assert log.rstrip().endswith(b"gates: OK")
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
    assert audit["measured_trials"] == sum(not row["smoke"] for row in qualification["trials"]) == 5
    assert not audit["whole_release_qualified"]
    boot = record(resident + "admission.json")
    previous_boot = record("prior/admission.json")
    assert all(boot[key] == value == previous_boot[key] for key, value in qualification["host"].items())
    assert boot["profile"] == binding(files[resident + "profile.json"])
    assert boot["endpoints"] == record(resident + "endpoints.json")["arms"]
    launch = record("qualification/resident-recovery.json")
    assert launch["candidate"] == audit["source"]
    assert all(attempt["measured_samples"] == 0 for attempt in launch["attempts"])
    dependencies = record(resident + "endpoints.json")
    pin = launch["allocator"]
    assert dependencies["allocator"] == {key: pin[key] for key in ("bytes", "sha256")}
    endpoint = dependencies["arms"]["candidate"]
    assert endpoint["dependencies"]["libjemalloc.so.2"] == pin["path"]
    assert endpoint["symbols"] == {name: pin["path"] for name in ("malloc", "calloc", "realloc", "free")}
    assert pin["bytes"] == 889144 and pin["sha256"] == "40ea6a67a5651c31beaea192d764ef8887a0a35ffdc2839e3463184017e5acdb"
    drift = record("qualification/inventory-drift.json")
    assert drift["subject"] == subject and drift["inventory_files"] == 71 and drift["semantic_families"] == 15
    assert len(drift["changed_files"]) == 25 and drift["matching_files"] == 46
    release = record(resident + "libraries.json")["candidate"]
    assert release["tree"] == subject["tree"] and release["commit"] == subject["commit"]
    assert release["result"]["exit"] == 0
    assert release["lock"] == binding(files["canonical/source/Cargo.lock"])
    assert release["result"]["log"] == binding(files["canonical/receipts/locked-release-build.log"])

    previous = record("prior/audit.json")
    assert previous["contract_binding"] == audit["contract_binding"]
    previous_cells = {row["trial"]: row for row in previous["trials"]}
    measured = {row["trial"]: row for row in qualification["trials"] if not row["smoke"]}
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
        assert evidence["old_p95_ns"] == previous_cells[trial]["p95_ns"]
        for phase in ("prepare_ns", "commit_with_recovery_ns", "delivery_ns"):
            assert evidence["phase_medians_ns"][phase] == {
                "at_or_above_p95": median(sample[phase] for sample in samples[position:]),
                "before_p95": median(sample[phase] for sample in samples[:position]),
            }
    passes = sum(row["p95_met"] for row in measured.values())
    assert passes == qualification["pass_count"] == audit["calculated_passes"]
    verify_recovery(files)
    print(f"Verified 13 canonical gates, six exact restarts and {passes}/5 cohorts within 65 ms p95.")


def git_blob(data):
    return hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()


def verify_recovery(files):

    def record(name):
        return json.loads(files[name])

    all_results = record('recovery/result.json')
    profile = record('recovery/profile.json')
    assert all_results['profile'] == profile
    assert all_results['mount'][:3] == profile['mount'] == ['/data', 'ext4', '/dev/vdb']
    assert profile['conditional_device_qualification'] is False
    assert profile['protected_artifact_access'] is False
    assert set(all_results['reports']) == {'candidate'}
    for role, label in (('candidate', 'canonical'),):
        report = record('recovery/' + role + '/result.json')
        subject = record(label + '/subject.json')
        source = label + '/source/'
        assert report == all_results['reports'][role]
        assert report['source'] == {key: subject[key] for key in ('commit', 'tree')}
        assert report['source']['tree'] == 'f991097c41674442399c5141b2b660d536ddb47b'
        assert report['source']['commit'] == '99f2e724b1f12222a1bbc53a0d779a8625e4dcf5'
        canonical = record(label + '/canonical-result.json')
        latency = record('resident/audit.json')
        assert canonical['subject'] == subject and canonical['receipt']['exit'] == 0
        assert latency['source'] == report['source'] and latency['calculated_passes'] == latency['measured_trials'] == 5
        assert report['lock'] == binding(files[source + 'Cargo.lock'])
        journal = files[source + 'crates/behavior-store/src/journal.rs']
        assert b'fn crash_matrix_exercises_every_declared_publication_boundary()' in journal
        assert b'fn operation_response_survives_real_process_exits()' in journal
        assert b'fn migration_response_survives_real_process_exits()' in journal
        assert b'fn publication_crash_boundaries()' in journal
        assert b'fn operational_errors_preserve_uncertain_acceptance_and_exact_retry()' in journal
        assert git_blob(journal) == '5b1688a5ee8f88ebfdebc2ab20480f10253c5afe'
        assert git_blob(files[source + 'crates/behavior-store/tests/journal_backend.rs']) == '1fe95277b11c4e4ad31aa28b5cc0b400fbf52bda'
        build = record('recovery/' + role + '/build.json')
        assert build['exit'] == 0 and build['cause'] is None
        assert build['stdout'] == binding(files['recovery/' + role + '/build.log'])
        assert build['stderr'] == binding(files['recovery/' + role + '/build.stderr'])
        assert all(arg in build['argv'] for arg in ('--release', '--offline', '--locked', '--no-run'))
        artifacts = [json.loads(line) for line in files['recovery/' + role + '/build.log'].decode().splitlines() if line.startswith('{')]
        for name in ('behavior_store', 'journal_backend'):
            [entry] = [row for row in artifacts if row.get('reason') == 'compiler-artifact' and row['target']['name'] == name
                       and row.get('executable') and row['profile']['test']]
            assert report['binaries'][name]['path'] == entry['executable']
        assert set(report['tests']) == {'process', 'journal'}
        for suite, count, binary in (('process', 9, 'behavior_store'), ('journal', 28, 'journal_backend')):
            receipt = record('recovery/' + role + f'/{suite}.json')
            assert receipt == report['tests'][suite]['receipt'] and receipt['exit'] == 0 and receipt['cause'] is None
            assert receipt['stdout'] == binding(files['recovery/' + role + f'/{suite}.log'])
            assert receipt['stderr'] == binding(files['recovery/' + role + f'/{suite}.stderr'])
            assert report['binaries'][binary]['path'] in receipt['argv']
            log = files['recovery/' + role + f'/{suite}.log']
            assert f'test result: ok. {count} passed; 0 failed;'.encode() in log
            assert report['tests'][suite]['passed'] == count
        trace = files['recovery/' + role + '/worker-exits.txt']
        assert report['trace'] == binding(trace)
        codes = {code: len(re.findall(rb'\bexit_group\(' + code.encode() + rb'\)', trace)) for code in ('86', '87')}
        assert report['exit_codes'] == codes == {'86': 72, '87': 4}
    print('Verified the exact formatted release tree, 37 passing recovery tests and 76 witnessed exit or error cases.')


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
