"""Verify the exact dispatch graft, fresh Lean replay, and operator analysis and native evidence."""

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
    assert index["format"] == "core038.expression-dispatch470.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage470.tar.xz.part{number:02}"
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


SCOPES = {465: 'ExprFull465', 466: 'ExprDispatch466', 467: 'ExprNonOperator467',
          468: 'Operator468', 471: 'Operator471'}
SOURCE = 'crates/behavior-core/src/admit/typecheck.rs'


def diagnostics(data):
    clean = re.sub(rb'\x1b\[[0-9;?]*[A-Za-z]', b'', data).decode()
    pattern = r"^\[Error\] (.+)\n(?:(?:Name pattern|Definition span): [^\n]+\n)*Source: '(.+?)', lines ([^\n;]+)"
    rows = [{"message": message, "file": path, "span": span,
             "wrapper": message.startswith('Could not translate the ')}
             for message, path, span in re.findall(pattern, clean, re.M)]
    assert len(rows) == len(re.findall(r'^\[Error\]', clean, re.M))
    return rows


def verify(root):
    files = unpack(root)

    def read(name):
        return json.loads(files[name])

    def receipt(name, code, source=None):
        prefix = 'stage470/logs/' + name
        log = files[prefix + '.log']
        actual = read(prefix + '.json')
        assert actual['exit'] == code and actual['log'] == binding(log)
        if source:
            assert actual['source'] == binding(files['stage470/project/' + source + '.lean'])
        return log.decode()

    graph = read('stage470/compile-graph.json')
    for name, row in graph.items():
        relative = name.replace('.', '/')
        proof = files['stage470/project/' + relative + '.lean']
        assert row['binding'] == binding(proof)
        log = read('stage470/logs/' + relative.replace('/', '-') + '.json')
        assert log['exit'] == 0 and log['source'] == row['binding']
    audit = receipt('ExpressionLifecycleProofs', 0, 'ExpressionLifecycleProofs')
    records = re.findall(r"'([^']+)' depends on axioms: \[(.*?)\]", audit, re.S)
    roots = [name for name, _ in records]
    assert len(roots) == 31 and roots[-1] == 'CreationEntryFromExpression.exactLifecycle'
    assert roots == re.findall(r'^#print axioms (\S+)$', files['stage470/project/ExpressionLifecycleProofs.lean'].decode(), re.M)
    leaves = {leaf.strip() for _, axes in records for leaf in axes.split(',')}
    assert not {'admit.typecheck.Ctx.expr', 'sorryAx'}.intersection(leaves)
    assert {'admit.typecheck.Ctx.operator', 'admit.typecheck.Ctx.non_operator'} <= leaves
    replay = receipt('expression-lifecycle-fresh-kernel', 0)
    assert leaves == set(re.findall(r'^Declared axiom in closure (\S+)$', replay, re.M))
    assert f'Fresh default kernel accepted {len(roots)} roots' in replay
    assert '(kernel) declaration type mismatch' in receipt('expression-lifecycle-substituted-proof', 1)
    for control, token in (('WrongOperatorLocation', '{ file := expression.loc.file, line := 0#u64 }'),
                           ('WrongIdentityCode', 'UNKNOWN_ENTITY')):
        failure = receipt(control, 1, control)
        assert 'error: unsolved goals' in failure and token in failure

    graft = read('stage470/expression-binding.json')
    raw_body = graft['raw_body']
    external = files['stage466/generated/FunsExternal_Template.lean']
    raw = files['stage466/generated/Funs.lean']
    before = files['prior/FunsExternal.lean']
    after = files['stage470/project/Lifecycle452/FunsExternal.lean']
    for name, data in (('raw', raw), ('external', external), ('before', before), ('after', after)):
        assert graft[name] == binding(data)
    assert raw.decode().count(raw_body) == 1
    assert raw_body.count('admit.typecheck.Ctx.non_operator self w') == 11
    assert raw_body.count('admit.typecheck.Ctx.operator self op s w.loc') == 1
    assert all(external.decode().count(leaf) == 1 for leaf in graft['boundary'])
    replacement = '\n\n'.join(graft['boundary'] + ['noncomputable ' + raw_body])
    assert before.decode().count(graft['replaced_axiom']) == 1
    assert after.decode() == before.decode().replace(graft['replaced_axiom'], replacement)

    scopes = {}
    for number, name in SCOPES.items():
        prefix = f'stage{number}/'
        acquisition = read(prefix + 'whole-acquisition-receipt.json')
        result = read(prefix + 'result.json')
        declared = read(prefix + 'scope.json')
        assert acquisition['exit'] == 0 and not acquisition['stop']
        assert declared['source'] == result['source']
        assert acquisition['input_tree'] == result['source']['tree']
        assert acquisition['intermediate'] == result['input']
        translate = read(prefix + name + '-receipt.json')
        assert not translate['stop'] and translate['exit'] == result['exit']
        for stream in ('stdout', 'stderr'):
            assert acquisition[stream] == binding(files[prefix + 'whole-acquisition.' + stream])
            assert translate[stream] == binding(files[prefix + name + '.' + stream])
        report = diagnostics(files[prefix + name + '.stdout'])
        if number in (466, 471):
            assert result['exit'] == 0 and len(result['products']) == 6 and not report
        else:
            assert result['exit'] == 2 and result['products'] == {} and report
        for item, digest in result['products'].items():
            assert digest == binding(files[prefix + 'generated/' + item])
        primary = [row for row in report if not row['wrapper']]
        if number == 468:
            assert len(primary) == 1 and primary[0]['file'] == SOURCE and primary[0]['span'] == '821:8-826:9'
        scopes[number] = {'primary': len(primary), 'wrappers': len(report) - len(primary),
                          'outputs': len(result['products'])}
        if number in (466, 468, 471):
            llbc = files[prefix + name + '.llbc']
            assert binding(llbc) == result['input']
            document = json.loads(llbc)
            assert document['has_errors'] is False
            ir = document['translated']
            root_scope = [row for row in ir['fun_decls'] if row and row['item_meta']['started_from']]
            assert len(root_scope) == 1 and isinstance(root_scope[0]['body'], dict)
            root_name = 'expr' if number == 466 else 'operator'
            assert [part['Ident'][0] for part in root_scope[0]['item_meta']['name'] if 'Ident' in part][-1] == root_name
            [source] = [row for row in ir['files'] if row and row['crate_name'] == 'behavior_core'
                        and row['name'].get('Local') == SOURCE]
            target = read(prefix + 'source-before.json')['files'][SOURCE]
            assert target == binding(source['contents'].encode())
            assert read(prefix + 'source-after.json') == {**result['source'], 'unchanged': True}

    for name in ('TypesExternal', 'Types'):
        path = f'stage472/raw/Operator471-{name}'
        check = read(path + '.json')
        source = 'TypesExternal_Template' if name == 'TypesExternal' else name
        assert check['source'] == binding(files[f'stage471/generated/{source}.lean'])
        assert check['log'] == binding(files[path + '.log'])
        assert check['exit'] == (0 if name == 'TypesExternal' else 1)
    assert b'(kernel)' in files['stage472/raw/Operator471-Types.log']
    assert b'non valid occurrence of the datatypes being declared' in files['stage472/raw/Operator471-Types.log']

    native = read('stage471/operator-native-result.json')
    assert native['source']['tree'] == read('stage471/result.json')['source']['tree']
    assert native['source']['parent_tree'] == read('stage466/result.json')['source']['tree']
    assert native['build']['exit'] == 0 and native['build']['log'] == binding(files['stage471/native-build.log'])
    tests = files['stage471/operator-existing-tests.log']
    assert native['tests']['exit'] == 0 and native['tests']['log'] == binding(tests)
    counts = re.findall(rb'^test result: ok\. (\d+) passed; 0 failed;', tests, re.M)
    assert list(map(int, counts)) == [4, 5, 5, 3, 3]
    assert native['observations'].keys() == {'general', 'lifecycle', 'mixed'}
    for family, count in (('general', 202), ('lifecycle', 150), ('mixed', 4)):
        row = native['observations'][family]
        inputs = files[f'stage471/inputs/{family}.json']
        outputs = files[f'stage471/{family}-candidate.jsonl']
        assert row['inputs'] == binding(inputs) and row['cases'] == len(json.loads(inputs)) == count
        assert len(outputs.splitlines()) == count
        assert row['arms']['parent']['binary'] != row['arms']['candidate']['binary']
        for arm in row['arms'].values():
            assert arm['run']['exit'] == 0 and arm['run']['log'] == binding(outputs)
    return {'roots': len(roots), 'axioms': len(leaves), 'scopes': scopes,
            'operator_exact_comparisons': 356, 'operator_native_tests': sum(map(int, counts))}


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent
    print(json.dumps(verify(root), indent=2))
