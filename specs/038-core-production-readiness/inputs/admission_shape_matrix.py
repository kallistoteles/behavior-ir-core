"""Finite actual-CLI comparison of necessary nominal declaration conditions.

This is conformance evidence, not a universal Rust/Lean correspondence proof.
Every request, full response, diagnostic and exit code is retained.
"""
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
PRIMITIVES = ['bool', 'int', 'decimal', 'string']
SCALES = [None, 0, 1, 28, 29, 255, 256, 2**64 - 1]
PERMISSIONS = ['order', 'add', 'scale', 'ratio']
LOC = dict(file='admission-shape.json', line=1)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def expected_errors(primitive, mask, scale):
    errors = []
    if mask and primitive not in ['int', 'decimal']:
        errors.append(dict(code='TYPE_MISMATCH',
                           message='operations on `N` require a numeric underlying type', loc=LOC))
    if scale is not None:
        if primitive != 'decimal':
            errors.append(dict(code='SCALE_NOT_DECIMAL',
                               message='only decimal-based nominals can have a scale (`N`)', loc=LOC))
        elif scale > 28:
            errors.append(dict(code='SCALE_OUT_OF_RANGE',
                               message=f'the scale of `N` must be 0–28, not {scale}', loc=LOC))
    return sorted(errors, key=lambda x: (x['loc']['file'], x['loc']['line'], x['code']))


def main():
    work = guarded(P / 'admission-shape-checks' / 'eval052matrix001')
    work.mkdir(parents=True, mode=0o700, exist_ok=False)
    guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
    quality = json.loads(read(F / 'evidence/current-native-quality-017.json'))
    application = next(x for x in quality['compiled_applications'] if x['path'].endswith('/behavior'))
    binary = guarded(Path(application['path']))
    assert binary.stat().st_size == application['bytes']
    assert executable_digest(binary) == application['sha256']
    plan = dict(format='core038.admission-shape-matrix-plan.v1', versions=VERSIONS,
                primitives=PRIMITIVES, permission_subsets=16, scales=SCALES,
                cases=2560, application=application,
                controller_sha256=sha(read(Path(__file__))),
                model_sha256=sha(read(F / 'model/Core038/EvaluationTyping.lean')),
                scope='Finite necessary declaration-shape comparison only. Rejections compare the complete AdmissionResult, messages, locations, error order and exit code. Accepted cases check success/empty errors and nominal item presence; declaration and program hash derivation is not independently proved. Full admission, follow-on diagnostics, source correspondence and production acceptance remain open.')
    guarded(work / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')
    rows = []
    for version, primitive, mask, scale in itertools.product(VERSIONS, PRIMITIVES, range(16), SCALES):
        index = len(rows)
        case = guarded(work / f'{index:04d}')
        case.mkdir()
        nominal = dict(name='N', underlying=dict(t=primitive),
                       ops=[op for bit, op in enumerate(PERMISSIONS) if mask & (1 << bit)], loc=LOC)
        if scale is not None:
            nominal['scale'] = scale
        wire = dict(ir_version=version, enums=[], nominals=[nominal], entities=[],
                    derived=[], invariants=[], constraints=[], actions=[])
        if version in ['0.7', '0.8']:
            wire['reads'] = []
        if version == '0.8':
            wire['commands'] = []
        raw = json.dumps(wire, separators=(',', ':')).encode()
        request = guarded(case / 'request.json')
        request.write_bytes(raw)
        argv = [str(binary), 'admit', str(request)]
        child = subprocess.run(argv, cwd=R, env={**os.environ, 'MALLOC_ARENA_MAX': '2'},
                               capture_output=True, timeout=10)
        guarded(case / 'stdout.txt').write_bytes(child.stdout)
        guarded(case / 'stderr.txt').write_bytes(child.stderr)
        errors = expected_errors(primitive, mask, scale)
        row = dict(index=index, version=version, primitive=primitive, mask=mask, scale=scale,
                   argv=argv, exit_code=child.returncode, request_sha256=sha(raw),
                   stdout_sha256=sha(child.stdout), stderr_sha256=sha(child.stderr),
                   expected_errors=errors, expected_exit_code=2 if errors else 0)
        guarded(case / 'result.json').write_text(json.dumps(row, indent=2) + '\n')
        response = json.loads(child.stdout)
        assert not child.stderr and child.returncode == row['expected_exit_code'], row
        if errors:
            assert response == dict(ok=False, errors=errors, evaluation_order=[], items={}), row
        else:
            assert set(response) == {'ok', 'errors', 'evaluation_order', 'items', 'behavior_version'}, row
            assert response['ok'] is True and response['errors'] == [] and response['evaluation_order'] == [], row
            assert set(response['items']) == {'nominal:N'} and isinstance(response['behavior_version'], str), row
        rows.append(row)
    assert len(rows) == plan['cases']
    result = dict(format='core038.admission-shape-matrix-result.v1', cases=len(rows),
                  accepted=sum(not x['expected_errors'] for x in rows),
                  rejected=sum(bool(x['expected_errors']) for x in rows),
                  exact_rejection_diagnostics=True, rows=rows,
                  native_correspondence='unestablished', whole_product_complete=False)
    guarded(work / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'rows'}))


if __name__ == '__main__':
    main()
