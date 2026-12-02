"""Reproduce generated source from the exact complete LLBC before proof acceptance."""
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from phase_profile_logic import require_closed
from endpoint_baseline import executable_digest

producer = guarded(P / 'typing-extractions/command058001')
require_closed(json.loads(read(F / 'evidence/command-scalar-extract001/receipt.json')),
               json.loads(read(F / 'evidence/command-scalar-extract001-source-after.json')), {0})
subject = json.loads(read(producer / 'subject.json'))
closure = json.loads(read(producer / 'body-closure.json'))
assert closure['complete'] and len(closure['methods']) == 1 and closure['methods'][0]['name'] == 'supported_scalar'
llbc = read(producer / 'behavior_core.llbc')
assert hashlib.sha256(llbc).hexdigest() == closure['llbc_sha256']
tools = json.loads(read(F / 'inputs/tools.json'))
tool = guarded(Path(tools['analysis']['aeneas']['path']))
assert executable_digest(tool) == tools['analysis']['aeneas']['sha256']
work = guarded(P / 'command-generated-fence001')
work.mkdir(mode=0o700, exist_ok=False)
guarded(work / 'behavior_core.llbc').write_bytes(llbc)
guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
output = guarded(work / 'generated')
output.mkdir()
argv = [str(tool), *subject['config']['aeneas_options'], '-dest', str(output), str(work / 'behavior_core.llbc')]
assert argv[-3] == '-dest'
argv[-2:] = [str(output), str(work / 'behavior_core.llbc')]
env = {**os.environ, **tools['analysis_environment'], 'TMPDIR': str(P / 'tmp')}


def restrict():
    resource.setrlimit(resource.RLIMIT_AS, (4 * 1024**3, 4 * 1024**3))


child = subprocess.run(argv, cwd=R, env=env, capture_output=True, timeout=180, preexec_fn=restrict)
guarded(work / 'stdout.txt').write_bytes(child.stdout)
guarded(work / 'stderr.txt').write_bytes(child.stderr)
assert child.returncode == 0
rows = []
for name in ['Types.lean', 'Funs.lean', 'BehaviorCore.lean']:
    before, reproduced = read(producer / 'generated' / name), read(output / name)
    assert before == reproduced
    rows.append(dict(name=name, bytes=len(before), sha256=hashlib.sha256(before).hexdigest()))
result = dict(format='core038.actual-command-generated-fence.v1', files=rows,
              llbc_sha256=closure['llbc_sha256'], aeneas_sha256=tools['analysis']['aeneas']['sha256'],
              argv=argv, reproduction_equal=True, controller_sha256=hashlib.sha256(read(Path(__file__))).hexdigest(),
              native_correspondence='unestablished', whole_product_complete=False)
guarded(work / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
guarded(F / 'evidence/command-generated-fence-001.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(dict(generated_sources_reproduced=len(rows), whole_product_complete=False)))
