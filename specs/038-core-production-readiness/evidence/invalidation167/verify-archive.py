"""Verify lifecycle publication slices and each retained record without extraction."""

from hashlib import sha256
import io
import json
from pathlib import Path, PurePosixPath
import sys
import tarfile


def checked_bytes(path, expected, size_key, hash_key, limit):
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    assert len(raw) == expected[size_key] <= limit
    assert sha256(raw).hexdigest() == expected[hash_key]
    return raw


def verify(directory):
    index = json.loads((directory / "retained-products-index.json").read_bytes())
    manifest = json.loads((directory / "retained-files.json").read_bytes())
    assembled = bytearray()
    for number, item in enumerate(index["slices"], 1):
        assert item["path"] == f"retained-products.tar.gz.part{number:02}"
        assert item["offset"] == len(assembled)
        assembled.extend(checked_bytes(directory / item["path"], item, "bytes", "sha256", 45000))
        assert len(assembled) <= 1024**2
    assert len(assembled) == index["archive_bytes"]
    assert sha256(assembled).hexdigest() == index["archive_sha256"]
    observed = {}
    with tarfile.open(fileobj=io.BytesIO(assembled), mode="r:gz") as archive:
        for member in archive:
            parts = PurePosixPath(member.name).parts
            assert len(parts) >= 2 and parts[0] in {"profile", "policy", "historical", "retained-profile"}
            assert ".." not in parts and member.isfile() and member.name not in observed
            assert member.size <= 4 * 1024**2
            with archive.extractfile(member) as stream:
                raw = stream.read(member.size + 1)
            assert len(raw) == member.size
            observed[member.name] = {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
    assert observed == manifest
    return {"verified_files": len(observed), "archive_bytes": len(assembled),
            "archive_sha256": index["archive_sha256"]}


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1])), indent=2))
