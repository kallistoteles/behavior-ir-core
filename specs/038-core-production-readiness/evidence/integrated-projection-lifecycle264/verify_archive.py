"""Restore the lifecycle evidence and recompute its two audits from Git and raw receipts."""

from hashlib import sha256
import io
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tarfile
import tempfile

FORMAT = "core038.integrated-projection-lifecycle-archive264.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def restore(root, directory):
    index = json.loads((root / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT and index["archive"]["bytes"] <= 2 * 1024**2
    payload = bytearray()
    for number, row in enumerate(index["slices"], 1):
        assert row["path"] == f"stage264.tar.xz.part{number:02}"
        assert row["offset"] == len(payload) and 0 < row["bytes"] <= 45_000
        data = (root / row["path"]).read_bytes()
        assert binding(data) == {key: row[key] for key in ("bytes", "sha256")}
        payload.extend(data)
    assert binding(payload) == index["archive"]
    with tarfile.open(fileobj=io.BytesIO(payload), mode="r:xz") as tar:
        assert sorted(tar.getnames()) == sorted(index["files"])
        total = 0
        for item in tar:
            path = PurePosixPath(item.name)
            assert item.isfile() and item.size <= 4 * 1024**2
            assert not path.is_absolute() and ".." not in path.parts and not DENIED.intersection(path.parts)
            assert len(path.parts) >= 2 and path.parts[0] in ("restart", "controls")
            total += item.size
            assert total <= 40 * 1024**2
            data = tar.extractfile(item).read()
            assert binding(data) == index["files"][item.name]
            destination = directory.joinpath(*path.parts)
            destination.parent.mkdir(exist_ok=True, parents=True)
            with destination.open("xb") as file:
                file.write(data)
    return len(index["files"])


def audit(module, work, git):
    code = ("import importlib,json,sys; from pathlib import Path; "
            "module=importlib.import_module(sys.argv[1]); module.GIT=Path(sys.argv[2]); "
            "print(json.dumps(module.verify()))")
    return json.loads(subprocess.check_output([sys.executable, "-B", "-c", code, module, str(git)],
                                              cwd=work, timeout=160))


def main(root, git):
    expected = json.loads((root / "audit.json").read_bytes())
    native = subprocess.check_output(["git", "-C", git, "rev-parse", expected["source"]["commit"] + "^{tree}"],
                                     text=True, timeout=30).strip()
    assert native == expected["source"]["tree"]
    with tempfile.TemporaryDirectory(prefix="core038-lifecycle-") as temporary:
        directory = Path(temporary)
        files = restore(root, directory)
        restarts = audit("audit", directory / "restart", git)
        controls = audit("audit_campaign", directory / "controls", git)
    assert restarts == expected["restart"] and controls == expected["controls"]
    assert restarts["source"] == controls["source"] == expected["source"]
    assert len(restarts["restarts"]) == sum(controls["process_counts"].values()) == 16
    print(f"Recomputed 16 exact restart results and 16 lifecycle outcomes from {files} restored files.")


if __name__ == "__main__":
    main(Path(__file__).absolute().parent, Path(sys.argv[1]).absolute())
