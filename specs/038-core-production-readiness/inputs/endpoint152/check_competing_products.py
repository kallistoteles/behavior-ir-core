"""Independently compare every committed product across the lifecycle controls."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PATHS = [
    *(f"journal/journal-{i:020}.json" for i in range(10)),
    "journal/operation-compete-loser.json",
    "journal/operation-compete-winner.json",
    "responses/winner.json",
    "responses/restarted.json",
]

def read(root, rel):
    path = root / rel
    assert path.is_file() and not path.is_symlink()
    with path.open("rb") as stream:
        raw = stream.read(1024**2 + 1)
    assert len(raw) <= 1024**2
    return raw

def main(before, after):
    files = []
    for name in PATHS:
        left = read(before, name)
        right = read(after, name)
        assert left == right, name
        files.append({"file": name, "bytes": len(left), "sha256": sha256(left).hexdigest()})
    for scenario in (before, after):
        # The path is named before opening or inspecting anything else.
        assert not (scenario / "journal/journal-00000000000000000010.json").exists()
        support = json.loads(read(scenario, "journal/operation-compete-winner.json"))
        winner = read(scenario, "responses/winner.json")
        assert support["observation"].encode() == winner
        assert read(scenario, "responses/restarted.json") == winner
        outcome = json.loads(read(scenario, "compete-result.json"))
        assert outcome["winner"]["position"] == 9
        assert outcome["predecessor"]["position"] == 8
        assert outcome["response_sha256"] == sha256(winner).hexdigest()
    print(json.dumps({"format": "core038.endpoint152-competing-products.v1",
                      "matching_files":len(files), "matching_bytes":sum(x["bytes"] for x in files),
                      "exact_final_position":9, "files":files}, indent=2))

if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
