"""Verify the exact ordinary constructors, successful handoff and composed result."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile
import textwrap


def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def unpack(root):
    index = json.loads((root / "archive-index.json").read_bytes())
    assert index["format"] == "core038.ordinary-operator-result478.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage478.tar.xz.part{number:02}"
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


OPERATORS = ('Eq', 'Ne', 'Lt', 'Le', 'Gt', 'Ge', 'Add', 'Sub', 'Mul', 'Div', 'And', 'Or',
             'Not', 'IsNone', 'IsSome', 'Some', 'ToDecimal', 'Unwrap', 'ValueOr')
SOURCE_TREE = '92c2ee27641f29440e8bc16128c384d2e4c63eda'


def verify(root):
    files = unpack(root)

    def read(name):
        return json.loads(files[name])

    def receipt(name, code, source=None):
        prefix = 'stage478/logs/' + name
        log = files[prefix + '.log']
        actual = read(prefix + '.json')
        assert actual['exit'] == code and actual['log'] == binding(log)
        if source:
            assert actual['source'] == binding(files['stage478/project/' + source + '.lean'])
        return log.decode()

    record = read('stage478/constructor-binding.json')
    source = files['prior/OperatorComplete476-Funs.lean']
    emitted = files['stage478/project/FinishConstructors.lean']
    assert record['source'] == binding(source) and record['module'] == binding(emitted)
    trial = read('prior/OperatorComplete476-result.json')
    assert trial['exit'] == 0 and trial['products']['Funs.lean'] == record['source']
    assert trial['source']['tree'] == SOURCE_TREE
    input_scope = read('prior/OperatorComplete476-acquisition-inventory.json')
    assert input_scope['input'] == trial['input'] and input_scope['source'] == trial['source']
    for name in ('operator', 'finish_operator'):
        assert input_scope['selected'][name]['opacity'] == 'Transparent'
    [owner] = re.findall(r'(?ms)^def admit.typecheck.Ctx.finish_operator\n.*?(?=^/-- |^end behavior_core\b)', source.decode())
    parts = re.split(r'(?m)^    \| wire\.OpName\.(\w+) =>\n', owner)
    arms = dict(zip(parts[1::2], parts[2::2], strict=True))
    assert tuple(record['body_digests']) == OPERATORS
    for index, name in enumerate(OPERATORS, 1):
        marker = f'          admit.typecheck.Ctx.finish_operator_loop{index} iter1 xs conversions\n'
        block = arms[name]
        assert block.count(marker) == 1
        after_fold = block.split(marker, 1)[1]
        [success, _] = after_fold.split('      | core.result.Result.Err code =>\n', 1)
        body = textwrap.indent(textwrap.dedent(success).rstrip(), '  ')
        assert record['body_digests'][name] == sha256(body.encode()).hexdigest()
        signature = f'def selected{name} (self : Context) (ty : Ty) (xs1 : Values) (loc : wire.Loc) : Result Output := do\n'
        assert (signature + body + '\n\n').encode() in emitted
        assert f'  | .{name} => selected{name} self ty xs loc\n'.encode() in emitted

    modules = ('FinishConstructors', 'FinishSuccessHandoff', 'FinishOrdinaryBinary', 'FinishOrdinaryUnary',
               'FinishSpecialUnary', 'FinishVariadic', 'FinishConstructionModel', 'FinishOrdinarySuccess',
               'CompleteOrdinarySuccess', 'CompleteOrdinaryResult')
    for name in modules:
        receipt(name, 0, name)

    audit = receipt('OrdinaryResultProofs', 0, 'OrdinaryResultProofs')
    proofs = re.findall(r"'([^']+)' (?:depends on axioms: \[(.*?)\]|does not depend on any axioms)", audit, re.S)
    roots = [name for name, _ in proofs]
    assert len(roots) == 19 and roots[-1] == 'CompleteOrdinaryResult.exactResult'
    assert roots == re.findall(r'^#print axioms (\S+)$', files['stage478/project/OrdinaryResultProofs.lean'].decode(), re.M)
    declared = {item.strip() for _, axes in proofs for item in axes.split(',') if item.strip()}
    assert not {'admit.typecheck.Ctx.operator', 'admit.typecheck.Ctx.finish_operator', 'sorryAx'}.intersection(declared)
    replay = receipt('ordinary-result-fresh-kernel', 0)
    replayed = set(re.findall(r'^Declared axiom in closure (\S+)$', replay, re.M))
    representation = set(re.findall(r'^axiom\s+(\S+)', files['prior/OperatorComplete476-TypesExternal.lean'].decode(), re.M))
    assert declared <= replayed <= declared | representation
    assert f'Fresh default kernel accepted {len(roots)} roots' in replay
    assert '(kernel) declaration type mismatch' in receipt('ordinary-result-substituted-proof', 1)
    for name in ('WrongBinaryOrder', 'WrongDecimalResultType', 'WrongConstructorOperator'):
        failure = receipt(name, 1, name).lower()
        assert any(token in failure for token in ('error: unsolved goals', 'type mismatch', 'rfl` failed')), failure
    return {'ordinary_operators': len(OPERATORS), 'roots': len(roots),
            'replay_axioms': len(replayed), 'negative_controls': 4}


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent
    print(json.dumps(verify(root), indent=2))
