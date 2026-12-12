"""Verify the diagnostic proof, strict-lowering controls and native evidence."""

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
    assert index["format"] == "core038.operator-diagnostics482.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage482.tar.xz.part{number:02}"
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




RELEASE = 'ae316a7ae4d1e1a6d19cdbce369498aabdff9095'
TRIAL = '92c2ee27641f29440e8bc16128c384d2e4c63eda'
CANDIDATE = '075265e465e45cf3ac4654e87102037722c8738e'
NEXT = 'e74adcea7ec1ea99b6e940eeac8855f86ad42462'


def verify(root):
    files = unpack(root)

    def read(name):
        return json.loads(files[name])

    for stage, tree, line in ((481, TRIAL, 494), (482, CANDIDATE, 507)):
        prefix = f'stage{stage}/'
        receipt = read(prefix + 'whole-acquisition-receipt.json')
        lowered = read(prefix + 'result.json')
        audit = read(prefix + 'acquisition-inventory.json')
        translator = read(prefix + f'OperatorDiagnostics{stage}-receipt.json')
        assert receipt['exit'] == 0 and receipt['stop'] is None and receipt['input_tree'] == tree
        assert audit['input'] == lowered['input'] == receipt['intermediate']
        assert audit['source'] == lowered['source'] and lowered['source']['tree'] == tree
        for name in ('operator', 'finish_operator', 'type_error'):
            assert audit['selected'][name]['opacity'] == 'Transparent'
        assert translator['exit'] == lowered['exit'] == 2 and lowered['products'] == {}
        assert '-strict-joins' in translator['argv'] and '-warnings-as-errors' in translator['argv']
        log = files[prefix + f'OperatorDiagnostics{stage}.stdout'].decode()
        assert 'Joining region abstractions containing shared loans whose shared value contains borrows is not supported yet' in log
        assert f"lines {line}:" in log and '::type_error' in log

    split = read('stage483/acquisition-inventory.json')
    lowered = read('stage483/result.json')
    receipt = read('stage483/whole-acquisition-receipt.json')
    translation = read('stage483/DiagnosticReporter483-receipt.json')
    assert split['source'] == lowered['source']['tree'] == receipt['input_tree'] == NEXT
    assert split['input'] == lowered['input'] == receipt['intermediate'] and receipt['exit'] == 0
    assert set(split['bodies']) == {'type_error', 'type_error_message', 'diagnostic_text', 'err'}
    assert translation['exit'] == lowered['exit'] == 2 and lowered['products'] == {}
    assert '-strict-joins' in translation['argv'] and '-warnings-as-errors' in translation['argv']
    error = files['stage483/DiagnosticReporter483.stderr']
    assert translation['stderr'] == binding(error)
    assert b'Post-processed translated transparent functions' in error
    assert b'Fatal error: exception Not_found' in error and b'PureMicroPassesLoops.decompose_loops_aux' in error
    scalar = read('stage484/composition.json')
    assert scalar['previous_trial'] == NEXT and scalar['tree'] == '50b436c0ebdf4f2d715daa0b3bc27b6f9c242919'
    assert b'while index < operands.len()' in files['stage484/reporter.patch']

    def proof_receipt(name, exit_code, source=None):
        prefix = 'stage481/logs/' + name
        actual = read(prefix + '.json')
        log = files[prefix + '.log']
        assert actual['exit'] == exit_code and actual['log'] == binding(log)
        if source:
            assert actual['source'] == binding(files['stage481/project/' + source + '.lean'])
        return log.decode()

    for name in ('DiagnosticOperandJoin', 'DiagnosticBuffer'):
        proof_receipt(name, 0, name)
    audit = proof_receipt('DiagnosticProofs', 0, 'DiagnosticProofs')
    roots = re.findall(r"'([^']+)' (?:depends on axioms: \[(.*?)\]|does not depend on any axioms)", audit, re.S)
    assert tuple(name for name, _ in roots) == ('DiagnosticOperandJoin.exactJoin', 'DiagnosticBuffer.exactRecord', 'DiagnosticBuffer.exactAppend')
    axioms = {item.strip() for _, axes in roots for item in axes.split(',') if item.strip()}
    assert not {'sorryAx', 'admit.AdmissionError.new', 'admit.typecheck.Ctx.err'} & axioms
    external = set(re.findall(r'^axiom\s+(\S+)', files['prior/OperatorComplete476-FunsExternal.lean'].decode(), re.M))
    types = set(re.findall(r'^axiom\s+(\S+)', files['prior/OperatorComplete476-TypesExternal.lean'].decode(), re.M))
    replay = proof_receipt('diagnostic-fresh-kernel', 0)
    replayed = set(re.findall(r'^Declared axiom in closure (\S+)$', replay, re.M))
    assert axioms <= replayed <= axioms | types
    assert replayed <= external | types | {'Classical.choice', 'propext', 'Quot.sound'}
    assert 'Fresh default kernel accepted 3 roots' in replay
    assert '(kernel) declaration type mismatch' in proof_receipt('diagnostic-substituted-proof', 1)
    assert 'unsolved goals' in proof_receipt('WrongJoinOrder', 1, 'WrongJoinOrder')
    assert 'type mismatch' in proof_receipt('WrongErrorOrder', 1, 'WrongErrorOrder').lower()

    for stage, candidate in ((482, CANDIDATE), (483, NEXT)):
        prefix = f'stage{stage}/'
        n = read(prefix + 'native-diagnostics.json')
        assert n['revisions'] == {'release': RELEASE, 'trial': TRIAL, 'candidate': candidate}
        comparison = {}
        for role in ('release', 'trial', 'candidate', 'mutation'):
            record = n['runs'][role]
            for name, token in record['sources'].items():
                assert token == binding(files[f'{prefix}native/{role}/{name}'])
            path = prefix + 'logs/native-diagnostics-' + role + '-observations'
            run = read(path + '.json')
            log = files[path + '.log']
            assert run['exit'] == (1 if role == 'mutation' else 0)
            assert record['observations'] == run['log'] == binding(log)
            rows = log.splitlines()
            assert len(rows) - 1 == record['cases'] == 3960
            assert record['oracle_mismatches'] == (891 if role == 'mutation' else 0)
            assert rows[-1] == f"3960 cases, {record['oracle_mismatches']} mismatches".encode()
            comparison[role] = rows[:-1]
        assert comparison['release'] == comparison['trial'] == comparison['candidate']
        assert sum(a != b for a, b in zip(comparison['trial'], comparison['mutation'], strict=True)) == n['changed'] == 891
        assert len({r['binary']['sha256'] for r in n['runs'].values()}) == 4
        trial = files[prefix + 'native/trial/type_error.rs']
        assert trial.count(b'separator = " and ";') == 1
        assert files[prefix + 'native/mutation/type_error.rs'] == trial.replace(b'separator = " and ";', b'separator = " or ";')

    native = read('stage482/reporter-native-admission.json')
    before = read('prior/operator-native-result471.json')
    assert native['source']['tree'] == CANDIDATE and native['source']['previous_trial'] == before['source']['tree'] == TRIAL
    assert native['build']['exit'] == native['tests']['exit'] == 0
    assert native['library'] != before['library']
    comparisons = 0
    for label, series in native['comparisons'].items():
        earlier = before['observations'][label]
        assert series['inputs'] == earlier['inputs'] and series['cases'] == earlier['cases']
        output = files[f'stage482/reporter-{label}.jsonl']
        assert binding(output) == series['result']['log'] == earlier['arms']['candidate']['run']['log']
        assert series['result']['exit'] == 0 and len(output.splitlines()) == series['cases']
        comparisons += series['cases']
    assert comparisons == 356
    test_log = files['stage482/reporter-existing-tests.log']
    assert binding(test_log) == native['tests']['log']
    tests = [int(n) for n in re.findall(rb'^test result: ok\. (\d+) passed; 0 failed;', test_log, re.M)]
    assert len(tests) == 5 and sum(tests) == 20
    return {'strict_translation_failures': 3, 'roots': len(roots), 'native_cases': 3960, 'changed_cases': 891,
            'public_admission_comparisons': comparisons, 'existing_rust_tests': sum(tests)}


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent
    print(json.dumps(verify(root), indent=2))
