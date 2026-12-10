"""Verify the research packet before extracting it into an empty directory."""
import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile

root = Path(__file__).absolute().parent
index = json.loads((root / "archive-index.json").read_text())
parts = []
for item in index["parts"]:
    assert Path(item["path"]).name == item["path"]
    part = (root / item["path"]).read_bytes()
    assert len(part) == item["bytes"]
    assert hashlib.sha256(part).hexdigest() == item["sha256"]
    parts.append(part)
archive = b"".join(parts)
assert len(archive) == index["archive_bytes"]
assert hashlib.sha256(archive).hexdigest() == index["archive_sha256"]
destination = Path(sys.argv[1])
destination.mkdir(mode=0o700)
with tarfile.open(fileobj=io.BytesIO(archive), mode="r:xz") as bundle:
    members = bundle.getmembers()
    assert len(members) == len(index["files"])
    assert {m.name for m in members} == set(index["files"])
    for member in members:
        assert member.isfile()
        path = Path(member.name)
        assert not path.is_absolute() and ".." not in path.parts
        item = index["files"][member.name]
        assert member.size == item["bytes"]
        data = bundle.extractfile(member).read()
        assert hashlib.sha256(data).hexdigest() == item["sha256"]
        target = destination / path
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(data)
assert (destination / "independent.json").read_bytes() == (root / "audit.json").read_bytes()
print(f"Verified {len(members)} archive members")
