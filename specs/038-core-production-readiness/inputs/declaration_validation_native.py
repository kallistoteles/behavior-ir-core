"""Finite actual admission comparisons of pre-hash validation and name claims."""
import copy
import hashlib
import itertools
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

VERSIONS = ['0.4', '0.5', '0.6', '0.7', '0.8']
UNDERLYINGS = [dict(t=t) for t in ['bool', 'int', 'decimal', 'string']] + [
    dict(t='option', of=dict(t='int')), dict(t='enum', name='E')]
OPERATIONS = [[], ['order'], ['mystery'], ['mystery', 'add'],
              ['order', 'mystery', 'mystery'], ['add', 'add'], ['scale', 'ratio'],
              ['mystery', 'other']]
SCALES = [None, 0, 28, 29, 2**64 - 1]


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def loc(line):
    return dict(file='declaration-validation.json', line=line)


def error(code, message, line):
    return dict(code=code, message=message, loc=loc(line))


def nominal(underlying, operations, scale, line=5):
    raw = dict(name='N', underlying=underlying, ops=operations, loc=loc(line))
    if scale is not None:
        raw['scale'] = scale
    return raw


def expected_nominal(underlying, operations, scale):
    primitive = underlying['t'] in ['bool', 'int', 'decimal', 'string']
    if not primitive:
        return [error('TYPE_MISMATCH', 'nominal `N` must wrap a primitive', 5)], False
    known = {'order', 'add', 'scale', 'ratio'}
    problems = [error('DECODE_ERROR', f'unknown operation `{op}`', 5)
                for op in operations if op not in known]
    numeric = underlying['t'] in ['int', 'decimal']
    permissions_allowed = not (set(operations) & known) or numeric
    if not permissions_allowed:
        problems.append(error('TYPE_MISMATCH', 'operations on `N` require a numeric underlying type', 5))
    if scale is not None:
        if underlying['t'] != 'decimal':
            problems.append(error('SCALE_NOT_DECIMAL', 'only decimal-based nominals can have a scale (`N`)', 5))
        elif scale > 28:
            problems.append(error('SCALE_OUT_OF_RANGE', f'the scale of `N` must be 0–28, not {scale}', 5))
    # Scale errors retain a normalized temporary candidate; unknown operations
    # and disallowed permissions prevent candidate insertion.
    return problems, all(op in known for op in operations) and permissions_allowed


def namespace_cases():
    enum_empty = dict(name='N', values=[], loc=loc(3))
    enum_valid = dict(name='N', values=['', 'α'], loc=loc(3))
    valid = nominal(dict(t='decimal'), [], None)
    unknown_nominal = error('UNKNOWN_TYPE', 'unknown nominal type `N`', 20)
    unknown_enum = error('UNKNOWN_TYPE', 'unknown enum `N`', 20)
    dup = lambda line: error('DUPLICATE_NAME', '`N` is declared more than once', line)
    return [
        ('invalid-enum-reserves-name', [enum_empty], [valid], 'nominal', [],
         [error('DECODE_ERROR', 'enum `N` has no values', 3), dup(5), unknown_nominal]),
        ('valid-enum-reserves-name', [enum_valid], [valid], 'nominal', [], [dup(5), unknown_nominal]),
        ('invalid-nominal-reserves-name', [], [nominal(dict(t='option', of=dict(t='int')), [], None),
                                              {**valid, 'loc': loc(6)}], 'nominal', [],
         [error('TYPE_MISMATCH', 'nominal `N` must wrap a primitive', 5), dup(6), unknown_nominal]),
        ('scale-error-keeps-candidate', [], [nominal(dict(t='bool'), [], 0),
                                            {**valid, 'loc': loc(6)}], 'nominal', [],
         [error('SCALE_NOT_DECIMAL', 'only decimal-based nominals can have a scale (`N`)', 5), dup(6)]),
        ('invalid-first-enum', [enum_empty, {**enum_valid, 'loc': loc(4)}], [], 'enum', [],
         [error('DECODE_ERROR', 'enum `N` has no values', 3), dup(4), unknown_enum]),
        ('duplicate-skips-invalid-enum', [enum_valid, {**enum_empty, 'loc': loc(4)}], [], 'enum', [], [dup(4)]),
        ('entity-shares-type-namespace', [enum_valid], [], 'enum', [dict(name='N', fields=[], loc=loc(18))], [dup(18)]),
    ]


def main():
    work = guarded(P / 'declaration-validation-native/eval054native001')
    work.mkdir(parents=True, mode=0o700, exist_ok=False)
    guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
    quality = json.loads(read(F / 'evidence/current-native-quality-017.json'))
    application = next(x for x in quality['compiled_applications'] if x['path'].endswith('/behavior'))
    binary = guarded(Path(application['path']))
    assert binary.stat().st_size == application['bytes'] and executable_digest(binary) == application['sha256']
    plan = dict(format='core038.declaration-validation-native-plan.v1', cases=1235,
                versions=VERSIONS, underlyings=UNDERLYINGS, operations=OPERATIONS,
                scales=SCALES, namespace_cases=namespace_cases(), application=application,
                controller_sha256=sha(read(Path(__file__))),
                scope='Finite pre-hash declaration/error comparisons through actual admission. A dependent field detects whether invalid scale still leaves a temporary candidate. Namespace cases retain failed-name claims. Complete rejection results/diagnostic ordering/multiplicity/exits checked; accepted hashes and universal native correspondence remain open.')
    guarded(work / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')
    rows = []

    def run(version, label, enums, nominals, field_kind, extra_entities, problems):
        wire = dict(ir_version=version, enums=enums, nominals=nominals,
                    entities=extra_entities + [dict(name='Holder', loc=loc(19), fields=[
                        dict(name='value', type=dict(t=field_kind, name='N'), loc=loc(20))])],
                    derived=[], invariants=[], constraints=[], actions=[])
        if version in ['0.7', '0.8']:
            wire['reads'] = []
        if version == '0.8':
            wire['commands'] = []
        problems = sorted(problems, key=lambda x: (x['loc']['file'], x['loc']['line'], x['code']))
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
        row = dict(index=len(rows), version=version, label=label, argv=argv,
                   exit_code=child.returncode, expected_errors=problems,
                   request_sha256=sha(raw), stdout_sha256=sha(child.stdout), stderr_sha256=sha(child.stderr))
        guarded(case / 'result.json').write_text(json.dumps(row, indent=2) + '\n')
        assert not child.stderr and child.returncode == (2 if problems else 0), row
        response = json.loads(child.stdout)
        if problems:
            assert response == dict(ok=False, errors=problems, evaluation_order=[], items={}), row
        else:
            assert response['ok'] is True and response['errors'] == []
            assert response['evaluation_order'] == [] and 'nominal:N' in response['items']
        rows.append(row)

    for version in VERSIONS:
        for index, (underlying, operations, scale) in enumerate(itertools.product(UNDERLYINGS, OPERATIONS, SCALES)):
            problems, candidate = expected_nominal(underlying, operations, scale)
            if not candidate:
                problems.append(error('UNKNOWN_TYPE', 'unknown nominal type `N`', 20))
            run(version, f'nominal-{index}', [dict(name='E', values=['v'], loc=loc(3))],
                [nominal(underlying, operations, scale)], 'nominal', [], problems)
        for label, enums, nominals, field_kind, entities, problems in namespace_cases():
            run(version, label, enums, nominals, field_kind, entities, problems)
    assert len(rows) == 1235
    result = dict(format='core038.declaration-validation-native-result.v1', cases=len(rows),
                  accepted=sum(not x['expected_errors'] for x in rows),
                  rejected=sum(bool(x['expected_errors']) for x in rows), rows=rows,
                  native_correspondence='unestablished', whole_product_complete=False)
    guarded(work / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'rows'}))


if __name__ == '__main__':
    main()
