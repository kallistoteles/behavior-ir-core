"""Verify the inventory for the selected integrated release."""

from hashlib import sha256
from io import BytesIO
import gzip
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile


def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def unpack(root):
    index = json.loads((root / "archive-index.json").read_bytes())
    assert index["format"] == "core038.integrated-inventory392.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage392.tar.xz.part{number:02}"
        part = (root / item["name"]).read_bytes()
        assert 0 < len(part) <= 45_000 and binding(part) == item["binding"]
        payload.extend(part)
    assert binding(payload) == index["archive"] and len(payload) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=BytesIO(payload), mode="r:xz") as archive:
        for member in archive:
            path = PurePosixPath(member.name)
            assert member.isfile() and member.size <= 32 * 1024**2
            assert not path.is_absolute() and ".." not in path.parts
            assert member.name not in files and member.name in index["files"]
            files[member.name] = archive.extractfile(member).read()
            assert binding(files[member.name]) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files


def verify(root):
    files = unpack(root)
    result = json.loads(files["release-inventory.json"])
    packed = files["coverage-release-candidate.json.gz"]
    assert binding(packed) == result["catalog"]
    assert result["source"] == {"commit": "ae316a7ae4d1e1a6d19cdbce369498aabdff9095",
                                "tree": "6380aa7156439f62404ac45faeab2ddeb52e4929"}
    assert result["previous"]["commit"] == "12f26d89817208b801660a1cfc5b6e6d84981f7b"
    assert result["previous_catalog"]["sha256"] == "f4094e29a13bc87029f9923046294077f8f5a1faee52b81bf0d32eb2b821e713"
    with gzip.GzipFile(fileobj=BytesIO(packed), mode="rb") as stream:
        raw = stream.read(16 * 1024**2 + 1)
    assert len(raw) <= 16 * 1024**2
    table = json.loads(raw)
    assert table["format"] == "core038.source-coverage-inventory.v2"
    assert table["summary"] == result["summary"]
    assert table["summary"]["families"] == len(table["families"]) == 15
    assert table["summary"]["rust_source_files"] == len(table["catalogs"]) == len(table["source_files"]) == 71
    assert table["summary"]["schemas"] == len(table["schemas"]) == 19
    assert table["summary"]["callables"] == sum(len(row["callables"]) for row in table["catalogs"]) == 1902
    assert table["summary"]["variants"] == sum(len(row["variants"]) for row in table["enums"]) == 445
    assert table["accepted_module_formats"] == result["accepted_module_formats"] == ["0.4", "0.5", "0.6", "0.7", "0.8"]
    assert len(table["observations"]) == 8
    assert len(result["release_input_objects"]) == 145 and len(result["research_input_objects"]) == 35
    assert len(result["changed_release_inputs"]) == 8 and len(result["changed_research_inputs"]) == 2
    for name, row in result["changed_release_inputs"].items():
        assert row["selected"] == result["release_input_objects"][name] and row["selected"] != row["previous"]
    linked = {row["path"]: {key: value for key, value in row.items() if key != "path"} for row in table["linked_sources"]}
    for name, row in result["changed_research_inputs"].items():
        assert row["selected_oid"] == result["research_input_objects"][name]
        assert row["selected"] == linked[name] and row["selected"] != row["previous"]
    assert result["omission_checks_passed"] and result["semantic_coverage_established"] is False
    assert all(row["native_correspondence"] == "open" for row in table["observations"])
    return {"release_source": result["source"], "released_git_inputs": 145, "research_git_inputs": 35,
            "inventoried_families": 15, "inventory_is_static": True}


if __name__ == "__main__":
    print(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent))
