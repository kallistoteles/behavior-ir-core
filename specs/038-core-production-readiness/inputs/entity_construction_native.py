"""Complete finite admission bytes and independently derived declaration hashes."""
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
from endpoint_baseline import executable_digest


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def count(value):
    assert 0 <= value < 2**32
    return value.to_bytes(4, 'big')


def text(value):
    raw = value.encode('utf-8')
    return count(len(raw)) + raw


def digest(tag, body):
    return hashlib.sha256(tag.encode('ascii') + b'\x00' + body).digest()


def shown(value):
    return 'sha256:' + value.hex()


def location(line):
    return dict(file='entity-construction.json', line=line)


def problem(code, message, line):
    return dict(code=code, message=message, loc=location(line))


def field(ty, name='value', line=20):
    return dict(name=name, type=ty, loc=location(line))


def entity(fields, name='Holder', line=10):
    return dict(name=name, fields=fields, loc=location(line))


def option(inner):
    return dict(t='option', of=inner)


def base():
    return dict(enums=[dict(name='E', values=['', 'α', '😀'], loc=location(2))],
                nominals=[dict(name='N', underlying=dict(t='decimal'), ops=['order', 'add'], scale=2, loc=location(3))],
                entities=[entity([], 'Target', 5)], derived=[], invariants=[], constraints=[], actions=[], reads=[])


def hashes(wire):
    entries = []
    enum_hashes, nominal_hashes = {}, {}
    for enum in wire['enums']:
        value = digest('behavior.enum.v1', text(enum['name']) + count(len(enum['values'])) + b''.join(map(text, enum['values'])))
        enum_hashes[enum['name']] = value
        entries.append((1, enum['name'], value))
    for nominal in wire['nominals']:
        # This matrix deliberately has one valid fixed Decimal nominal.
        assert nominal['underlying'] == dict(t='decimal') and nominal['ops'] == ['order', 'add'] and nominal['scale'] == 2
        value = digest('behavior.nominal.fixed.v1', text(nominal['name']) + bytes([3, 3, 2]))
        nominal_hashes[nominal['name']] = value
        entries.append((2, nominal['name'], value))

    def type_bytes(ty):
        tag = ty['t']
        if tag in ['bool', 'int', 'decimal', 'string']:
            return bytes([dict(bool=1, int=2, decimal=3, string=4)[tag]])
        if tag == 'option':
            return b'\x10' + type_bytes(ty['of'])
        if tag == 'enum':
            return b'\x20' + enum_hashes[ty['name']]
        if tag == 'nominal':
            return b'\x22' + nominal_hashes[ty['name']]
        if tag in ['id', 'ref']:
            return bytes([0x21 if tag == 'id' else 0x25]) + text(ty['entity'])
        assert tag == 'entity'
        return b'\x30' + text(ty['name'])

    for declaration in wire['entities']:
        fields = [dict(name='id', type=dict(t='id', entity=declaration['name']))] + declaration['fields']
        body = text(declaration['name']) + count(len(fields))
        body += b''.join(text(item['name']) + type_bytes(item['type']) for item in fields)
        entries.append((3, declaration['name'], digest('behavior.entity.v1', body)))
    entries.sort(key=lambda entry: (entry[0], entry[1].encode('utf-8')))
    body = count(len(entries)) + b''.join(bytes([kind]) + text(name) + value for kind, name, value in entries)
    tag = 'behavior.module.v1'
    if wire['ir_version'] == '0.8':
        tag, body = 'behavior.module.v2', text('0.8') + body
    kinds = {1: 'enum', 2: 'nominal', 3: 'entity'}
    return dict(ok=True, errors=[], evaluation_order=[], behavior_version=shown(digest(tag, body)),
                items={kinds[kind] + ':' + name: shown(value) for kind, name, value in entries})


def cases():
    rows = []

    def add(label, fields, errors=(), extras=()):
        wire = base()
        wire['entities'] += [entity(fields), *extras]
        rows.append((label, wire, list(errors)))

    add('empty', [])
    for tag in ['bool', 'int', 'decimal', 'string']:
        add(tag, [field(dict(t=tag))])
        add('option-' + tag, [field(option(dict(t=tag)))])
    for tag in ['enum', 'nominal']:
        ty = dict(t=tag, name='E' if tag == 'enum' else 'N')
        add(tag, [field(ty)])
        add('option-' + tag, [field(option(ty))])
    for tag in ['id', 'ref']:
        ty = dict(t=tag, entity='Target')
        add(tag, [field(ty)])
        add('option-' + tag, [field(option(ty))])
    add('direct-entity', [field(dict(t='entity', name='Target'))],
        [problem('TYPE_MISMATCH', 'fields cannot hold entities', 20)])
    add('option-entity', [field(option(dict(t='entity', name='Target')))])
    add('exact', [field(dict(t='exact'))],
        [problem('EXACT_FIELD', 'fields hold fixed-scale values, never exact quantities; store a rescale', 20)])
    add('option-exact', [field(option(dict(t='exact')))],
        [problem('EXACT_FIELD', 'fields hold fixed-scale values, never exact quantities; store a rescale', 20)])
    add('nested-option', [field(option(option(dict(t='int'))))],
        [problem('NESTED_OPTION', '`Option<Option<Int>>` is not a valid type', 20)])
    missing = dict(t='nominal', name='Missing')
    unknown = lambda line: problem('UNKNOWN_TYPE', 'unknown nominal type `Missing`', line)
    duplicate = lambda line: problem('DUPLICATE_NAME', 'field `value` is declared twice', line)
    add('unknown', [field(missing)], [unknown(20)])
    add('reserved-before-resolution', [field(missing, 'id')],
        [problem('RESERVED_NAME', "`id` is reserved for the entity's identity", 20)])
    add('valid-then-duplicate', [field(dict(t='int')), field(dict(t='string'), line=21)], [duplicate(21)])
    add('valid-then-invalid-duplicate', [field(dict(t='int')), field(missing, line=21)], [duplicate(21)])
    add('invalid-then-valid-same-name', [field(missing), field(dict(t='int'), line=21)], [unknown(20)])
    add('two-invalid-same-name', [field(missing), field(missing, line=21)], [unknown(20), unknown(21)])
    add('first-inner-error', [field(option(option(missing)))], [unknown(20)])
    add('exact-resolution-before-field-check', [field(option(option(dict(t='exact'))))],
        [problem('NESTED_OPTION', '`Option<Option<Exact<Decimal>>>` is not a valid type', 20)])
    add('public-diagnostic-sort', [field(missing, 'later', 50), field(missing, 'earlier', 20)], [unknown(50), unknown(20)])
    add('reference-order', [field(dict(t='ref', entity='Target'), 'z'), field(option(dict(t='ref', entity='Target')), 'a', 21)])
    add('identity-order', [field(dict(t='id', entity='Target'), 'z'), field(option(dict(t='id', entity='Target')), 'a', 21)])
    add('built-entity-skips-later-invalid-fields', [],
        [problem('DUPLICATE_NAME', '`Holder` is declared more than once', 14)],
        [entity([field(missing, line=30)], line=14)])
    add('failed-entity-does-not-skip-later', [field(missing)],
        [unknown(20), problem('DUPLICATE_NAME', '`Holder` is declared more than once', 14)],
        [entity([field(dict(t='int'), line=30)], line=14)])
    add('field-order', [field(dict(t='bool'), 'z'), field(dict(t='int'), 'a', 21)])
    add('field-order-reversed', [field(dict(t='int'), 'a', 21), field(dict(t='bool'), 'z')])
    add('source-locations-outside-hash', [field(dict(t='int'), line=100)])
    wire = base()
    wire['entities'].append(entity([], 'E', 15))
    rows.append(('shared-type-namespace', wire, [problem('DUPLICATE_NAME', '`E` is declared more than once', 15)]))
    return rows


def main():
    name = sys.argv[1]
    assert name.isalnum()
    work = guarded(P / 'entity-construction-native' / name)
    work.mkdir(parents=True, mode=0o700, exist_ok=False)
    guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
    quality = json.loads(read(F / 'evidence/current-native-quality-017.json'))
    app = next(row for row in quality['compiled_applications'] if row['path'].endswith('/behavior'))
    binary = guarded(Path(app['path']))
    assert executable_digest(binary) == app['sha256']
    rows, by_name = [], {}
    for version in ['0.7', '0.8']:
        for label, source, errors in cases():
            wire = copy.deepcopy(source)
            wire['ir_version'] = version
            if version == '0.8':
                wire['commands'] = []
            expected = hashes(wire) if not errors else dict(ok=False, errors=sorted(errors,
                key=lambda error: (error['loc']['file'], error['loc']['line'], error['code'])), evaluation_order=[], items={})
            case = guarded(work / f'{len(rows):04d}')
            case.mkdir()
            request = guarded(case / 'request.json')
            request.write_text(json.dumps(wire, ensure_ascii=False, separators=(',', ':')) + '\n')
            child = subprocess.run([str(binary), 'admit', str(request)], cwd=R,
                                   env={**os.environ, 'MALLOC_ARENA_MAX': '2'}, capture_output=True, timeout=10)
            for channel, raw in [('stdout', child.stdout), ('stderr', child.stderr)]:
                guarded(case / (channel + '.txt')).write_bytes(raw)
            canonical = json.dumps(expected, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
            guarded(case / 'expected.json').write_bytes(canonical)
            row = dict(version=version, label=label, exit_code=child.returncode,
                       stdout_sha256=sha(child.stdout), expected_sha256=sha(canonical), accepted=not errors)
            guarded(case / 'result.json').write_text(json.dumps(row, indent=2) + '\n')
            assert child.returncode == (2 if errors else 0) and not child.stderr, row
            assert child.stdout == canonical, (row, child.stdout, canonical)
            rows.append(row)
            by_name[(version, label)] = expected
    for version in ['0.7', '0.8']:
        assert by_name[(version, 'reference-order')]['behavior_version'] != by_name[(version, 'identity-order')]['behavior_version']
        assert by_name[(version, 'field-order')]['behavior_version'] != by_name[(version, 'field-order-reversed')]['behavior_version']
        assert by_name[(version, 'int')] == by_name[(version, 'source-locations-outside-hash')]
    assert executable_digest(binary) == app['sha256']
    result = dict(cases=len(rows), accepted=sum(row['accepted'] for row in rows), rows=rows,
                  complete_admission_bytes_match=True, accepted_item_and_module_hashes_independently_derived=True,
                  application=app, native_correspondence='unestablished', whole_product_complete=False)
    guarded(work / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({key: value for key, value in result.items() if key != 'rows'}))


if __name__ == '__main__':
    main()
