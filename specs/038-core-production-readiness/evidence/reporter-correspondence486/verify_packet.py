"""Verify the actual diagnostic reporter proof and its source and native bindings."""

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
    assert index["format"] == "core038.reporter-correspondence486.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage486.tar.xz.part{number:02}"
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
TREE = '80dd1745e50372983e899ccd5f9d15474888846f'
FORBIDDEN = {
    'sorryAx', 'Lean.ofReduceBool', 'Lean.trustCompiler', 'admit.AdmissionError.new',
    'admit.typecheck.Ctx.err', 'admit.typecheck.Ctx.type_error', 'admit.typecheck.Ctx.diagnostic_operands',
    'admit.typecheck.Ctx.type_error_message', 'admit.typecheck.Ctx.diagnostic_text',
    'admit.typecheck.Ctx.diagnostic_operands_loop', 'semantic.types.TypeCode.as_str',
}


def verify(root):
    data = unpack(root)

    def read(name):
        return json.loads(data['stage486/' + name])

    def receipt(name, code, source=None):
        log = data['stage486/logs/' + name + '.log']
        raw = read('logs/' + name + '.json')
        assert raw['exit'] == code and raw['log'] == binding(log)
        if source:
            assert raw['source'] == binding(data['stage486/project/' + source + '.lean'])
        return log.decode()

    previous = json.loads(data['prior/stage485/result.json'])
    assert previous['exit'] == 2 and previous['products'] == {}
    trace = json.loads(data['prior/stage485/loop-trace-evidence.json'])
    debug = data['prior/stage485/compiler-debug/DiagnosticReporter485.stdout']
    assert binding(debug) == trace['trace']
    assert trace['loop_break'].encode() in debug
    assert b'^1575 { ^1574' in debug
    fail = data['prior/stage485/DiagnosticReporter485.stderr']
    assert b'PureMicroPassesLoops.decompose_loops_aux.generate_loop_def' in fail and b'Fatal error: exception Not_found' in fail

    acquired = read('whole-acquisition-receipt.json')
    emitted = read('result.json')
    input_scope = read('acquisition-inventory.json')
    assert acquired['exit'] == emitted['exit'] == 0 and acquired['stop'] is None
    assert acquired['input_tree'] == emitted['source']['tree'] == input_scope['source'] == TREE
    raw = data['stage486/DiagnosticReporter486.llbc']
    assert acquired['intermediate'] == emitted['input'] == input_scope['input'] == binding(raw)
    ir = json.loads(raw)['translated']
    assert ir['options']['start_from'] == ['crate::admit::typecheck::_::type_error']
    assert ir['options']['opaque'] == ['crate::semantic::types::_::fmt']
    assert not any(ir['options'][x] for x in ('skip_borrowck', 'no_typecheck', 'no_normalize'))
    assert set(input_scope['bodies']) == {'type_error', 'type_error_message', 'diagnostic_operands', 'diagnostic_text', 'err'}
    ir_files = [entry for entry in ir['files'] if entry and entry['name'].get('Local') == 'crates/behavior-core/src/admit/typecheck.rs']
    assert len(ir_files) == 1 and binding(ir_files[0]['contents'].encode()) == input_scope['source_file']
    strict = read('DiagnosticReporter486-receipt.json')
    assert strict['exit'] == 0 and strict['stop'] is None
    assert '-strict-joins' in strict['argv'] and '-warnings-as-errors' in strict['argv']
    assert binding(data['stage486/DiagnosticReporter486.stdout']) == strict['stdout']
    assert binding(data['stage486/DiagnosticReporter486.stderr']) == strict['stderr']
    for name, token in emitted['products'].items():
        assert binding(data['stage486/generated/' + name]) == token
    checked = read('complete-module-binding.json')
    for name in ('TypesExternal', 'Types', 'FunsExternal', 'Funs'):
        module = f'DiagnosticReporter486/{name}'
        receipt(module.replace('/', '-'), 0, module)
        assert checked[name]['checked'] == binding(data[f'stage486/project/{module}.lean'])
        if name != 'TypesExternal':
            assert checked[name]['checked'] == checked[name]['emitted']
    lean_body = data['stage486/project/DiagnosticReporter486/Funs.lean'].decode()
    for name in FORBIDDEN - {'sorryAx', 'Lean.ofReduceBool', 'Lean.trustCompiler'}:
        assert re.search(r'^def ' + re.escape(name) + r'\b', lean_body, re.M), name

    for name in ('DiagnosticOperandJoin', 'DiagnosticIndexedJoin', 'DiagnosticScanInvariant', 'DiagnosticMessage',
                 'DiagnosticLayout', 'DiagnosticBuffer', 'DiagnosticStringModel', 'DiagnosticOperands', 'DiagnosticReporterProof'):
        receipt(name, 0, name)
    audit = receipt('DiagnosticReporterChecks', 0, 'DiagnosticReporterChecks')
    roots = re.findall(r"'([^']+)' (?:depends on axioms: \[(.*?)\]|does not depend on any axioms)", audit, re.S)
    assert len(roots) == 13 and roots[-1][0] == 'DiagnosticReporterProof.exactReporter'
    assert [name for name, _ in roots] == re.findall(
        r'^#print axioms (\S+)$', data['stage486/project/DiagnosticReporterChecks.lean'].decode(), re.M)
    axioms = {item.strip() for _, axes in roots for item in axes.split(',') if item.strip()}
    assert not FORBIDDEN & axioms
    external = set(re.findall(r'^axiom\s+(\S+)', data['stage486/project/DiagnosticReporter486/FunsExternal.lean'].decode(), re.M))
    types = set(re.findall(r'^axiom\s+(\S+)', data['stage486/project/DiagnosticReporter486/TypesExternal.lean'].decode(), re.M))
    replay = receipt('reporter-fresh-kernel', 0)
    replayed = set(re.findall(r'^Declared axiom in closure (\S+)$', replay, re.M))
    assert axioms <= replayed <= axioms | types
    assert replayed <= external | types | {'Classical.choice', 'propext', 'Quot.sound'}
    assert 'Fresh default kernel accepted 13 roots' in replay
    assert '(kernel) declaration type mismatch' in receipt('reporter-substituted-proof', 1)
    for name in ('WrongReporterPosition', 'WrongReporterCode', 'WrongUnwrapWord'):
        failure = receipt(name, 1, name).lower()
        assert any(token in failure for token in ('error: unsolved goals', 'type mismatch', 'rfl` failed')), failure
        assert 'unknown module prefix' not in failure and 'unexpected token' not in failure

    native = read('native-diagnostics.json')
    assert native['revisions'] == {'release': RELEASE, 'trial': TRIAL, 'candidate': TREE}
    assert len({r['binary']['sha256'] for r in native['runs'].values()}) == 4
    comparison = {}
    for arm, record in native['runs'].items():
        for name, token in record['sources'].items():
            assert token == binding(data[f'stage486/native/{arm}/{name}'])
        label = f'native-diagnostics-{arm}-observations'
        receipt(label, 1 if arm == 'mutation' else 0)
        output = data['stage486/logs/' + label + '.log']
        assert record['observations'] == binding(output)
        rows = output.splitlines()
        assert len(rows) - 1 == record['cases'] == 3960
        assert record['oracle_mismatches'] == (891 if arm == 'mutation' else 0)
        assert rows[-1] == f"3960 cases, {record['oracle_mismatches']} mismatches".encode()
        comparison[arm] = rows[:-1]
    assert comparison['release'] == comparison['trial'] == comparison['candidate']
    assert sum(a != b for a, b in zip(comparison['trial'], comparison['mutation'], strict=True)) == native['changed'] == 891
    admission = read('reporter-native-admission.json')
    earlier = json.loads(data['prior/operator-native-result471.json'])
    assert admission['source']['tree'] == TREE and admission['build']['exit'] == admission['tests']['exit'] == 0
    assert admission['library'] != earlier['library']
    count = 0
    for name, series in admission['comparisons'].items():
        rows = data[f'stage486/reporter-{name}.jsonl']
        expected = earlier['observations'][name]
        assert series['inputs'] == expected['inputs'] and series['cases'] == expected['cases']
        assert series['result']['exit'] == 0
        assert binding(rows) == series['result']['log'] == expected['arms']['candidate']['run']['log']
        assert len(rows.splitlines()) == series['cases']
        count += series['cases']
    assert count == 356
    test_log = data['stage486/reporter-existing-tests.log']
    assert binding(test_log) == admission['tests']['log']
    suites = [int(value) for value in re.findall(rb'^test result: ok\. (\d+) passed; 0 failed;', test_log, re.M)]
    assert len(suites) == 5 and sum(suites) == 20
    return {'strict_reporter_translation': True, 'roots': len(roots), 'replay_axioms': len(replayed),
            'native_errors': len(comparison['release']), 'public_admission_comparisons': count, 'existing_rust_tests': sum(suites)}


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent
    print(json.dumps(verify(root), indent=2))
