"""Verify the emitted operator loops, source graft, and exact traversal proof."""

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
    assert index["format"] == "core038.operator-argument-fold472.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage472.tar.xz.part{number:02}"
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


PATTERN = r'^def admit\.typecheck\.Ctx\.operator_loop([0-9]+)(\.body)?\n'


def verify(root):
    files = unpack(root)
    raw = files['raw/Funs.lean'].decode()
    graft = json.loads(files['stage472/loop-graft.json'])
    assert graft['emitted'] == binding(raw.encode())
    expected = {}
    for match in re.finditer(PATTERN, raw, re.M):
        end = raw.index('\n/-- ', match.start())
        expected[(int(match[1]), '.body' if match[2] else 'wrapper')] = raw[match.start():end].strip()
    assert len(expected) == 42 and set(graft['loops']) == {str(i) for i in range(21)}
    combined = files['stage472/project/OperatorLoops.lean'].decode()
    assert graft['graft'] == binding(combined.encode())
    bodies = {}
    for match in re.finditer(PATTERN, combined, re.M):
        next_declaration = re.search(r'(?m)^def |^end behavior_core$', combined[match.end():])
        assert next_declaration
        end = match.end() + next_declaration.start()
        bodies[(int(match[1]), '.body' if match[2] else 'wrapper')] = combined[match.start():end].strip()
    assert bodies == expected
    for (number, name), body in bodies.items():
        assert graft['loops'][str(number)][name] == binding(body.encode())

    def receipt(name, code, source=None):
        prefix = 'stage472/logs/' + name
        log = files[prefix + '.log']
        actual = json.loads(files[prefix + '.json'])
        assert actual['exit'] == code and actual['log'] == binding(log)
        if source:
            assert actual['source'] == binding(files['stage472/project/' + source + '.lean'])
        return log.decode()

    for name in ('OperatorLoops', 'OperatorLoopCopies', 'OperatorArgumentFold', 'OperatorArgumentDispatch'):
        receipt(name, 0, name)
    audit = receipt('OperatorArgumentProofs', 0, 'OperatorArgumentProofs')
    records = re.findall(r"'([^']+)' (?:depends on axioms: \[(.*?)\]|does not depend on any axioms)", audit, re.S)
    roots = [name for name, _ in records]
    assert len(roots) == 25 and roots[-1] == 'OperatorArgumentDispatch.exactDispatchedLoop'
    assert roots == re.findall(r'^#print axioms (\S+)$', files['stage472/project/OperatorArgumentProofs.lean'].decode(), re.M)
    leaves = {item.strip() for _, axes in records for item in axes.split(',') if item.strip()}
    assert not {'admit.typecheck.Ctx.expr', 'sorryAx'}.intersection(leaves)
    assert {'admit.typecheck.Ctx.operator', 'admit.typecheck.Ctx.non_operator'} <= leaves
    replay = receipt('argument-fold-fresh-kernel', 0)
    actual_leaves = set(re.findall(r'^Declared axiom in closure (\S+)$', replay, re.M))
    type_axioms = set(re.findall(r'^axiom\s+(\S+)', files['prior/TypesExternal.lean'].decode(), re.M))
    assert leaves <= actual_leaves <= leaves | type_axioms
    assert f'Fresh default kernel accepted {len(roots)} roots' in replay
    assert '(kernel) declaration type mismatch' in receipt('argument-fold-substituted-proof', 1)
    for control in ('WrongArgumentOrder', 'ForgetArgumentRefusal'):
        assert 'error: unsolved goals' in receipt(control, 1, control)
    return {'roots': len(roots), 'proof_axioms': len(leaves), 'replay_axioms': len(actual_leaves), 'loop_copies': len(expected) // 2, 'negative_controls': 3}


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent
    print(json.dumps(verify(root), indent=2))
