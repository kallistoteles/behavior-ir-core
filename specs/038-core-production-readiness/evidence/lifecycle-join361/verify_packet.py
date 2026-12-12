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
    assert index["format"] == "core038.lifecycle-join361.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage361.tar.xz.part{number:02}"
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

    def read(name):
        return json.loads(files[name])

    stats = []
    patch = binding(files['tool/build-source.patch'])
    for label, script, log in [('canonical','run_canonical_qualified.py','canonical-test.log'),
                                ('clippy','run_clippy_qualified.py','clippy.log'),
                                ('format','run_format_qualified.py','format-check.log')]:
        outcome = read(f'tool/{label}-result.json')
        original = read(f'tool/{label}-inputs.json')
        assert original['patch'] == patch
        assert (outcome['exit'],outcome['stop'],outcome['changed_source']) == (0,None,False)
        content = files[f'tool/{log}']
        assert outcome['log'] == binding(content)
        assert files[f'tool/{script}']
        if label == 'canonical':
            stats = [tuple(map(int, row)) for row in re.findall(rb'^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;',content,re.M)]
            assert len(stats) == 17 and tuple(map(sum,zip(*stats))) == (762,0,32)
            assert not re.search(rb'^test result: FAILED',content,re.M)
            assert re.search(rb'^test associated_types/supertrait-projection-diamond\.rs\s+\.\.\. ok$',content,re.M)
            assert b'Name matcher tests: success' in content and b'Cross-format error tests passed' in content
            assert b'Program ocamlformat not found' in content
        elif label == 'format':
            assert original['ocamlformat']['version'] == '0.27.0'
            assert original['argv'][-2:] == ['--disable-promotion','@fmt'] and not content
        else:
            assert original['argv'][-1] == 'clippy'
    control = read('scope/result.json')
    trace = read('trace/result.json')
    assert control == trace and control['exit'] == 2 and not control['products']
    assert control['input'] == binding(files['scope/lifecycle356.llbc'])
    prototype = read('scope/as-bytes-prototype.json')
    assert prototype['opacity'] == 'Transparent' and prototype['body_kind'] == ['Structured']
    assert b'SharedStrBytes105.prototype requires actual body' not in files['scope/lifecycle356.stderr']
    log = files['trace/lifecycle356.stdout']
    excerpt = read('trace/join-excerpt.json')
    assert excerpt['full_trace'] == read('trace/lifecycle356-receipt.json')['stdout'] == binding(log)
    code = excerpt['match_failure'].encode()
    assert code == b'Could not find a matching abs in right environment'
    clean = re.sub(rb'\x1b\[[0-?]*[ -/]*[@-~]',b'',log).splitlines(keepends=True)
    start,end = excerpt['line_range_1indexed']
    part = b''.join(clean[start-1:end])
    assert files['trace/join-excerpt.txt'] == part and excerpt['excerpt'] == binding(part)
    assert code in part and b'Vec<behavior_core::admit::AdmissionError>' in part
    assert b'behavior_core::admit::typecheck::Ctx' in part and b'InterpJoin.ml, line 1571' in part
    candidate = read('single/composition.json')
    observation = read('single/lifecycle-native.json')
    scoped = read('single/result.json')
    assert candidate == observation['composition'] and scoped['source']['tree'] == candidate['tree']
    assert candidate['parent_tree'] == control['source']['tree']
    assert scoped['exit'] == 2 and not scoped['products']
    assert observation['observations']['parent']['run']['log'] == observation['observations']['candidate']['run']['log']
    assert observation['observations']['parent']['cases'] == observation['observations']['candidate']['cases'] == 150
    assert observation['existing_tests']['exit'] == 0
    assert files['single/parent-identity-boundary.jsonl'] == files['single/candidate-identity-boundary.jsonl']
    assert len(files['single/candidate-identity-boundary.jsonl'].splitlines()) == 10
    for folder,label in [('scope','lifecycle356'),('single','lifecycle359')]:
        result = read(f'{folder}/{label}-receipt.json')
        assert result['stdout'] == binding(files[f'{folder}/{label}.stdout'])
        assert b'Could not match the contexts' in files[f'{folder}/{label}.stdout']
        assert b'InterpJoin.ml, line 1571' in files[f'{folder}/{label}.stdout']
    return {'charon_canonical_rust_passed':762,'charon_canonical_rust_ignored':32,
            'charon_ocaml_and_clippy_and_fmt':'pass','lifecycle_observations':160,'lifecycle_join':'open'}


if __name__ == '__main__':
    print(verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).absolute().parent))
