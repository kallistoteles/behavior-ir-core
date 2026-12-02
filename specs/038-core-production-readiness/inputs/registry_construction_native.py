"""Hash actual Lean-generated declaration messages and compare full native reports."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from model_gate import tools
from phase_profile_logic import require_closed
from endpoint_baseline import executable_digest


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def literal(value):
    return json.dumps(value, ensure_ascii=False)


def string_list(values):
    return '[' + ', '.join(map(literal, values)) + ']'


def fixtures():
    rows = []
    for members in [['x'], ['', 'α', '😀'], ['z', 'a']]:
        rows.append(dict(kind='enum', name='E', values=members))
    operations = ['order', 'add', 'scale', 'ratio']
    for underlying in ['bool', 'int', 'decimal', 'string']:
        masks = range(16) if underlying in ['int', 'decimal'] else [0]
        for mask in masks:
            ops = [name for bit, name in enumerate(operations) if mask & (1 << bit)]
            for scale in [None, 0, 28] if underlying == 'decimal' else [None]:
                rows.append(dict(kind='nominal', name='N', underlying=underlying, ops=ops, scale=scale))
    # Actual source permission ordering/duplicates must preserve the same bits.
    rows.append(dict(kind='nominal', name='N', underlying='decimal', ops=['ratio', 'add', 'order', 'scale', 'add'], scale=2))
    return rows


def main():
    name = sys.argv[1]
    assert name.isalnum()
    require_closed(json.loads(read(F / 'evidence/registry-construction-proof001/receipt.json')),
                   json.loads(read(F / 'evidence/registry-construction-proof001-source-after.json')), {0})
    producer = guarded(P / 'registry-construction-checks/registry057proof001')
    proof = json.loads(read(producer / 'check/result.json'))
    assert proof['status'] == 'proved_for_declared_subject'
    for module, digest in proof['source_sha256'].items():
        relative = module.replace('.', '/') + '.lean'
        assert sha(read(F / 'model' / relative)) == digest
        assert read(F / 'model' / relative) == read(producer / 'project' / relative)
    work = guarded(P / 'registry-construction-native' / name)
    work.mkdir(parents=True, mode=0o700, exist_ok=False)
    guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
    cases = fixtures()
    expressions = []
    for index, row in enumerate(cases):
        if row['kind'] == 'enum':
            source = '⟨"E", ' + string_list(row['values']) + ', ⟨"registry-hash.json", 10⟩⟩'
            expressions.append('''(let source : Core038.DeclarationValidation.RawEnum := ''' + source + '''
 let clean := (Core038.DeclarationValidation.checkEnum source).problems.isEmpty
 let bytes := Core038.RegistryConstruction.taggedMessage "behavior.enum.v1" (Core038.RegistryConstruction.enumBody source)
 Lean.Json.mkObj [("index", Lean.toJson ''' + str(index) + '''), ("clean", Lean.toJson clean),
   ("message", Lean.toJson (bytes.map UInt8.toNat))])''')
        else:
            underlying = dict(bool='boolean', int='integer', decimal='decimal', string='text')[row['underlying']]
            scale = 'none' if row['scale'] is None else 'some ' + str(row['scale'])
            source = '⟨"N", .' + underlying + ', ' + string_list(row['ops']) + ', ' + scale + ', ⟨"registry-hash.json", 10⟩⟩'
            expressions.append('''(let source : Core038.DeclarationValidation.RawNominal := ''' + source + '''
 let checked := Core038.DeclarationValidation.checkNominal source
 let bytes := match checked.candidate with
   | none => []
   | some draft => Core038.RegistryConstruction.taggedMessage
       (if draft.scale.isSome then "behavior.nominal.fixed.v1" else "behavior.nominal.v1")
       (Core038.RegistryConstruction.nominalBody draft)
 Lean.Json.mkObj [("index", Lean.toJson ''' + str(index) + '''), ("clean", Lean.toJson checked.problems.isEmpty),
   ("message", Lean.toJson (bytes.map UInt8.toNat))])''')
    source = guarded(work / 'Messages.lean')
    source.write_text('import Lean\nimport Core038.RegistryConstruction\n' +
        'def messages : List Lean.Json := [\n' + ',\n'.join(expressions) + '\n]\n' +
        '#eval IO.println (Lean.Json.compress (Lean.Json.arr messages.toArray))\n')
    config = tools()
    env = {**os.environ, **config['environment'], 'LEAN_PATH': str(producer / 'compiled'), 'LEAN_NUM_THREADS': '1'}
    argv = [str(Path(config['sdk']) / 'bin/lean'), '-j1', '-s131072', '-M4096', str(source)]
    child = subprocess.run(argv, cwd=work, env=env, capture_output=True, timeout=180)
    for channel, raw in [('stdout', child.stdout), ('stderr', child.stderr)]:
        guarded(work / ('model.' + channel + '.txt')).write_bytes(raw)
    guarded(work / 'model.command.json').write_text(json.dumps(dict(argv=argv, exit_code=child.returncode)) + '\n')
    assert child.returncode == 0 and not child.stderr, child.stdout
    messages = json.loads(child.stdout)
    assert len(messages) == len(cases)
    quality = json.loads(read(F / 'evidence/current-native-quality-017.json'))
    app = next(row for row in quality['compiled_applications'] if row['path'].endswith('/behavior'))
    assert executable_digest(Path(app['path'])) == app['sha256']
    results = []
    for index, (case, model) in enumerate(zip(cases, messages, strict=True)):
        assert model['index'] == index and model['clean'] is True
        assert model['message'] and all(type(value) is int and 0 <= value <= 255 for value in model['message'])
        message = bytes(model['message'])
        value = hashlib.sha256(message).digest()
        display = lambda raw: 'sha256:' + raw.hex()
        name_raw = case['name'].encode()
        encoded_name = len(name_raw).to_bytes(4, 'big') + name_raw
        kind = 1 if case['kind'] == 'enum' else 2
        for version in ['0.7', '0.8']:
            wire = dict(ir_version=version, enums=[], nominals=[], entities=[], derived=[], invariants=[], constraints=[], actions=[], reads=[])
            declaration = dict(name=case['name'], loc=dict(file='registry-hash.json', line=10))
            if case['kind'] == 'enum':
                declaration['values'] = case['values']
                wire['enums'] = [declaration]
            else:
                declaration.update(underlying=dict(t=case['underlying']), ops=case['ops'])
                if case['scale'] is not None:
                    declaration['scale'] = case['scale']
                wire['nominals'] = [declaration]
            body = (1).to_bytes(4, 'big') + bytes([kind]) + encoded_name + value
            module_tag = b'behavior.module.v1'
            if version == '0.8':
                wire['commands'] = []
                body = (3).to_bytes(4, 'big') + b'0.8' + body
                module_tag = b'behavior.module.v2'
            expected = dict(ok=True, errors=[], evaluation_order=[], items={case['kind'] + ':' + case['name']: display(value)},
                            behavior_version=display(hashlib.sha256(module_tag + b'\x00' + body).digest()))
            packet = guarded(work / f'{index:03d}-{version}')
            packet.mkdir()
            request = guarded(packet / 'request.json')
            request.write_text(json.dumps(wire, ensure_ascii=False, separators=(',', ':')))
            call = subprocess.run([app['path'], 'admit', str(request)], cwd=R, capture_output=True, timeout=10)
            for channel, raw in [('stdout', call.stdout), ('stderr', call.stderr)]:
                guarded(packet / (channel + '.txt')).write_bytes(raw)
            expected_raw = json.dumps(expected, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
            guarded(packet / 'expected.json').write_bytes(expected_raw)
            assert call.returncode == 0 and not call.stderr and call.stdout == expected_raw, (index, version, call.stdout, expected_raw)
            results.append(dict(index=index, version=version, message_sha256=sha(message), stdout_sha256=sha(call.stdout)))
    assert executable_digest(Path(app['path'])) == app['sha256']
    result = dict(declaration_messages=len(cases), native_cases=len(results), rows=results,
                  model_messages_sha256=sha(child.stdout), complete_native_admission_bytes_match=True,
                  scope='Actual Lean encoder/validation evaluation produces tagged bytes, Python standard SHA256 hashes those bytes, and exact original native item/module/admission bytes match. Finite comparison only; general native digest/registry/source correspondence remains open.', whole_product_complete=False)
    guarded(work / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({key: value for key, value in result.items() if key != 'rows'}))


if __name__ == '__main__':
    main()
