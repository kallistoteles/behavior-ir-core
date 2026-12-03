"""Complete finite command admission comparisons with actual model evaluation."""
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
from phase_profile_logic import require_closed
from model_gate import tools
from endpoint_baseline import executable_digest


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def q(value):
    return json.dumps(value, ensure_ascii=False)


def count(value):
    assert 0 <= value < 2**32
    return value.to_bytes(4, 'big')


def text(value):
    raw = value.encode()
    return count(len(raw)) + raw


def tagged(tag, body):
    return tag.encode() + b'\x00' + body


def loc(line, file='command-construction.json'):
    return dict(file=file, line=line)


def field(ty, name='value', line=31):
    return dict(name=name, type=ty, loc=loc(line))


def command(fields, name='C', line=30):
    return dict(name=name, fields=fields, loc=loc(line))


def option(ty):
    return dict(t='option', of=ty)


def base():
    return dict(ir_version='0.8', enums=[dict(name='E', values=['', 'α', '😀'], loc=loc(2))],
        nominals=[dict(name='N', underlying=dict(t='decimal'), ops=['order', 'add'], scale=2, loc=loc(3))],
        entities=[dict(name='Target', fields=[], loc=loc(5))], derived=[], invariants=[], constraints=[],
        actions=[], reads=[], commands=[])


def fixtures():
    cases = []
    def add(label, fields, name='C', commands=None):
        wire = base()
        wire['commands'] = commands if commands is not None else [command(fields, name)]
        cases.append((label, wire))
    add('empty', [])
    for tag in ['bool', 'int', 'decimal', 'string']:
        add(tag, [field(dict(t=tag))])
        add('option-' + tag, [field(option(dict(t=tag)))])
    for tag, key, value in [('enum', 'name', 'E'), ('nominal', 'name', 'N'), ('id', 'entity', 'Target')]:
        ty = {key: value, 't': tag}
        add(tag, [field(ty)])
        add('option-' + tag, [field(option(ty))])
    for tag, ty in [('entity', dict(t='entity', name='Target')), ('exact', dict(t='exact')),
                    ('exact-nominal', dict(t='exact', name='N')),
                    ('reference', dict(t='ref', entity='Target')),
                    ('unknown-reference', dict(t='ref', entity='Missing')),
                    ('unknown-id', dict(t='id', entity='Missing')),
                    ('unknown-enum', dict(t='enum', name='Missing')),
                    ('unknown-nominal', dict(t='nominal', name='Missing'))]:
        add(tag, [field(ty)])
        add('option-' + tag, [field(option(ty))])
    add('nested-option', [field(option(option(dict(t='int'))))])
    add('nested-unknown-before-shape', [field(option(option(dict(t='nominal', name='Missing'))))])
    add('nested-reference-before-resolution', [field(option(option(dict(t='ref', entity='Missing'))))])
    add('unknown-exact', [field(dict(t='exact', name='Missing'))])
    add('duplicate-valid', [field(dict(t='int'), 'x'), field(dict(t='bool'), 'x', 32)])
    add('rejected-reference-reserves-name', [field(dict(t='ref', entity='Missing'), 'x'), field(dict(t='int'), 'x', 32)])
    add('rejected-entity-reserves-name', [field(dict(t='entity', name='Target'), 'x'), field(dict(t='int'), 'x', 32)])
    add('duplicate-and-reference-errors', [field(dict(t='int'), 'x'), field(dict(t='ref', entity='Missing'), 'x', 32)])
    add('command-id-field-is-ordinary', [field(dict(t='int'), 'id')])
    add('underscore-name', [field(dict(t='string'), '_')])
    add('identifier-tail-digit', [field(dict(t='bool'), 'x7')])
    add('field-order', [field(dict(t='bool'), 'z'), field(dict(t='int'), 'a', 32)])
    add('field-order-reversed', [field(dict(t='int'), 'a', 32), field(dict(t='bool'), 'z')])
    add('different-command-name', [field(dict(t='int'))], name='D')
    add('location-original', [field(dict(t='int'))])
    add('location-changed', [dict(name='value', type=dict(t='int'), loc=loc(400, 'sources/å "x".json'))])
    for name in ['E', 'N', 'Target']:
        add('shared-namespace-' + name, [field(dict(t='int'))], name=name)
    pair = [command([field(dict(t='int'))], 'A'), command([field(dict(t='bool'))], 'B', 40)]
    add('command-order', [], commands=pair)
    add('command-order-reversed', [], commands=list(reversed(pair)))
    add('duplicate-command-overwrites-partial', [], commands=[command([field(dict(t='int'))]), command([field(dict(t='bool'))], line=40)])
    add('earlier-error-does-not-poison-later-candidate', [], commands=[command([field(dict(t='ref', entity='Missing'))]), command([field(dict(t='int'))], 'D', 40)])
    add('information-error-skips-command-phase', [field(dict(t='ref', entity='Missing'))], name='E')
    cases[-1][1]['enums'][0]['values'] = []
    add('no-commands', [], commands=[])
    return cases


def wire_type(ty):
    tag = ty['t']
    if tag in ['bool', 'int', 'decimal', 'string']:
        return '.' + dict(bool='boolean', int='integer', decimal='decimal', string='text')[tag]
    if tag == 'option':
        return '(.option ' + wire_type(ty['of']) + ')'
    if tag == 'exact':
        return '(.exact ' + ('(some ' + q(ty['name']) + ')' if 'name' in ty else 'none') + ')'
    kind = dict(enum='enumeration', nominal='nominal', id='identifier', ref='reference', entity='entity')[tag]
    return '(.' + kind + ' ' + q(ty.get('name', ty.get('entity'))) + ')'


def location(value):
    return '⟨' + q(value['file']) + ', ' + str(value['line']) + '⟩'


def string_list(values):
    return '[' + ', '.join(map(q, values)) + ']'


def raw_field(value):
    return '⟨' + q(value['name']) + ', ' + wire_type(value['type']) + ', ' + location(value['loc']) + '⟩'


def raw_command(value):
    return '⟨' + q(value['name']) + ', [' + ', '.join(raw_field(x) for x in value['fields']) + '], ' + location(value['loc']) + '⟩'


def information(wire):
    messages, entries = [], []
    for value in wire['enums']:
        message = tagged('behavior.enum.v1', text(value['name']) + count(len(value['values'])) + b''.join(map(text, value['values'])))
        messages.append(message)
        entries.append((1, value['name'], hashlib.sha256(message).digest()))
    for value in wire['nominals']:
        primitive = dict(bool=1, int=2, decimal=3, string=4)[value['underlying']['t']]
        operations = sum(bit for label, bit in [('order', 1), ('add', 2), ('scale', 4), ('ratio', 8)] if label in value['ops'])
        body = text(value['name']) + bytes([primitive, operations])
        tag = 'behavior.nominal.v1'
        if 'scale' in value:
            tag, body = 'behavior.nominal.fixed.v1', body + bytes([value['scale']])
        message = tagged(tag, body)
        messages.append(message)
        entries.append((2, value['name'], hashlib.sha256(message).digest()))
    for value in wire['entities']:
        assert value['fields'] == []
        body = text(value['name']) + count(1) + text('id') + b'\x21' + text(value['name'])
        entries.append((3, value['name'], hashlib.sha256(tagged('behavior.entity.v1', body)).digest()))
    return messages, entries


def expression(index, wire):
    enums = '[' + ', '.join('⟨' + q(x['name']) + ', ' + string_list(x['values']) + ', ' + location(x['loc']) + '⟩' for x in wire['enums']) + ']'
    nominals = '[' + ', '.join('⟨' + q(x['name']) + ', ' + wire_type(x['underlying']) + ', ' + string_list(x['ops']) + ', ' +
        ('(some ' + str(x['scale']) + ')' if 'scale' in x else 'none') + ', ' + location(x['loc']) + '⟩' for x in wire['nominals']) + ']'
    entities = '[' + ', '.join('⟨' + q(x['name']) + ', [], ' + location(x['loc']) + '⟩' for x in wire['entities']) + ']'
    commands = '[' + ', '.join(map(raw_command, wire['commands'])) + ']'
    return '''(let enums : List Core038.DeclarationValidation.RawEnum := ''' + enums + '''
 let nominals : List Core038.DeclarationValidation.RawNominal := ''' + nominals + '''
 let entities : List Core038.EntityConstruction.RawEntity := ''' + entities + '''
 let commands : List CC.RawCommand := ''' + commands + '''
 let info := RC.construct finiteHasher enums nominals entities
 let registry := RC.registry finiteHasher info.declarations
 let groups : CC.NameGroups := {
   enums := enums.map (fun x => (x.name, x.location)),
   nominals := nominals.map (fun x => (x.name, x.location)),
   entities := entities.map (fun x => (x.name, x.location)) }
 let state := CC.construct finiteHasher registry (RC.problems info) true groups commands
 Lean.Json.mkObj [("index", Lean.toJson ''' + str(index) + '''),
   ("problems", Lean.toJson (state.problems.map diagnosticJson)),
   ("candidates", Lean.toJson (commands.map (fun source => draftJson source.name (CC.checkCommand finiteHasher registry source).candidate))),
   ("items", Lean.toJson (commands.map (fun source => draftJson source.name (state.items source.name))))])'''


def evaluate(work, producer, cases, messages, phase):
    rows = []
    for message in sorted(set(messages)):
        value = hashlib.sha256(message).digest()
        rows.append('(' + str(list(message)) + ', (⟨' + str(list(value)) + ', by simp [Core038.Values.DigestValid]⟩ : RC.Digest))')
    code = '''import Lean
import Core038.CommandConstruction
namespace CommandNative
abbrev CC := Core038.CommandConstruction
abbrev RC := Core038.RegistryConstruction
def hashEntries : List (List UInt8 × RC.Digest) := [
''' + ',\n'.join(rows) + ''']
def finiteHasher (message : List UInt8) : RC.Digest :=
  ((hashEntries.find? (fun row => row.1 == message)).map Prod.snd).getD ⟨List.replicate 32 0, by simp [Core038.Values.DigestValid]⟩
def diagnosticJson (value : Core038.TypeResolution.Diagnostic) : Lean.Json :=
  Lean.Json.mkObj [("code", Lean.toJson value.code), ("message", Lean.toJson value.message),
    ("loc", Lean.Json.mkObj [("file", Lean.toJson value.location.file), ("line", Lean.toJson value.location.line)])]
def draftJson (label : String) (value : Option CC.Draft) : Lean.Json :=
  match value with
  | none => Lean.Json.mkObj [("name", Lean.toJson label), ("present", Lean.toJson false)]
  | some draft => Lean.Json.mkObj [("name", Lean.toJson label), ("present", Lean.toJson true),
      ("message", Lean.toJson (draft.message.map UInt8.toNat)),
      ("digest", Lean.toJson (draft.digest.val.map UInt8.toNat)),
      ("source_fields", Lean.toJson (draft.source.fields.map (fun x => x.name))),
      ("fields", Lean.toJson (draft.fields.map (fun x => x.source.name)))]
def cases : List Lean.Json := [
''' + ',\n'.join(expression(i, wire) for i, (_, wire) in enumerate(cases)) + ''']
#eval IO.println (Lean.Json.compress (Lean.Json.arr cases.toArray))
end CommandNative
'''
    # Namespace abbreviations above denote declarations, not namespace values.
    code = code.replace('abbrev CC := Core038.CommandConstruction\nabbrev RC := Core038.RegistryConstruction',
                        '')
    code = code.replace('CC.', 'Core038.CommandConstruction.').replace('RC.', 'Core038.RegistryConstruction.')
    source = guarded(work / ('Model' + str(phase) + '.lean'))
    source.write_text(code)
    config = tools()
    env = {**os.environ, **config['environment'], 'LEAN_PATH': os.pathsep.join(map(str, [producer / 'compiled', producer / 'imports'])), 'LEAN_NUM_THREADS': '1'}
    argv = [str(Path(config['sdk']) / 'bin/lean'), '-j1', '-s131072', '-M4096', str(source)]
    child = subprocess.run(argv, cwd=work, env=env, capture_output=True, timeout=300)
    for channel, raw in [('stdout', child.stdout), ('stderr', child.stderr)]:
        guarded(work / (f'model{phase}.' + channel + '.txt')).write_bytes(raw)
    guarded(work / f'model{phase}.command.json').write_text(json.dumps(dict(argv=argv, exit_code=child.returncode)) + '\n')
    assert child.returncode == 0 and not child.stderr, child.stdout
    result = json.loads(child.stdout)
    assert len(result) == len(cases)
    return result


def main():
    label = sys.argv[1]
    assert label.isalnum()
    require_closed(json.loads(read(F / 'evidence/command-construction-proof004/receipt.json')),
                   json.loads(read(F / 'evidence/command-construction-proof004-source-after.json')), {0})
    producer = P / 'command-construction-proofs/command059proof004'
    proof = json.loads(read(producer / 'check/result.json'))
    assert proof['status'] == 'proved_for_declared_subject'
    for module, digest in proof['source_sha256'].items():
        relative = module.replace('.', '/') + '.lean'
        if module == 'BehaviorCore.TypesExternal':
            current = F / 'model/TypingPrimitives/TypesExternal.lean'
        elif module.startswith('BehaviorCore.'):
            current = P / 'typing-extractions/command058001/generated' / (module.split('.')[-1] + '.lean')
        else:
            current = F / 'model' / relative
        assert sha(read(current)) == sha(read(producer / 'project' / relative)) == digest
    work = guarded(P / 'command-construction-native' / label)
    work.mkdir(parents=True, mode=0o700, exist_ok=False)
    guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
    cases = fixtures()
    declaration_messages = [message for _, wire in cases for message in information(wire)[0]]
    first = evaluate(work, producer, cases, declaration_messages, 1)
    messages = declaration_messages + [bytes(item['message']) for row in first for item in row['candidates'] if item['present']]
    second = evaluate(work, producer, cases, messages, 2)
    quality = json.loads(read(F / 'evidence/current-native-quality-017.json'))
    app = next(row for row in quality['compiled_applications'] if row['path'].endswith('/behavior'))
    assert executable_digest(Path(app['path'])) == app['sha256']
    results, by_name = [], {}
    for i, ((name, wire), model, initial) in enumerate(zip(cases, second, first, strict=True)):
        assert model['index'] == initial['index'] == i and model['problems'] == initial['problems']
        for current, previous in zip(model['candidates'], initial['candidates'], strict=True):
            assert current['present'] == previous['present']
            if current['present']:
                assert current['message'] == previous['message']
                assert bytes(current['digest']) == hashlib.sha256(bytes(current['message'])).digest()
                assert current['fields'] == sorted(current['source_fields'])
        if model['problems']:
            expected = dict(ok=False, errors=sorted(model['problems'], key=lambda e: (e['loc']['file'], e['loc']['line'], e['code'])), evaluation_order=[], items={})
        else:
            entries = information(wire)[1] + [(9, item['name'], bytes(item['digest'])) for item in model['items']]
            assert all(item['present'] for item in model['items'])
            entries.sort(key=lambda row: (row[0], row[1].encode()))
            body = text('0.8') + count(len(entries)) + b''.join(bytes([kind]) + text(key) + value for kind, key, value in entries)
            kinds = {1: 'enum', 2: 'nominal', 3: 'entity', 9: 'command'}
            expected = dict(ok=True, errors=[], evaluation_order=[], items={kinds[kind] + ':' + key: 'sha256:' + value.hex() for kind, key, value in entries},
                            behavior_version='sha256:' + hashlib.sha256(tagged('behavior.module.v2', body)).hexdigest())
        packet = guarded(work / f'{i:04d}')
        packet.mkdir()
        request = guarded(packet / 'request.json')
        request.write_text(json.dumps(wire, ensure_ascii=False, separators=(',', ':')))
        expected_raw = json.dumps(expected, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
        guarded(packet / 'expected.json').write_bytes(expected_raw)
        child = subprocess.run([app['path'], 'admit', str(request)], cwd=R, capture_output=True, timeout=10)
        for channel, raw in [('stdout', child.stdout), ('stderr', child.stderr)]:
            guarded(packet / (channel + '.txt')).write_bytes(raw)
        row = dict(index=i, label=name, exit_code=child.returncode, stdout_sha256=sha(child.stdout), expected_sha256=sha(expected_raw), accepted=not model['problems'])
        guarded(packet / 'result.json').write_text(json.dumps(row, indent=2) + '\n')
        assert child.returncode == (2 if model['problems'] else 0) and not child.stderr and child.stdout == expected_raw, (row, child.stdout, expected_raw)
        results.append(row)
        by_name[name] = expected
    for a, b in [('field-order', 'field-order-reversed'), ('command-order', 'command-order-reversed'), ('location-original', 'location-changed')]:
        assert by_name[a] == by_name[b]
    assert executable_digest(Path(app['path'])) == app['sha256']
    result = dict(cases=len(results), accepted=sum(row['accepted'] for row in results), rows=results,
        actual_model_two_pass_finite_sha256=True, all_complete_native_admission_bytes_match=True,
        sha256_message_keys=len(set(messages)), application=app,
        scope='Actual complete command phase model determines errors, partial maps, messages and candidate digests. Two-pass finite hasher lookup is keyed by exact message bytes with standard SHA256, never native observed hashes; it is not a generic native SHA theorem. Independently encoded information/module identities complete full admission-byte comparisons. Full wire/behavior/native/compiler/library correspondence and production acceptance remain open.', whole_product_complete=False)
    guarded(work / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({key: value for key, value in result.items() if key != 'rows'}))


if __name__ == '__main__':
    main()
