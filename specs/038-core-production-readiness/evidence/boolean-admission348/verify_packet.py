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
    assert index["format"] == "core038.boolean-admission348.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage348.tar.xz.part{number:02}"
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

    parent = read('whole-before/result.json')
    comparison = read('whole/diagnostic-comparison.json')
    assert comparison['previous_count'] == 17 and comparison['count'] == 16
    assert comparison['added'] == [['Unreachable', ['behavior_core::pretty::text_in']]]
    assert len(comparison['removed']) == 2
    assert any('effect_target' in row[1][0] and 'non-endable' in row[0] for row in comparison['removed'])
    assert any(row == ['Unexpected', ['behavior_core::pretty::text_in']] for row in comparison['removed'])
    patch = read('whole/composition.json')
    result = read('whole/result.json')
    assert parent['source']['tree'] == patch['parent_tree']
    assert result['source']['tree'] == patch['tree']
    assert parent['input'] != result['input']
    assert parent['exit'] == result['exit'] == 2 and not parent['products'] and not result['products']
    assert read('whole/whole344-receipt.json')['stdout'] == binding(files['whole/whole344.stdout'])
    assert read('whole-before/whole340-receipt.json')['stdout'] == binding(files['whole-before/whole340.stdout'])
    native = read('whole/iteration-native.json')
    assert native['composition'] == patch
    baseline, candidate = [native['results'][name] for name in ('baseline', 'variant')]
    assert native['library'] != native['baseline_library']
    for subset, filename, cases in [('candidate_arguments', 'variant-candidate-observations.log', 46),
                                    ('admission202', 'variant-admission202.log', 202),
                                    ('graphs512', 'variant-graphs512.log', 512)]:
        def observation(arm):
            if subset == 'candidate_arguments':
                return arm[subset]
            return arm['admissions']['matrices'][subset]
        left, right = observation(baseline), observation(candidate)
        assert left['cases'] == right['cases'] == cases
        assert left['run']['exit'] == right['run']['exit'] == 0
        assert left['run']['log'] == right['run']['log'] == binding(files['whole/' + filename])
        assert len(files['whole/' + filename].splitlines()) == cases
    assert native['count'] == 46 + 202 + 512

    previous_tree = patch['tree']
    life_out = None
    for trial, helper in [('lifecycle345', b'::lifecycle'), ('lifecycle347', b'::creation_field_values')]:
        prefix = trial + '/'
        changed = read(prefix + 'composition.json')
        lifecycle = read(prefix + 'lifecycle-native.json')
        result = read(prefix + 'result.json')
        assert changed['parent_tree'] == previous_tree and lifecycle['composition'] == changed
        previous_tree = changed['tree']
        assert result['source']['tree'] == previous_tree and result['exit'] == 2 and not result['products']
        output = files[prefix + 'candidate-lifecycle-admission.log']
        assert life_out in (None, output)
        life_out = output
        assert len(output.splitlines()) == 150
        assert lifecycle['corpus'] == binding(files['lifecycle345/lifecycle-corpus.json'])
        parent_build, variant_build = [lifecycle['observations'][arm] for arm in ('parent', 'candidate')]
        assert parent_build['binary'] != variant_build['binary']
        for build in (parent_build, variant_build):
            assert build['cases'] == 150 and build['run']['exit'] == build['compilation']['exit'] == 0
            assert build['run']['log'] == binding(output)
        tests = files[prefix + 'existing-tests.log']
        assert lifecycle['existing_tests']['exit'] == 0 and lifecycle['existing_tests']['log'] == binding(tests)
        assert re.findall(rb'test result: ok\. (\d+) passed; 0 failed;', tests) == [b'5', b'3', b'3']
        log = files[prefix + trial + '.stdout']
        assert read(prefix + trial + '-receipt.json')['stdout'] == binding(log)
        assert b'Nested borrows are not supported yet' in log and helper in log

    direct = read('boolean/direct-result.json')
    assert direct['exit'] == 0
    assert direct['source']['tree'] == '3a5713d429de2a52feacbe493f137715fce5d9ae'
    assert direct['products']['Funs.lean'] == binding(files['boolean/Funs.lean'])
    for module in ('BooleanTyping', 'BooleanExact', 'BooleanConversion', 'BooleanConstruction', 'WrongBooleanConstruction'):
        receipt = read(f'boolean/logs/{module}.json')
        assert receipt['exit'] == int(module.startswith('Wrong'))
        assert receipt['source'] == binding(files[f'boolean/project/{module}.lean'])
        assert receipt['log'] == binding(files[f'boolean/logs/{module}.log'])
    for check, exit_code, marker in [('boolean-fresh-kernel', 0, b'Fresh default kernel accepted 4 roots'),
                                     ('boolean-substituted-proof', 1, b'(kernel) declaration type mismatch')]:
        log = files[f'boolean/logs/{check}.log']
        receipt = read(f'boolean/logs/{check}.json')
        assert receipt['exit'] == exit_code and receipt['log'] == binding(log)
        assert marker in log and b'sorryAx' not in log
    assert b'Selected closure contained 6593 declarations' in files['boolean/logs/boolean-fresh-kernel.log']
    wrong = files['boolean/logs/WrongBooleanConstruction.log']
    assert b'unsolved goals' in wrong and b'TypeCode.TypeMismatch' in wrong and b'TypeCode.OpNotAllowed' in wrong
    gate = read('tool/canonical-result.json')
    gate_log = files['tool/canonical-test.log']
    assert gate['exit'] == 2 and gate['stop'] is None and not gate['changed_source']
    assert gate['log'] == binding(gate_log)
    assert b'Library "visitors.ppx" not found' in gate_log and b'Library "ppx_deriving_hash" not found' in gate_log
    return {'native_cases': 760, 'lifecycle_cases_per_candidate': 150, 'whole_diagnostics': [17, 16],
            'fresh_boolean_roots': 4, 'closure_declarations': 6593, 'negative_controls': 2}


if __name__ == '__main__':
    print(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent))
