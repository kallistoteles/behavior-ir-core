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
    assert index["format"] == "core038.minimal-admission357.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage357.tar.xz.part{number:02}"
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

    before = read('before/result.json')
    experiment = read('effect/composition.json')
    after = read('effect/result.json')
    compare = read('effect/diagnostic-comparison.json')
    assert before['source']['tree'] == experiment['parent_tree']
    assert after['source']['tree'] == experiment['tree']
    assert before['exit'] == after['exit'] == 2 and not before['products'] and not after['products']
    assert compare['previous_count'] == 17 and compare['count'] == 16 and not compare['added']
    [[message, [owner]]] = compare['removed']
    assert 'non-endable' in message and '::effect_target::' in owner
    patch = files['effect/effect-target.patch']
    assert patch.count(b'\n@@ ') == 1 and b'fn effect_target' in patch
    assert read('effect/whole352-receipt.json')['stdout'] == binding(files['effect/whole352.stdout'])
    assert read('effect/whole-acquisition-receipt.json')['intermediate'] == after['input']
    assert read('effect/missing-tmp-attempt/result.json')['input'] == after['input']
    assert read('effect/missing-tmp-attempt/result.json')['exit'] == 1
    assert b"Can't find source path" in files['effect/missing-tmp-attempt/whole352.stderr']
    native = read('effect/iteration-native.json')
    assert native['composition'] == experiment and native['count'] == 760
    assert native['baseline_library'] != native['library']
    a, b = [native['results'][name] for name in ('baseline', 'variant')]
    for key, rows in [(None, 46), ('admission202', 202), ('graphs512', 512)]:
        left, right = (a['candidate_arguments'], b['candidate_arguments']) if key is None else (
            a['admissions']['matrices'][key], b['admissions']['matrices'][key])
        assert left['cases'] == right['cases'] == rows
        assert left['run']['exit'] == right['run']['exit'] == 0
        assert left['run']['log'] == right['run']['log']
    for group in ('effect', 'lifecycle'):
        style = read(f'{group}/format-comparison.json')
        assert style['unchanged'] and style['parent'] == style['candidate']
        assert style['parent']['exit'] == 1 and 'ExprKind::Exists' in style['parent']['stdout']

    lifecycle = read('lifecycle/lifecycle-native.json')
    a, b = [lifecycle['observations'][name] for name in ('parent', 'candidate')]
    assert a['cases'] == b['cases'] == 150 and a['run']['log'] == b['run']['log']
    assert a['binary'] != b['binary'] and lifecycle['existing_tests']['exit'] == 0
    assert files['lifecycle/parent-identity-boundary.jsonl'] == files['lifecycle/candidate-identity-boundary.jsonl']
    boundary = read('lifecycle/identity-boundary-result.json')
    assert len(boundary) == 10 and boundary['id'] == ['RESERVED_NAME']
    assert all('RESERVED_NAME' not in value for name,value in boundary.items() if name != 'id')
    for prefix, label in [('lifecycle','lifecycle354'), ('exact-include','lifecycle355')]:
        result = read(prefix + '/result.json')
        assert result['source']['tree'] == lifecycle['composition']['tree']
        assert result['exit'] == 2 and not result['products']
        stderr = files[prefix + '/' + label + '.stderr']
        assert read(prefix + '/' + label + '-receipt.json')['stderr'] == binding(stderr)
        assert b'SharedStrBytes105.prototype requires actual body' in stderr
    return {'native_admission_observations': 760, 'primary_diagnostics_before': 17,
            'primary_diagnostics_after': 16, 'added_diagnostics': 0,
            'native_lifecycle_observations': 160, 'lifecycle_Lean_output': False}


if __name__ == '__main__':
    print(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent))
