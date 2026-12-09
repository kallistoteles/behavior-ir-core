"""Count repeated original record bytes in the two retained support documents."""
from hashlib import sha256
import json
from pathlib import Path
import sys

INPUTS = {
    "finish": "e63752171783d89bc47142c0d02d700ca9755ef97c6112a94008c6907c1971f3",
    "activate": "4dafe05216b7e08e7433dc7d5ff92d4bcbdffd29d0c7af538133ab1da443375f",
}

def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()

def main(directory):
    rows = []
    for action, expected in INPUTS.items():
        path = directory / (action + "-support.json")
        with path.open("rb") as stream:
            raw = stream.read(1024**2 + 1)
        assert len(raw) <= 1024**2 and sha256(raw).hexdigest() == expected
        support = json.loads(raw)
        assert encode(support) == raw
        observed = support["observation"].encode()
        response = json.loads(observed)
        assert encode(response) == observed
        bundled = encode(support["bundle"]["record"])
        in_response = encode(response["outcome"]["record"])
        assert bundled == in_response
        read_facts = support["bundle"]["read_facts"]
        universe = support["bundle"]["record"]["facts"]["universe"]
        rows.append({"action": action, "source_sha256": expected,
                     "support_bytes": len(raw), "response_bytes": len(observed),
                     "repeated_canonical_record_bytes": len(bundled),
                     "repeated_record_sha256": sha256(bundled).hexdigest(),
                     "read_facts_bytes": len(encode(read_facts)),
                     "read_facts_section_counts": {k: len(v) for k, v in read_facts.items()},
                     "inner_record_universe_member_counts": [len(x["members"]) for x in universe]})
    print(json.dumps({"format": "core038.endpoint151-support-repeat-audit.v1",
                      "records": rows, "support_storage_layout_changed": False}, indent=2))

if __name__ == "__main__":
    main(Path(sys.argv[1]))
