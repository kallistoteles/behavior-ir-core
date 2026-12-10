"""Reproduce the exact smoke workload on a prospectively bounded ext4 scratch directory."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile

from change import ENDPOINT, ROOT
from monitor import scan_owned_bytes

sys.path.insert(0, str(ENDPOINT))
import build_pair as staged
import run_pair as paired


def available(path):
    observed = os.statvfs(path)
    return observed.f_bavail * observed.f_frsize


def main():
    profile_file = ROOT / "ext4-profile.json"
    profile = staged.json_at(profile_file)
    root = Path(profile["scratch_parent"])
    mount = Path(profile["mount"])
    assert root.is_relative_to(mount) and not root.is_symlink()
    receipt = ROOT / "ext4-smoke.json"
    observed = {"format": "core038.resident160-data-ext4-smoke-result.v1",
                "profile": staged.file_ref(profile_file), "production_acceptance": False,
                "status": "checking_preflight"}
    staged.write(receipt, observed)
    try:
        found = subprocess.run(["findmnt", "-rn", "-o", "TARGET,FSTYPE,SOURCE", "--target", str(root)],
                               text=True, capture_output=True, check=True, timeout=5).stdout.strip().split()
        assert found[:2] == [str(mount), profile["filesystem"]] and len(found) == 3
        observed["filesystem"] = {"target": found[0], "type": found[1], "source": found[2]}
        observed["before_root_free_bytes"] = available("/")
        observed["before_data_free_bytes"] = available(mount)
        assert observed["before_root_free_bytes"] >= profile["minimum_root_free_bytes"]
        assert observed["before_data_free_bytes"] >= profile["minimum_data_free_bytes"] + profile["maximum_owned_ext4_bytes"]
        owned = Path(tempfile.mkdtemp(prefix="core038-resident160-ext4-", dir=root))
        observed["owned_directory"] = str(owned)
        store = owned / "candidate"
        store.mkdir(mode=0o700)

        def guarded_scan(path):
            return scan_owned_bytes(staged.owned_bytes, path)

        def check_limits(p):
            assert available("/") >= p["minimum_root_free_bytes"]
            assert available(mount) >= p["minimum_data_free_bytes"]
            assert guarded_scan(owned) <= p["maximum_owned_ext4_bytes"]

        paired.HERE = paired.OUT = owned
        paired.guard, paired.owned_bytes = check_limits, guarded_scan
        artifact = staged.json_at(ROOT / "build.json")["artifacts"]["candidate_endpoint079"]
        observed["candidate"] = artifact
        observed["status"] = "running"
        staged.write(receipt, observed)
        execution = paired.execute(profile, "candidate", artifact, "smoke", "run", profile["workload"])
        restart = paired.execute(profile, "candidate", artifact, "smoke", "restart", [])
        stdout = (owned / "smoke.candidate.run.stdout").read_text()
        measured, _ = paired.inspect(store / "smoke", profile["workload"], stdout)
        products = paired.products(store / "smoke")
        trace = products.pop("resident-trace.json")
        archive = ENDPOINT / "runs/smoke.products.json"
        reference = staged.json_at(ENDPOINT / "runs/result.json")["smoke"]
        assert staged.file_ref(archive) == reference["exact_manifest"]
        assert products == staged.json_at(archive) and len(products) == 22
        counterpart = staged.json_at(ROOT / "runs/candidate/smoke/result.json")
        ext4 = measured["samples"]
        tmpfs = counterpart["samples"]
        assert len(ext4) == len(tmpfs) == 2
        stages = ("complete_ns", "prepare_ns", "commit_with_recovery_ns", "delivery_ns")
        traces = staged.json_at(store / "smoke/resident-trace.json")
        rows = []
        for index, (physical, memory) in enumerate(zip(ext4, tmpfs)):
            for identity in ("action", "all_eight_sha256", "response_sha256", "history"):
                assert physical[identity] == memory[identity]
            row = {name: {"ext4": physical[name], "tmpfs": memory[name]} for name in stages}
            row["action"] = physical["action"]
            row["ext4_journal_file_sync"] = traces[index]["journal_file_sync"]
            row["ext4_journal_directory_sync"] = traces[index]["journal_directory_sync"]
            rows.append(row)
        check_limits(profile)
        observed.update({"status":"passed_diagnostic", "exact_files":len(products), "observations":rows,
                         "execution":execution, "restart":restart, "ext4_trace":trace,
                         "after_root_free_bytes":available("/"), "after_data_free_bytes":available(mount),
                         "ext4_raw_files":{name:staged.file_ref(store / "smoke" / name) for name in
                                           ("result.json", "restart-result.json", "resident-trace.json")}})
        for name in observed["ext4_raw_files"]:
            raw = (store / "smoke" / name).read_bytes()
            (ROOT / ("ext4-" + name)).write_bytes(raw)
            assert staged.file_ref(ROOT / ("ext4-" + name)) == observed["ext4_raw_files"][name]
        print([(r["action"], r["complete_ns"]) for r in rows], flush=True)
    except BaseException as error:
        observed["status"] = "incomplete"
        observed["error"] = f"{type(error).__name__}: {error}"
        raise
    finally:
        staged.write(receipt, observed)


if __name__ == "__main__":
    main()
