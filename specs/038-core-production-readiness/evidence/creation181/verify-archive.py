"""Reassemble authenticated slices and optionally restore an empty audit directory."""
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path, PurePosixPath
import sys
import tarfile


def checked(stream, spec, cap):
    raw = stream.read(cap + 1)
    assert len(raw) == spec["bytes"] <= cap
    assert sha256(raw).hexdigest() == spec["sha256"]
    return raw


def verify(directory, extract):
    index = json.loads((directory / "archive-index.json").read_bytes())
    with gzip.open(directory / "files.json.gz", "rb") as compact:
        manifest = json.loads(compact.read(256 * 1024 + 1))
    assembled = bytearray()
    slices = index["slices"]
    assert len(slices) <= 47
    for number, item in enumerate(slices, 1):
        assert item["path"] == f"experiment.tar.xz.part{number:02}"
        assert item["offset"] == len(assembled)
        with (directory / item["path"]).open("rb") as file:
            assembled.extend(checked(file, item, 45000))
        assert len(assembled) <= 2 * 1024**2
    assert len(assembled) == index["archive_bytes"]
    assert sha256(assembled).hexdigest() == index["archive_sha256"]
    if extract is not None:
        extract.mkdir(mode=0o700)
    found = set()
    total = 0
    with tarfile.open(fileobj=io.BytesIO(assembled), mode="r:xz") as archive:
        for member in archive:
            path = PurePosixPath(member.name)
            assert not path.is_absolute() and ".." not in path.parts
            assert member.isfile() and member.name not in found
            spec = manifest[member.name]
            assert member.size == spec["bytes"]
            with archive.extractfile(member) as file:
                raw = checked(file, spec, 4 * 1024**2)
            total += len(raw)
            assert total <= 32 * 1024**2
            found.add(member.name)
            if extract is not None:
                target = extract / path
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("xb") as file:
                    file.write(raw)
    assert len(found) == index["files"] and found == set(manifest)
    return {"verified_files": len(found), "archive_bytes": len(assembled),
            "archive_sha256": index["archive_sha256"]}


if __name__ == "__main__":
    root = Path(sys.argv[1])
    target = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    print(json.dumps(verify(root, target), indent=2))
