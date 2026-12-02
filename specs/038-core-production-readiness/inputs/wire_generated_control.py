"""Changed generated body/comment must fail the exact proof-admission fence."""
import copy
import json
from pathlib import Path
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from wire_generated_identity import verify_generated_sources

producer = guarded(P / 'typing-translations/wire055002/generated')
fence = json.loads(read(F / 'evidence/wire-generated-fence-001.json'))
verify_generated_sources(producer, fence)
work = guarded(P / 'wire-generated-control001')
work.mkdir(mode=0o700, exist_ok=False)
guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
for row in fence['files']:
    guarded(work / row['name']).write_bytes(read(producer / row['name']))
verify_generated_sources(work, fence)
target = guarded(work / 'Funs.lean')
original = read(target)
results = []
for label, raw in [('body', original.replace(b'wire.WType.Bool => ok (some semantic.types.Prim.PrimBool)',
                                           b'wire.WType.Bool => ok (some semantic.types.Prim.Int)', 1)),
                   ('comment', original + b'\n-- Changed generated source must not silently pass.\n')]:
    assert raw != original
    target.write_bytes(raw)
    guarded(work / (label + '.lean')).write_bytes(raw)
    try:
        verify_generated_sources(work, fence)
    except ValueError as error:
        assert str(error) == 'WireGeneratedIdentity:Funs.lean'
        results.append(dict(case=label, rejected_by=str(error)))
    else:
        raise AssertionError('WireGeneratedTamperEscaped:' + label)
target.write_bytes(original)
verify_generated_sources(work, fence)
wrong = copy.deepcopy(fence)
wrong['files'].pop()
try:
    verify_generated_sources(work, wrong)
except ValueError as error:
    assert str(error) == 'WireGeneratedFileSet'
    results.append(dict(case='omission', rejected_by=str(error)))
else:
    raise AssertionError('WireGeneratedOmissionEscaped')
result = dict(controls=results, original_passes=True, production_sources_untouched=True, whole_product_complete=False)
guarded(work / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
