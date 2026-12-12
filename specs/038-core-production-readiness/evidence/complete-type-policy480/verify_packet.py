"""Verify the complete type policy and original Rust comparison packet."""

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
    assert index["format"] == "core038.complete-type-policy480.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage480.tar.xz.part{number:02}"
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



TRIAL = '92c2ee27641f29440e8bc16128c384d2e4c63eda'
RELEASE = 'ae316a7ae4d1e1a6d19cdbce369498aabdff9095'
FORBIDDEN = {
    'sorryAx', 'semantic.types.type_of_op', 'semantic.types.exact_op',
    'semantic.types.type_of_general_op', 'semantic.types.exact_op_inner',
    'semantic.types.type_equality', 'semantic.types.type_ordered_comparison',
    'semantic.types.type_add_sub', 'semantic.types.type_multiplication', 'semantic.types.type_division',
    'semantic.types.type_boolean_list', 'semantic.types.type_boolean_list_loop', 'semantic.types.type_value_or',
    'semantic.types.check_arity', 'semantic.types.coerce', 'semantic.types.Type.Insts.CoreCmpPartialEqType.eq',
    'admit.typecheck.Ctx.operator', 'admit.typecheck.Ctx.finish_operator',
}

def verify(root):
    files = unpack(root)

    def read(name):
        return json.loads(files[name])

    def receipt(name, code, source=None):
        prefix = 'stage480/logs/' + name
        log = files[prefix + '.log']
        actual = read(prefix + '.json')
        assert actual['exit'] == code and actual['log'] == binding(log)
        if source:
            assert actual['source'] == binding(files['stage480/project/' + source + '.lean'])
        return log.decode()

    translated = read('prior/OperatorComplete476-result.json')
    raw = files['prior/OperatorComplete476-Funs.lean']
    assert translated['exit'] == 0 and translated['source']['tree'] == TRIAL
    assert translated['products']['Funs.lean'] == binding(raw)
    inventory = read('prior/OperatorComplete476-acquisition-inventory.json')
    assert inventory['input'] == translated['input'] and inventory['source'] == translated['source']
    assert inventory['functions']['Transparent'] == 119
    for name in FORBIDDEN - {'sorryAx'}:
        assert re.search(r'^def ' + re.escape(name) + r'\b', raw.decode(), re.M), name

    for name in ('GeneralTypingUnary', 'GeneralTypeRelation', 'GeneralTypingBoolean', 'GeneralNumericDispatch',
                 'GeneralTypingOptions', 'GeneralTypingPolicy', 'CompleteTypePolicy'):
        receipt(name, 0, name)
    audit = receipt('CompleteTypingProofs', 0, 'CompleteTypingProofs')
    proofs = re.findall(r"'([^']+)' (?:depends on axioms: \[(.*?)\]|does not depend on any axioms)", audit, re.S)
    roots = [name for name, _ in proofs]
    assert len(roots) == 22 and roots[-1] == 'CompleteTypePolicy.exactOrdinaryOperator'
    assert roots == re.findall(r'^#print axioms (\S+)$', files['stage480/project/CompleteTypingProofs.lean'].decode(), re.M)
    declared = {item.strip() for _, axes in proofs for item in axes.split(',') if item.strip()}
    assert not FORBIDDEN.intersection(declared)
    representation = set(re.findall(r'^axiom\s+(\S+)', files['prior/OperatorComplete476-TypesExternal.lean'].decode(), re.M))
    primitives = set(re.findall(r'^axiom\s+(\S+)', files['prior/OperatorComplete476-FunsExternal.lean'].decode(), re.M))
    replay = receipt('complete-typing-fresh-kernel', 0)
    replayed = set(re.findall(r'^Declared axiom in closure (\S+)$', replay, re.M))
    assert declared <= replayed <= declared | representation
    assert replayed <= representation | primitives | {'propext', 'Classical.choice', 'Quot.sound'}
    assert f'Fresh default kernel accepted {len(roots)} roots' in replay
    assert '(kernel) declaration type mismatch' in receipt('complete-typing-substituted-proof', 1)
    for name in ('WrongBooleanArity', 'WrongEmptyMembership', 'WrongOptionConversionDirection'):
        failure = receipt(name, 1, name).lower()
        assert any(token in failure for token in ('error: unsolved goals', 'type mismatch', 'rfl` failed')), failure

    native = read('stage480/native-types.json')
    assert (native['release'], native['trial']) == (RELEASE, TRIAL)
    sources, rows = {}, {}
    for arm, expected in (('release', 0), ('trial', 0), ('mutation', 101)):
        label = 'native-types-' + arm
        sources[arm] = files[f'stage480/native/{arm}/types.rs']
        arm_record = native['runs'][arm]
        assert arm_record['source'] == binding(sources[arm])
        assert arm_record['cases'] == 30_264 and arm_record['explicit'] == expected
        receipt(label + '-build', 0)
        raw_observations = receipt(label + '-observations', 0)
        assert arm_record['observations'] == binding(raw_observations.encode())
        observations = raw_observations.splitlines()
        assert len(observations) == 30_265 and observations[-1] == '30264 cases'
        rows[arm] = [row.split('\t', 2) for row in observations[:-1]]
        explicit = receipt(label + '-explicit', expected)
        if expected == 0:
            assert explicit.strip() == '6 typing boundary expectations matched'
        else:
            assert 'assertion `left == right` failed' in explicit
    assert sources['release'] != sources['trial']
    assert sources['trial'].count(b'Ok((Type::Bool, vec![Conv::Keep, Conv::Some]))') == 1
    assert sources['mutation'] == sources['trial'].replace(
        b'Ok((Type::Bool, vec![Conv::Keep, Conv::Some]))', b'Ok((Type::Bool, vec![Conv::Some, Conv::Keep]))')
    assert native['runs']['release']['binary'] != native['runs']['trial']['binary']
    assert rows['release'] == rows['trial']
    assert [row[:2] for row in rows['trial']] == [row[:2] for row in rows['mutation']]
    differences = sum(left[2] != right[2] for left, right in zip(rows['trial'], rows['mutation'], strict=True))
    assert differences == 6
    return {'roots': len(roots), 'replay_axioms': len(replayed), 'native_cases': len(rows['release']),
            'changed_native_cases': differences, 'negative_controls': 5}


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent
    print(json.dumps(verify(root), indent=2))
