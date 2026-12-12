"""Verify the operator control proofs and both checked generated module builds."""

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
    assert index["format"] == "core038.operator-control473.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage473.tar.xz.part{number:02}"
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


SOURCE = 'crates/behavior-core/src/admit/typecheck.rs'
TRIAL = '92c2ee27641f29440e8bc16128c384d2e4c63eda'
MAPS = {
    'axiom serde_json.map.Map (K : Type _) (V : Type _) : Type':
        'structure serde_json.map.Map (K : Type u) (V : Type v) where\n  entries : List (K × V)',
    'axiom alloc.collections.btree.map.BTreeMap (K : Type _) (V : Type _) (A :\n  Type _) : Type':
        'structure alloc.collections.btree.map.BTreeMap (K : Type u) (V : Type v) (A : Type w) where\n  entries : List (K × V)',
}


def verify(root):
    files = unpack(root)

    def read(name):
        return json.loads(files[name])

    def receipt(stage, name, code, source=None):
        prefix = f'stage{stage}/logs/' + name
        log = files[prefix + '.log']
        actual = read(prefix + '.json')
        assert actual['exit'] == code and actual['log'] == binding(log)
        if source:
            assert actual['source'] == binding(files[f'stage{stage}/project/' + source + '.lean'])
        return log.decode()

    def emitted_build(stage, module, filename, raw_prefix):
        recorded = read(f'stage{stage}/{filename}')
        assert set(recorded) == {'TypesExternal', 'Types', 'FunsExternal', 'Funs'}
        for name, pins in recorded.items():
            template = name + ('_Template' if name.endswith('External') else '')
            raw = files[f'{raw_prefix}/{template}.lean']
            checked = files[f'stage{stage}/project/{module}/{name}.lean']
            assert pins == {'emitted': binding(raw), 'checked': binding(checked)}
            if name == 'TypesExternal':
                model = raw.decode()
                for old, new in MAPS.items():
                    assert model.count(old) <= 1
                    model = model.replace(old, new)
                assert model == checked.decode() and model != raw.decode()
            else:
                assert raw == checked
            receipt(stage, module + '-' + name, 0, module + '/' + name)

    emitted_build(473, 'Operator471', 'raw-module-binding.json', 'stage471/generated')
    emitted_build(474, 'FinishOperator474', 'finish-module-binding.json', 'stage474/generated')
    actual = read('stage474/result.json')
    inventory = read('stage474/acquisition-inventory.json')
    scope = read('stage474/scope.json')
    native = read('stage474/whole-acquisition-receipt.json')
    translator = read('stage474/FinishOperator474-receipt.json')
    assert inventory['root'] == ['behavior_core', 'admit', 'typecheck', 'finish_operator']
    assert inventory['input'] == native['intermediate'] == actual['input']
    assert inventory['source'] == actual['source'] == scope['source']
    assert native['input_tree'] == actual['source']['tree'] == TRIAL
    assert native['exit'] == translator['exit'] == actual['exit'] == 0
    assert not native['stop'] and not translator['stop']
    assert inventory['functions']['Transparent'] == 112
    options = inventory['compiler_options']
    assert options['start_from'] == scope['start_from'] and options['opaque'] == scope['explicit_opaque_items']
    assert not any(options[name] for name in ('include', 'exclude', 'no_typecheck', 'no_normalize', 'skip_borrowck'))
    assert read('stage474/source-after.json') == {**actual['source'], 'unchanged': True}
    assert inventory['source_file'] == read('stage474/source-before.json')['files'][SOURCE]
    leaves = read('stage474/opaque-declarations.json')
    assert {row['path'][-1] for row in leaves if row['reached']} == {'sha256_chunks', 'type_error'}
    for name in ('stdout', 'stderr'):
        assert native[name] == binding(files[f'stage474/whole-acquisition.{name}'])
        assert translator[name] == binding(files[f'stage474/FinishOperator474.{name}'])
    assert len(actual['products']) == 6
    for name, pin in actual['products'].items():
        assert pin == binding(files['stage474/generated/' + name])

    control = read('stage473/control-binding.json')
    graft = files['stage473/project/OperatorControl.lean'].decode()
    raw = files['stage471/generated/Funs.lean']
    raw_externals = files['stage471/generated/FunsExternal_Template.lean']
    assert control['graft'] == binding(graft.encode())
    assert control['emitted'] == binding(raw) and control['external'] == binding(raw_externals)
    assert raw.decode().count(control['guard']) == 1 and graft.count(control['guard']) == 1
    assert raw.decode().count(control['operator']) == 1
    expected = control['operator'].replace('def admit.typecheck.Ctx.operator\n',
                                           'def ' + control['checked_operator_name'] + '\n', 1)
    assert graft.count(expected) == 1
    constructors = re.findall(r'^  \| wire\.OpName\.(\w+) =>', control['operator'], re.M)
    assert len(constructors) == len(set(constructors)) == 25
    assert control['shared_helpers'] == ['admit.typecheck.Ctx.err', 'admit.AdmissionError.new', 'semantic.expr.Expr.new']
    for helper in control['shared_helpers']:
        pattern = rf'(?ms)^def {re.escape(helper)}(?=\s).*?(?=^/-- |^end behavior_core\b)'
        [actual_helper] = re.findall(pattern, raw.decode())
        [prior_helper] = re.findall(pattern, files['prior/Funs.lean'].decode())
        assert actual_helper.strip() == prior_helper.strip()
    for external in control['external_declarations']:
        assert raw_externals.decode().count(external) == 1 and graft.count(external) == 1

    names = ('OperatorControl', 'OperatorBranchModel', 'OperatorRefusal', 'OperatorOrdinary',
             'OperatorCount', 'OperatorCountHash', 'OperatorCountIdentity')
    for name in names:
        receipt(473, name, 0, name)
    audit = receipt(473, 'OperatorResultProofs', 0, 'OperatorResultProofs')
    proofs = re.findall(r"'([^']+)' (?:depends on axioms: \[(.*?)\]|does not depend on any axioms)", audit, re.S)
    roots = [name for name, _ in proofs]
    assert len(roots) == 10 and roots[-1] == 'OperatorCountIdentity.exactAllowedCount'
    assert roots == re.findall(r'^#print axioms (\S+)$', files['stage473/project/OperatorResultProofs.lean'].decode(), re.M)
    declared = {item.strip() for _, axes in proofs for item in axes.split(',') if item.strip()}
    assert not {'admit.typecheck.Ctx.expr', 'sorryAx'}.intersection(declared)
    replay = receipt(473, 'operator-result-fresh-kernel', 0)
    replayed = set(re.findall(r'^Declared axiom in closure (\S+)$', replay, re.M))
    representation = set(re.findall(r'^axiom\s+(\S+)', files['prior/TypesExternal.lean'].decode(), re.M))
    assert declared <= replayed <= declared | representation
    assert f'Fresh default kernel accepted {len(roots)} roots' in replay
    assert '(kernel) declaration type mismatch' in receipt(473, 'operator-result-substituted-proof', 1)
    for name in ('WrongSetOperatorRoute', 'WrongOperatorFailure', 'WrongCountFrame'):
        failure = receipt(473, name, 1, name)
        assert any(token in failure.lower() for token in ('error: unsolved goals', 'type mismatch', 'rfl` failed'))
    return {'roots': len(roots), 'replay_axioms': len(replayed), 'negative_controls': 4,
            'finish_transparent_functions': inventory['functions']['Transparent'], 'full_module_builds': 2}


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent
    print(json.dumps(verify(root), indent=2))
