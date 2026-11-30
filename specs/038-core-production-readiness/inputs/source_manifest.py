"""Content-addressed native input lists; no application acceptance authority."""
import hashlib
import json
from pathlib import Path
import sys

R = Path(__file__).absolute().parents[3]
sys.path.insert(0, str(R / "experiments/kernel037"))
from runner import guarded, read


def collect(root, paths):
    if len(paths) != len(set(paths)):
        raise ValueError("DuplicateSourceInput")
    result = []
    for rel in sorted(paths):
        if not isinstance(rel, str) or not rel or Path(rel).is_absolute() or ".." in Path(rel).parts:
            raise ValueError("SourceReferenceEscape")
        data = read(guarded(Path(root) / rel))
        result.append({"path": rel, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    return result


def retain(evidence, refs):
    data = (json.dumps(refs, sort_keys=True, separators=(",", ":")) + "\n").encode()
    digest = hashlib.sha256(data).hexdigest()
    name = "source-inputs-" + digest + ".json"
    path = guarded(Path(evidence) / name)
    try:
        with path.open("xb") as output:
            output.write(data)
    except FileExistsError:
        if read(path) != data:
            raise ValueError("SourceManifestIdentity")
    return {"path": name, "bytes": len(data), "sha256": digest}


def verify(root, evidence, reference):
    name = "source-inputs-" + reference["sha256"] + ".json"
    if reference["path"] != name:
        raise ValueError("SourceManifestIdentity")
    data = read(guarded(Path(evidence) / name))
    if len(data) != reference["bytes"] or hashlib.sha256(data).hexdigest() != reference["sha256"]:
        raise ValueError("SourceManifestIdentity")
    refs = json.loads(data)
    if not isinstance(refs, list) or any(not isinstance(row, dict) or set(row) != {"path", "bytes", "sha256"} for row in refs):
        raise ValueError("SourceManifestIdentity")
    actual = collect(root, [row["path"] for row in refs])
    if actual != refs:
        raise ValueError("SourceInputChanged")
    return refs
