"""Verify the combined operator module, proof replay and source binding."""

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
    assert index["format"] == "core038.composed-operator477.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage477.tar.xz.part{number:02}"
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


def declaration(source, name):
    marker = rf'(?ms)^def {re.escape(name)}(?=\s).*?(?=^/-- |^end behavior_core\b)'
    [declaration] = re.findall(marker, source)
    return declaration.strip()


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

    scope = read('stage476/scope.json')
    result = read('stage476/result.json')
    inventory = read('stage476/acquisition-inventory.json')
    acquire = read('stage476/whole-acquisition-receipt.json')
    translate = read('stage476/OperatorComplete476-receipt.json')
    assert result['exit'] == acquire['exit'] == translate['exit'] == 0
    assert not acquire['stop'] and not translate['stop']
    assert inventory['input'] == result['input'] == acquire['intermediate']
    assert inventory['source'] == result['source'] == scope['source']
    assert result['source']['tree'] == acquire['input_tree'] == TRIAL
    assert inventory['root'] == ['behavior_core', 'admit', 'typecheck', 'operator']
    assert {name: declaration['opacity'] for name, declaration in inventory['selected'].items()} == {
        'operator': 'Transparent', 'finish_operator': 'Transparent', 'expr': 'Opaque',
        'query': 'Opaque', 'type_error': 'Opaque'}
    options = inventory['compiler_options']
    assert options['start_from'] == scope['start_from'] and options['opaque'] == scope['explicit_opaque_items']
    assert not any(options[name] for name in ('include', 'exclude', 'no_typecheck', 'no_normalize', 'skip_borrowck'))
    assert inventory['source_file'] == read('stage476/source-before.json')['files'][SOURCE]
    assert read('stage476/source-after.json') == {**result['source'], 'unchanged': True}
    for name in ('stdout', 'stderr'):
        assert acquire[name] == binding(files[f'stage476/whole-acquisition.{name}'])
        assert translate[name] == binding(files[f'stage476/OperatorComplete476.{name}'])
    assert len(result['products']) == 6
    for name, pin in result['products'].items():
        assert pin == binding(files['stage476/generated/' + name])

    compiled = read('stage476/complete-module-binding.json')
    assert set(compiled) == {'TypesExternal', 'Types', 'FunsExternal', 'Funs'}
    for name, pair in compiled.items():
        template = name + ('_Template' if name.endswith('External') else '')
        raw = files[f'stage476/generated/{template}.lean']
        actual = files[f'stage476/project/OperatorComplete476/{name}.lean']
        assert pair == {'emitted': binding(raw), 'checked': binding(actual)}
        if name == 'TypesExternal':
            model = raw.decode()
            for old, new in MAPS.items():
                assert model.count(old) <= 1
                model = model.replace(old, new)
            assert model == actual.decode() and model != raw.decode()
        else:
            assert raw == actual
        receipt(476, 'OperatorComplete476-' + name, 0, 'OperatorComplete476/' + name)

    combined = files['stage476/generated/Funs.lean'].decode()
    upper = files['prior/Operator471-Funs.lean'].decode()
    lower = files['prior/FinishOperator474-Funs.lean'].decode()
    prefix = 'admit.typecheck.Ctx.'
    for method, previous, count in (('operator', upper, 21), ('finish_operator', lower, 20)):
        names = [prefix + method] + [f'{prefix}{method}_loop{i}{kind}'
                                    for i in range(count) for kind in ('', '.body')]
        for name in names:
            assert declaration(combined, name) == declaration(previous, name), name
    for helper in ('admit.typecheck.convert', 'admit.typecheck.make_some', 'admit.typecheck.make_to_decimal',
                   'decimal.Dec.from_i64', 'wire.Loc.Insts.CoreCloneClone.clone', 'semantic.expr.Expr.new',
                   'semantic.types.Type.Insts.CoreCloneClone.clone'):
        assert declaration(combined, helper) == declaration(lower, helper), helper

    bindings = read('stage477/upper-proof-binding.json') | read('stage477/finishing-proof-binding.json')
    assert len(bindings) == 12
    for name, pin in bindings.items():
        prior = files['prior/' + name + '.lean']
        target = files['stage477/project/' + name + '.lean']
        assert pin['source'] == binding(prior) and pin['retargeted'] == binding(target)
        replica = prior.decode()
        replica = replica.replace('public import OperatorLoops', 'public import OperatorComplete476.Funs')
        replica = replica.replace('public import OperatorControl\npublic import OperatorArgumentDispatch',
                                  'public import OperatorLoopCopies\npublic import OperatorArgumentFold')
        replica = replica.replace('admit.typecheck.Ctx.operator_candidate', 'admit.typecheck.Ctx.operator')
        replica = replica.replace('OperatorArgumentDispatch.branchesAgree', 'OperatorArgumentFold.agrees')
        replica = replica.replace('OperatorArgumentDispatch.exactDispatchedLoop', 'OperatorArgumentFold.exactLoop')
        replica = replica.replace('public import FinishOperator474.Funs', 'public import OperatorComplete476.Funs')
        assert replica.encode() == target
        receipt(477, name, 0, name)

    for name in ('CompleteReferenceOperator', 'CompleteTypeFailure'):
        receipt(477, name, 0, name)
    audit = receipt(477, 'CompleteOperatorProofs', 0, 'CompleteOperatorProofs')
    proofs = re.findall(r"'([^']+)' (?:depends on axioms: \[(.*?)\]|does not depend on any axioms)", audit, re.S)
    roots = [name for name, _ in proofs]
    assert len(roots) == 31 and roots[-2:] == ['CompleteReferenceOperator.exactReferenceOperator',
                                              'CompleteTypeFailure.exactTypeFailure']
    assert roots == re.findall(r'^#print axioms (\S+)$', files['stage477/project/CompleteOperatorProofs.lean'].decode(), re.M)
    declared = {item.strip() for _, axes in proofs for item in axes.split(',') if item.strip()}
    assert not {'admit.typecheck.Ctx.operator', 'admit.typecheck.Ctx.finish_operator', 'sorryAx'}.intersection(declared)
    replay = receipt(477, 'complete-operator-fresh-kernel', 0)
    replayed = set(re.findall(r'^Declared axiom in closure (\S+)$', replay, re.M))
    representation = set(re.findall(r'^axiom\s+(\S+)',
        files['stage476/project/OperatorComplete476/TypesExternal.lean'].decode(), re.M))
    assert declared <= replayed <= declared | representation
    assert f'Fresh default kernel accepted {len(roots)} roots' in replay
    assert '(kernel) declaration type mismatch' in receipt(477, 'complete-operator-substituted-proof', 1)
    for name in ('WrongReferenceOption', 'WrongConversionOrder', 'WrongTypeFailureSignature'):
        failure = receipt(477, name, 1, name).lower()
        assert any(token in failure for token in ('error: unsolved goals', 'type mismatch', 'rfl` failed')), failure
    return {'roots': len(roots), 'replay_axioms': len(replayed), 'negative_controls': 4,
            'transparent_functions': inventory['functions']['Transparent'], 'conversion_loops': 19,
            'composed_results': len(roots[-2:])}


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent
    print(json.dumps(verify(root), indent=2))
