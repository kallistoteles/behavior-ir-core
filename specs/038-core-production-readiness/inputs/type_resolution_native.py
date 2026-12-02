"""Frozen finite CLI comparison of resolution and subsequent field checks."""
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

LOC = dict(file='type-resolution.json', line=17)
VERSIONS = ['0.4', '0.5', '0.6', '0.7', '0.8']


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def cases():
    # Explicit independently expected resolved displays/errors, not native output.
    rows = [(dict(t=t), display, None, 'scalar') for t, display in
            [('bool', 'Bool'), ('int', 'Int'), ('decimal', 'Decimal'), ('string', 'String')]]
    rows += [(dict(t='enum', name='E'), 'E', None, 'scalar'),
             (dict(t='enum', name='Unknown'), '', ('UNKNOWN_TYPE', 'unknown enum `Unknown`'), 'scalar')]
    for name in ['Money', 'Count', 'Label', 'Flag']:
        rows.append((dict(t='nominal', name=name), name, None, 'scalar'))
    rows.append((dict(t='nominal', name='Unknown'), '',
                 ('UNKNOWN_TYPE', 'unknown nominal type `Unknown`'), 'scalar'))
    rows += [(dict(t='exact'), 'Exact<Decimal>', None, 'exact'),
             (dict(t='exact', name='Money'), 'Exact<Money>', None, 'exact')]
    for name in ['Count', 'Label', 'Flag']:
        rows.append((dict(t='exact', name=name), '',
                     ('TYPE_MISMATCH', f'`exact` needs a decimal-based nominal; `{name}` is not one'), 'exact'))
    rows.append((dict(t='exact', name='Unknown'), '',
                 ('UNKNOWN_TYPE', 'unknown nominal type `Unknown`'), 'exact'))
    for tag in ['id', 'ref', 'entity']:
        key = 'name' if tag == 'entity' else 'entity'
        rows.append(({ 't': tag, key: 'Target'}, 'Target' if tag == 'entity' else 'Id<Target>',
                     None, tag))
        rows.append(({ 't': tag, key: 'Unknown'}, '',
                     ('UNKNOWN_ENTITY', 'unknown entity `Unknown`'), tag))
    assert len(rows) == 23
    return rows


def expected_error(display, resolution_error, family, depth):
    if resolution_error:
        return resolution_error, 'resolution'
    if depth >= 2:
        return ('NESTED_OPTION', f'`Option<Option<{display}>>` is not a valid type'), 'resolution'
    if family == 'exact':
        return ('EXACT_FIELD', 'fields hold fixed-scale values, never exact quantities; store a rescale'), 'field-after-resolution'
    if family == 'entity' and depth == 0:
        return ('TYPE_MISMATCH', 'fields cannot hold entities'), 'field-after-resolution'
    return None, 'accepted'


def main():
    work = guarded(P / 'type-resolution-native/eval053native001')
    work.mkdir(parents=True, mode=0o700, exist_ok=False)
    guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
    quality = json.loads(read(F / 'evidence/current-native-quality-017.json'))
    application = next(x for x in quality['compiled_applications'] if x['path'].endswith('/behavior'))
    binary = guarded(Path(application['path']))
    assert binary.stat().st_size == application['bytes']
    assert executable_digest(binary) == application['sha256']
    fixture = dict(enums=[dict(name='E', values=['', 'α'], loc=LOC)],
                   nominals=[dict(name=name, underlying=dict(t=primitive), ops=[], loc=LOC,
                                  **({'scale': 2} if name == 'Money' else {}))
                             for name, primitive in [('Money', 'decimal'), ('Count', 'int'),
                                                     ('Label', 'string'), ('Flag', 'bool')]],
                   entities=[], derived=[], invariants=[], constraints=[], actions=[])
    plan = dict(format='core038.type-resolution-native-plan.v1', cases=460,
                versions=VERSIONS, option_depths=[0, 1, 2, 3], base_cases=cases(),
                application=application, controller_sha256=sha(read(Path(__file__))),
                scope='Finite actual admission cases. Expected type-resolution errors are distinguished from subsequent stored-field restrictions. Complete rejection results and Id/Ref declaration-hash distinction are checked. Success hashes are not independently derived; no native P1/P2 or general source theorem follows.')
    guarded(work / 'plan.json').write_text(json.dumps(plan, indent=2, ensure_ascii=False) + '\n')
    rows, reference_pairs = [], {}
    for version in VERSIONS:
        for base_index, (base, display, resolution_error, family) in enumerate(cases()):
            for depth in range(4):
                typ = copy.deepcopy(base)
                for _ in range(depth):
                    typ = dict(t='option', of=typ)
                wire = copy.deepcopy(fixture)
                wire.update(ir_version=version, entities=[dict(name='Target', fields=[], loc=LOC),
                    dict(name='Holder', fields=[dict(name='value', type=typ, loc=LOC)], loc=LOC)])
                if version in ['0.7', '0.8']:
                    wire['reads'] = []
                if version == '0.8':
                    wire['commands'] = []
                case = guarded(work / f'{len(rows):04d}')
                case.mkdir()
                raw = json.dumps(wire, ensure_ascii=False, separators=(',', ':')).encode()
                path = guarded(case / 'request.json')
                path.write_bytes(raw)
                argv = [str(binary), 'admit', str(path)]
                child = subprocess.run(argv, cwd=R, env={**os.environ, 'MALLOC_ARENA_MAX': '2'},
                                       capture_output=True, timeout=10)
                for channel, data in [('stdout', child.stdout), ('stderr', child.stderr)]:
                    guarded(case / (channel + '.txt')).write_bytes(data)
                error, stage = expected_error(display, resolution_error, family, depth)
                if version == '0.4' and family == 'ref':
                    error = ('UNSUPPORTED_IR_VERSION',
                             '`ref` is an entity lifecycle form and needs ir_version `0.5`')
                    stage = 'wire-version-before-resolution'
                row = dict(index=len(rows), version=version, base_index=base_index,
                           wire_type=typ, family=family, depth=depth, stage=stage,
                           expected_error=error, exit_code=child.returncode, argv=argv,
                           request_sha256=sha(raw), stdout_sha256=sha(child.stdout),
                           stderr_sha256=sha(child.stderr))
                guarded(case / 'result.json').write_text(json.dumps(row, indent=2) + '\n')
                assert not child.stderr and child.returncode == (2 if error else 0), row
                response = json.loads(child.stdout)
                if error:
                    problem = dict(code=error[0], message=error[1])
                    if stage != 'wire-version-before-resolution':
                        problem['loc'] = LOC
                    expected = dict(ok=False, errors=[problem],
                                    evaluation_order=[], items={})
                    assert response == expected, row
                else:
                    assert response['ok'] is True and response['errors'] == []
                    assert response['evaluation_order'] == [] and 'entity:Holder' in response['items']
                    if family in ['id', 'ref']:
                        reference_pairs[(version, depth, family)] = (
                            response['behavior_version'], response['items']['entity:Holder'])
                rows.append(row)
    pairs = []
    for version in VERSIONS:
        if version == '0.4':
            continue
        for depth in [0, 1]:
            identity, reference = reference_pairs[(version, depth, 'id')], reference_pairs[(version, depth, 'ref')]
            assert identity[0] != reference[0] and identity[1] != reference[1]
            pairs.append(dict(version=version, depth=depth, identity=identity, reference=reference))
    assert len(rows) == 460
    result = dict(format='core038.type-resolution-native-result.v1', cases=len(rows),
                  accepted=sum(x['stage'] == 'accepted' for x in rows),
                  rejected=sum(x['stage'] != 'accepted' for x in rows), rows=rows,
                  id_reference_distinction=pairs, native_correspondence='unestablished',
                  whole_product_complete=False)
    guarded(work / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k not in ['rows', 'id_reference_distinction']}))


if __name__ == '__main__':
    main()
