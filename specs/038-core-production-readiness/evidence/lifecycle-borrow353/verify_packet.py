"""Verify the frozen Rust inputs, native comparisons, translator trials and Lean diagnostics."""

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
    assert index["format"] == "core038.lifecycle-borrow353.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage353.tar.xz.part{number:02}"
        part = (root / item["name"]).read_bytes()
        assert 0 < len(part) <= 45_000 and binding(part) == item["binding"]
        payload.extend(part)
    assert binding(payload) == index["archive"] and len(payload) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=BytesIO(payload), mode="r:xz") as archive:
        for member in archive:
            path = PurePosixPath(member.name)
            assert member.isfile() and member.size <= 16 * 1024**2
            assert not path.is_absolute() and ".." not in path.parts
            assert member.name not in files and member.name in index["files"]
            files[member.name] = archive.extractfile(member).read()
            assert binding(files[member.name]) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files


def verify(root):
    files = unpack(root)

    def read(name):
        return json.loads(files[name])

    original = files['InterpBorrows-original.ml']
    candidate = files['InterpBorrows-diagnostic.ml']
    patch = files['diagnostic-assertion.patch']
    assert original != candidate and b'ty_has_borrows (Some span) ctx.type_ctx.type_infos child_av.ty' in original
    assert b'ty_has_borrows' not in b'\n'.join(line for line in patch.splitlines() if line.startswith((b'- ',b'+ ')))
    admitted = read('admission.json')
    assert admitted['candidate_source'] == binding(candidate) and admitted['baseline_source'] == binding(original)
    build = read('diagnostic-build.json')
    assert build['exit'] == 0 and build['stop'] is None
    assert build['log'] == binding(files['diagnostic-build.log'])
    assert read('cold-build-attempt/diagnostic-build.json')['stop'] == 'wall limit'
    result = read('result.json')
    assert result['build'] == build and result['compiler'] != admitted['compiler_control']
    reproduction = read('diagnostic-reproduction.json')
    for number, total, owner, region in [(345, 2, 'lifecycle', 81), (347, 3, 'creation_field_values', 17)]:
        label = f'lifecycle{number}'
        control = read(f'original/{label}/result.json')
        outcome = result['results'][label]
        receipt = read(f'{label}-receipt.json')
        assert control['input'] == outcome['input'] == binding(files[f'{label}.llbc'])
        assert control['exit'] == outcome['exit'] == 2 and not control['products'] and not outcome['products']
        assert receipt['exit'] == 2 and receipt['stdout'] == binding(files[f'{label}.stdout'])
        assert reproduction[label]['diagnostics'] == total
        assert reproduction[label]['rejected_loans'] == [{'variant': 'AIgnoredSharedLoan',
             'child_type': f"&'Free({region}) str", 'owners': [f'behavior_core::admit::typecheck::{owner}']}]
        assert f"Nested borrows are not supported yet: AIgnoredSharedLoan; child type = &'Free({region}) str".encode() in files[f'{label}.stdout']
    log = files['lifecycle347.stdout']
    assert b'Internal error, please file an issue' in log and b'aeneas/llbc/ValuesUtils.ml, line 43' in log
    return {'scoped_reproductions': 2, 'original_diagnostic_counts': [2, 3], 'loan': 'AIgnoredSharedLoan',
            'child_type': 'shared str reference', 'construction_coverage': 'open'}


if __name__ == '__main__':
    print(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent))
