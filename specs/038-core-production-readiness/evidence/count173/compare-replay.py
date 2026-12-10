"""Check fresh rebuilt products against the published experiment."""
from hashlib import sha256
import json
from pathlib import Path

root = Path(__file__).absolute().parent
archived = root / "restored"
fresh = root / "replay"
source_key = ("source", "release_build", "controller", "profile", "schedule", "sources", "native_libraries")


def read(path):
    return json.loads(path.read_bytes())


def check_cell(name):
    old = archived / "runs/candidate" / name
    new = fresh / "runs/candidate" / name
    keys = sorted(
        p.relative_to(old) for directory in ("journal", "responses", "observations")
        for p in (old / directory).iterdir() if p.suffix in {".json", ".gz"}
    )
    fresh_keys = sorted(
        p.relative_to(new) for directory in ("journal", "responses", "observations")
        for p in (new / directory).iterdir() if p.suffix in {".json", ".gz"}
    )
    assert keys == fresh_keys
    for key in keys:
        left, right = (old / key).read_bytes(), (new / key).read_bytes()
        assert len(left) == len(right) <= 4 * 1024**2
        assert left == right, str(key)
    before, after = [read(d / "sequence.json") for d in (old, new)]
    ignored = {
        "prepare_ns", "publish_or_retain_ns", "delivery_ns",
        "operation_ns", "reference_comparison_material_ns",
    }
    for result in (before, after):
        del result["establishment_ns"]
        result["rows"] = [{k: v for k, v in row.items() if k not in ignored} for row in result["rows"]]
    assert before == after
    initial, replay = [read(d / "restart.json") for d in (old, new)]
    for result in (initial, replay):
        for row in result["recovered"]:
            del row["native_ns"]
    assert initial == replay
    return {"same_product_files": len(keys), "observations": after["complete_matches"],
            "head": after["head"]["record"], "recovered": len(replay["recovered"])}


original, rebuild = [read(p / "build.json") for p in (archived, fresh)]
assert all(original[key] == rebuild[key] for key in source_key)
digests = {key: sha256((fresh / "harness" / key).read_bytes()).hexdigest() for key in original["sources"]}
assert all(digest == original["sources"][name]["sha256"] for name, digest in digests.items())
print(json.dumps({
    "format": "core038.count173-published-replay.v1",
    "rebuilt_artifact_sha256": rebuild["artifact"]["sha256"],
    "archived_artifact_sha256": original["artifact"]["sha256"],
    "verified": True, "production_acceptance": False,
    "cases": {name: check_cell(name) for name in ("n2", "n256")},
}, indent=2))
