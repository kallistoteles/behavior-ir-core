"""Verify the exact source binding and raw qualification products."""

from hashlib import sha1, sha256
import io
import json
from pathlib import Path
import os
import tarfile
import subprocess
import sys
import tempfile

FORMAT = 'core038.archive-lifecycle722.v1'
DENIED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json', 'protected-source'}

def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage722.tar.xz.part{slot:02d}"
        piece = (folder / item["name"]).read_bytes()
        assert 0 < len(piece) <= 90000 and binding(piece) == item["binding"]
        pieces.append(piece)
    archive = b"".join(pieces)
    assert binding(archive) == index["archive"] and len(archive) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:xz") as tar:
        for member in tar:
            path = Path(member.name)
            assert not path.is_absolute() and ".." not in path.parts and not DENIED.intersection(path.parts)
            assert member.isfile() and member.name not in files and member.size <= 16 * 1024**2
            files[member.name] = data = tar.extractfile(member).read()
            assert binding(data) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files

def audit(module, work, git):
    code = ("import importlib,json,sys; from pathlib import Path; "
            "module=importlib.import_module(sys.argv[1]); module.GIT=Path(sys.argv[2]); "
            "print(json.dumps(module.verify()))")
    env = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PYTHONDONTWRITEBYTECODE='1')
    return json.loads(subprocess.check_output([sys.executable, '-B', '-c', code, module, str(git)],
                                              cwd=work, timeout=160, env=env))


def main(folder, git):
    files = load_bytes(folder)
    staged = json.loads(files['staging.json'])
    qualification = json.loads(files['qualification/release-delta.json'])
    source = staged['source']
    revision = files['qualification/candidate-commit.raw']
    assert sha1(f'commit {len(revision)}\0'.encode() + revision).hexdigest() == source['commit']
    assert revision.splitlines()[0] == f"tree {source['tree']}".encode()
    assert qualification['trial'] == source['tree']
    for name, report in staged['script_bindings'].items():
        assert report['staged'] == binding(files[name])
    assert staged['restart_profile'] == binding(files['restart/profile.json'])
    assert staged['controls_profile'] == binding(files['controls/profile.json'])
    for driver, frozen in staged['frozen_workloads'].items():
        for name, expected in frozen['files'].items():
            assert expected == binding(files[f'controls/{driver}/{name}'])
    for name, expected in staged['historical_inputs']['files'].items():
        assert expected == binding(files['controls/historical/' + name])

    with tempfile.TemporaryDirectory(prefix='core038-archive-lifecycle-') as scratch:
        directory = Path(scratch)
        roots = {'restart', 'controls'}
        for name, data in files.items():
            path = Path(name)
            if path.parts[0] not in roots:
                continue
            destination = directory / path
            destination.parent.mkdir(exist_ok=True, parents=True)
            with destination.open('xb') as stream:
                stream.write(data)
        restarts = audit('audit', directory / 'restart', git)
        controls = audit('audit_campaign', directory / 'controls', git)
    assert restarts == json.loads(files['restart/audit.json'])
    assert controls == json.loads(files['controls/audit-result.json'])
    assert restarts['source'] == controls['source'] == source
    assert len(restarts['restarts']) == sum(controls['process_counts'].values()) == 16
    assert {row['count'] for row in restarts['restarts']} == {1, 8, 32, 128}
    assert all(row['max_rss_bytes'] > 0 and row['journal_bytes'] > 0 for row in restarts['restarts'])
    assert not restarts['physical_qualification'] and not controls['physical_qualification']
    summary = {'source': source, 'restart': restarts, 'controls': controls}
    assert summary == json.loads((folder / 'audit.json').read_bytes())
    print(f'Recomputed 16 exact restart results and 16 lifecycle outcomes from {len(files)} verified files.')
    return summary


if __name__ == '__main__':
    main(Path(__file__).resolve().parent, Path(sys.argv[1]).resolve())
