"""Refresh the retained source and schema inventory for the exact Stage 157 draft."""

import base64
import gzip
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import resource
import sys
import urllib.request

HERE = Path(__file__).absolute().parent
PRIOR = Path("/dev/shm/core038-endpoint150-inputs")
FEATURE = Path("specs/038-core-production-readiness")
CHECKOUT = Path("/data/repos/behavior-ir-core-033")
HOST = "https://api.github.com/repos/kallistoteles/behavior-ir-core/"
PROTECTED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json"}
MIB = 1024**2


def safe(path):
    assert not PROTECTED.intersection(path.parts)
    assert ".." not in path.parts
    return path


def bounded(path, limit=4 * MIB):
    safe(path)
    assert path.is_file() and not path.is_symlink()
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    assert len(raw) <= limit
    return raw


def reference_matches(data, row):
    assert len(data) == row["bytes"]
    assert sha256(data).hexdigest() == row["sha256"]


def git_blob(data):
    return sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def fetch(path, limit=8 * MIB):
    request = urllib.request.Request(HOST + path, headers={"User-Agent": "core-qualification"})
    with urllib.request.urlopen(request, timeout=15) as response:
        raw = response.read(limit + 1)
    assert len(raw) <= limit
    return json.loads(raw)


def changed_bytes(path, expected):
    for root in (
        HERE / "candidate-tests",
        HERE / "candidate",
        Path("/dev/shm/core038-restart155/candidate"),
        Path("/dev/shm/core038-endpoint154-inputs/sources/journal"),
    ):
        local = safe(root / path)
        if local.is_file():
            data = bounded(local)
            if git_blob(data) == expected:
                return data
    test_fixture = safe(Path("/dev/shm/core038-resident156/solver-fixture") / path.name)
    if path.parts[:3] == ("crates", "behavior-verify", "tests") and test_fixture.is_file():
        data = bounded(test_fixture)
        if git_blob(data) == expected:
            return data
    blob = fetch("git/blobs/" + expected)
    assert blob["sha"] == expected and blob["encoding"] == "base64"
    data = base64.b64decode("".join(blob["content"].splitlines()), validate=True)
    assert len(data) == blob["size"] <= 4 * MIB and git_blob(data) == expected
    return data


def main():
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    os.environ["TMPDIR"] = str(HERE)
    sys.dont_write_bytecode = True
    for limit, value in ((resource.RLIMIT_AS, 1024*MIB), (resource.RLIMIT_CPU, 60),
                         (resource.RLIMIT_CORE, 0), (resource.RLIMIT_FSIZE, 32*MIB)):
        resource.setrlimit(limit, (value, value))
    free = os.statvfs(HERE)
    assert free.f_bavail * free.f_frsize > 64 * MIB
    old_binding = json.loads(bounded(PRIOR / "coverage-candidate-summary.json"))
    old_pack = safe(PRIOR / "coverage-candidate.json.gz")
    assert old_pack.is_file() and not old_pack.is_symlink()
    with gzip.open(old_pack, "rb") as stream:
        payload = stream.read(32*MIB + 1)
    assert len(payload) <= 32*MIB and sha256(payload).hexdigest() == old_binding["catalog_sha256"]
    old = json.loads(payload)
    source = json.loads(bounded(HERE / "source-commit.json"))
    native = fetch("git/commits/" + source["sha"])
    assert native["sha"] == source["sha"] and native["tree"]["sha"] == source["tree"]
    assert [parent["sha"] for parent in native["parents"]] == [source["parent"]]
    comparison = fetch("compare/" + old_binding["source_commit"] + "..." + source["sha"] +
                       "?per_page=1", 2*MIB)
    assert comparison["status"] == "ahead"
    assert comparison["merge_base_commit"]["sha"] == old_binding["source_commit"]
    assert len(comparison["files"]) < 300
    changed = {}
    for entry in comparison["files"]:
        name = entry["filename"]
        path = safe(Path(name))
        assert not path.is_absolute()
        assert entry["status"] in {"added", "modified"} and name not in changed
        changed[name] = entry["sha"]
    assert all(changed[row["path"]] == row["sha"] for row in source["files"])
    legacy_inputs = {row["path"] for row in old_binding["other_inputs"]}
    new_tree = HERE / "inventory-tree"
    bindings = {}
    for row in old["source_files"] + old["schemas"] + old["linked_sources"] + old["generator"]["inputs"]:
        relative = safe(Path(row["path"]))
        assert not relative.is_absolute()
        bindings[str(relative)] = row
    assert legacy_inputs <= bindings.keys() and not legacy_inputs.intersection(changed)
    for name, row in bindings.items():
        path = Path(name)
        if name in changed:
            data = changed_bytes(path, changed[name])
            assert git_blob(data) == changed[name]
        else:
            data = bounded(PRIOR / "inventory-tree" / path)
            reference_matches(data, row)
        dst = safe(new_tree / path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        assert not dst.is_symlink()
        dst.write_bytes(data)
    scanner = FEATURE / "inputs/coverage_inventory.py"
    reference_matches(bounded(CHECKOUT / scanner), bindings[str(scanner)])
    sys.path.insert(0, str(CHECKOUT / FEATURE / "inputs"))
    import coverage_inventory as inventory

    tool_sha = old["generator"]["source_inventory_binary_sha256"]
    assert sha256(bounded(inventory.TOOL)).hexdigest() == tool_sha
    inventory.R = new_tree
    inventory.F = new_tree / FEATURE
    inventory.__file__ = str(new_tree / scanner)
    current = inventory.collect()
    inventory.self_check(current)
    assert current["generator"] == old["generator"]
    assert (len(current["catalogs"]), len(current["schemas"]), len(current["families"])) == (71, 19, 15)
    for key in ("observations", "planned_roots", "accepted_module_formats", "numeric_contract"):
        assert current[key] == old[key]
    payload = (json.dumps(current, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode()
    assert len(payload) <= 32*MIB
    archive = gzip.compress(payload, compresslevel=6, mtime=0)
    (HERE / "coverage-candidate.json.gz").write_bytes(archive)
    result = {
        "format": "core038.resident157-source-inventory.v1",
        "source_commit": source["sha"],
        "source_tree": source["tree"],
        "basis_commit": old_binding["source_commit"],
        "basis_tree": old_binding["source_tree"],
        "basis_catalog_sha256": old_binding["catalog_sha256"],
        "catalog_sha256": sha256(payload).hexdigest(),
        "archive_sha256": sha256(archive).hexdigest(),
        "archive_bytes": len(archive),
        "files_verified": len(bindings),
        "native_changed_inputs": {name: changed[name] for name in sorted(changed.keys() & bindings.keys())},
        "native_diff_outside_catalog_inputs": {name: changed[name] for name in sorted(changed.keys() - bindings.keys())},
        "research_contract_input_count": len(legacy_inputs),
        "previous": old["summary"],
        "current": current["summary"],
        "admitted_formats": current["accepted_module_formats"],
        "correspondence_roots": sorted(current["planned_roots"]),
        "observation_labels": [item["name"] for item in current["observations"]],
        "generator_binary_sha256": tool_sha,
        "omission_controls_passed": True,
        "compiled_or_executed_core": False,
        "semantic_coverage_established": False,
    }
    (HERE / "coverage-candidate-summary.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
