"""Verify release evidence from a research checkout or a downloaded evidence directory."""

from hashlib import sha256
import io
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile


def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def archive(root):
    index = json.loads((root / "archive-index.json").read_bytes())
    assert index["format"] == "core038.integrated-projection-archive262.v1"
    assert index["archive"]["bytes"] <= 2 * 1024**2
    payload = bytearray()
    for number, row in enumerate(index["slices"], 1):
        assert row["path"] == f"stage262.tar.xz.part{number:02}"
        assert row["offset"] == len(payload) and 0 < row["bytes"] <= 45_000
        data = (root / row["path"]).read_bytes()
        assert binding(data) == {key: row[key] for key in ("bytes", "sha256")}
        payload.extend(data)
    assert binding(payload) == index["archive"]
    members = {}
    with tarfile.open(fileobj=io.BytesIO(payload), mode="r:xz") as tar:
        for item in tar:
            path = PurePosixPath(item.name)
            assert item.isfile() and item.size <= 4 * 1024**2
            assert not path.is_absolute() and ".." not in path.parts
            assert item.name not in members and item.name in index["files"]
            data = tar.extractfile(item).read()
            assert binding(data) == index["files"][item.name]
            members[item.name] = data
    assert members.keys() == index["files"].keys()
    return members


def validate_resident(source, audit, data):
    def read(name):
        return json.loads(data[f"resident/{name}"])

    admission = read("admission.json")
    profile = read("profile.json")
    tree = source["tree"]
    engine = read("libraries.json")["candidate"]
    assert engine["tree"] == tree and engine["commit"] == profile["candidate"] == source["commit"]
    assert engine["result"]["exit"] == 0
    endpoint = read("endpoints.json")["arms"]["candidate"]
    assert endpoint["tree"] == tree
    assert source == audit["source"] and audit == read("audit.json")
    contract = read("performance-contract.json")["statistics"]
    assert contract["per_cell_acceptance"] and contract["acceptance_metric"] == "p95"
    limit = contract["p95_limit_ns"]
    assert limit == audit["p95_limit_ns"] == 65_000_000
    assert audit["admission_binding"] == binding(data["resident/admission.json"])
    assert audit["contract_binding"] == binding(data["resident/performance-contract.json"])
    assert admission["profile"] == binding(data["resident/profile.json"])
    frozen = read("qualify191/freeze.json")["cells"]
    cases = 0
    passes = 0
    products = 0
    observations = 0
    for number, ((cell, arm), row) in enumerate(zip(profile["schedule"], audit["trials"], strict=True), 1):
        name = f"{number:02}-{cell}-{arm}"
        assert row["trial"] == name and row["case"] == cell and arm == "candidate"
        prefix = f"trials/{name}/"
        golden = f"qualify191/expected/{cell}.json"
        assert binding(data[f"resident/{golden}"]) == frozen[cell]["manifest"]
        hashes = read(prefix + "products.json")
        assert hashes == read(golden) and row["products"] == len(hashes)
        for verb in ("run", "restart"):
            receipt = read(prefix + f"{verb}-receipt.json")
            assert (receipt["exit"], receipt["stop"]) == (0, None)
            for stream in ("stdout", "stderr"):
                assert receipt[stream] == binding(data[f"resident/{prefix}{verb}.{stream}"])
        completed = read(prefix + "completed.json")
        assert (completed["tree"], completed["endpoint"], completed["boot"]) == (tree, endpoint["endpoint"], audit["boot"])
        result = read(prefix + "work/case/result.json")
        restart = read(prefix + "work/case/restart-result.json")
        recovery = read(prefix + "work/case/restart-contract.json")
        assert result["full_original_eight_observations"] is True
        assert restart["no_append"] and restart["exact_original_response"]
        assert result["final_history"] == restart["history"] == recovery["head"]
        assert restart["response_sha256"] == recovery["response_sha256"] == hashes["responses/restarted.json"]["sha256"]
        assert row["recoveries_without_append"] == 1
        assert row["observations"] == len(result["all_samples"])
        assert row["config"] == frozen[cell]["config"] == [result[key] for key in
            ("population", "initial_history", "warmup", "sample_count")]
        assert result["samples"] == result["all_samples"][result["warmup"]:]
        ordered = sorted(sample["complete_ns"] for sample in result["samples"])
        for percentile, key in ((50, "p50_ns"), (95, "p95_ns")):
            assert row[key] == ordered[(len(ordered) * percentile + 99) // 100 - 1] == result[key]
        assert row["smoke"] == (cell == "smoke")
        if not row["smoke"]:
            assert len(ordered) == 128 and result["warmup"] == 8
            assert row["p95_target_met"] == (row["p95_ns"] <= limit)
            passes += row["p95_target_met"]
            cases += 1
        products += len(hashes)
        observations += len(result["all_samples"])
    assert cases == audit["measured_trials"] == 5 and passes == audit["calculated_passes"]
    assert (products, observations) == (3721, 682)
    return passes


def validate_release(audit, data):
    def read(name):
        return json.loads(data[name])

    assert audit == read("package/candidate-validation.json")
    source = audit["source"]
    quality = audit["quality"]
    canonical = read("quality/receipts/canonical.json")
    assert canonical == quality["receipt"] and (canonical["status"], canonical["exit"], canonical["stop"]) == ("finished", 0, None)
    log = data["quality/receipts/canonical.log"].decode()
    assert log.splitlines()[0] == "source tree " + source["tree"]
    sections = re.split(r"^gates: (.+)\n", log, flags=re.M)
    assert set(sections[1::2]) == quality["steps"].keys() and sections[-2] == "OK"
    for name, output in zip(sections[1::2], sections[2::2], strict=True):
        counts = re.findall(r"^test result: (ok|FAILED)\. (\d+) passed; (\d+) failed; (\d+) ignored;", output, re.M)
        assert all(state == "ok" and int(failed) == 0 for state, _, failed, _ in counts)
        assert quality["steps"][name] == {"passed": sum(int(passed) for _, passed, _, _ in counts),
                                          "ignored": sum(int(ignored) for _, _, _, ignored in counts)}
    for scope, pin in quality["locked_metadata"].items():
        assert binding(data[f"quality/receipts/final-{scope}-metadata.json"]) == pin
    release = read("package/receipts/package-result.json")
    assert release == audit["package"]["package"]
    assert (release["source"], release["tree"]) == (source["commit"], source["tree"])
    assert (release["release_check"], release["independent_release_build"], release["network"]) == (
        "pass", "byte-identical", "isolated")
    package_receipt = read("package/receipts/package.json")
    assert package_receipt == audit["package"]["receipt"]
    assert (package_receipt["status"], package_receipt["exit"], package_receipt["stop"]) == ("finished", 0, None)
    for name, pin in release["pins"].items():
        assert binding(data[f"package/source-a/{name}"]) == pin
    for name in ("release-manifest.json", "SHA256SUMS"):
        assert binding(data[f"package/out/a/{name}"]) == binding(data[f"package/out/b/{name}"]) == release["assets"][name]
    manifest = read("package/out/a/release-manifest.json")
    assert manifest["commit"] == source["commit"]
    for artifact in manifest["artifacts"]:
        assert release["assets"][artifact["file"]]["sha256"] == artifact["sha256"]
    entries = [json.loads(line)["cases"] for line in data["package/receipts/release-check.log"].splitlines()
               if line.startswith(b'{"cases":')]
    assert entries == [audit["package"]["conformance_cases"]] and len(entries[0]) == 10
    return validate_resident(source, audit["resident"], data)


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent
    audit = json.loads((root / "audit.json").read_bytes())
    data = archive(root)
    passes = validate_release(audit, data)
    for name in ("release-manifest.json", "SHA256SUMS"):
        assert (root / name).read_bytes() == data[f"package/out/a/{name}"]
    print(f"Verified the archived quality and package evidence. {passes}/5 cohorts met p95 ≤ 65 ms.")
