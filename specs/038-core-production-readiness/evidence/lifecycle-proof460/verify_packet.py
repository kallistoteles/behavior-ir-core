"""Verify the exact source-bound lifecycle fold, entry checks and native crate tests."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile


def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def unpack(root):
    index = json.loads((root / "archive-index.json").read_bytes())
    assert index["format"] == "core038.lifecycle-proof460.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage460.tar.xz.part{number:02}"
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
    stage = "lean458/"
    references = json.loads(files["source-binding.json"])
    assert references["actual_source_tree"] == "7b0c0c9079ecf6834dd0a349db79a69521990873"
    assert references["layout_lengths"] == [24, 57, 57, 23, 142]
    assert len(set(references["layout_sha256"])) == 5

    for name, digest in references["matched_translation_products"].items():
        assert references["imports"][f"Lifecycle452/{name}.olean"] == digest
    layout = files[f"{stage}project/RemovalRefusal.lean"].decode()
    layout = layout.split("def layout", 1)[1].split("noncomputable def render", 1)[0]
    arrays = re.findall(r"Array.make ([0-9]+)#usize\s*\[([^\]]+)\]", layout, re.S)
    values = [bytes(map(int, re.findall(r"([0-9]+)#u8", body))) for _, body in arrays]
    assert [len(row) for row in values] == [int(n) for n, _ in arrays] == references["layout_lengths"]
    assert [sha256(row).hexdigest() for row in values] == references["layout_sha256"]

    def receipt(name, code, source=None):
        log = files[f"{stage}logs/{name}.log"]
        actual = json.loads(files[f"{stage}logs/{name}.json"])
        assert actual["exit"] == code and actual["log"] == binding(log)
        if source:
            assert actual["source"] == binding(files[f"{stage}project/{source}.lean"])
        return log.decode()

    for name in ("MissingCreationFields", "CreationCompleteness", "RemovalRefusal"):
        receipt(name, 0, name)
    audit = receipt("LifecycleCompletenessAndRefusals", 0, "LifecycleCompletenessAndRefusals")
    axioms = re.findall(r"'([^']+)' depends on axioms: \[(.*?)\]", audit, re.S)
    assert [name for name, _ in axioms] == [
        "MissingCreationFields.exactSupplied", "MissingCreationFields.exactMissingFields",
        "CreationCompleteness.exactComplete", "CreationCompleteness.exactAcceptedCompleteCreation",
        "RemovalRefusal.exactRefusalPath", "RemovalRefusal.exactRefusalDiagnostic",
    ]
    declared = {name.strip() for _, axes in axioms for name in axes.split(",")}
    assert "sorryAx" not in declared
    replay = receipt("lifecycle-completeness-refusals-fresh-kernel", 0)
    leaves = set(re.findall(r"^Declared axiom in closure (\S+)$", replay, re.M))
    assert leaves == declared
    assert "Fresh default kernel accepted 6 roots" in replay
    closure = int(re.search(r"Selected closure contained (\d+) declarations", replay).group(1))
    substitution = receipt("lifecycle-completeness-refusals-substituted-proof", 1)
    assert "(kernel) declaration type mismatch" in substitution
    controls = ("WrongMissingSeparator", "WrongRemovalPriority", "WrongRemovalLayout")
    for label in controls:
        failure = receipt(label, 1, label).lower()
        assert any(token in failure for token in ("type mismatch", "unsolved goals", "rewrite failed", "`rfl` failed"))
    return {"roots": len(axioms), "axioms": len(declared), "closure_declarations": closure,
            "negative_controls": 1 + len(controls)}


if __name__ == "__main__":
    print(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent))
