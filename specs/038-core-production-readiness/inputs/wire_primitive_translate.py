"""Translate the complete retained production extraction without a crashing diagnostic."""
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

producer = guarded(P / 'typing-extractions/wire055001')
receipt = json.loads(read(F / 'evidence/wire-primitive-extract001/receipt.json'))
after = json.loads(read(F / 'evidence/wire-primitive-extract001-source-after.json'))
require_closed(receipt, after, {1})
subject = json.loads(read(producer / 'subject.json'))
prior = json.loads(read(producer / 'result.json'))
closure = json.loads(read(producer / 'body-closure.json'))
assert subject['source_mode'] == 'production' and subject['projection'] is None
assert prior['charon_succeeded'] and not prior['aeneas_succeeded'] and closure['complete']
assert len(closure['methods']) == 1 and closure['methods'][0]['name'] == 'prim_of'
ir = read(producer / 'behavior_core.llbc')
assert hashlib.sha256(ir).hexdigest() == closure['llbc_sha256']
assert not json.loads(ir)['has_errors']
owner = subject['config']['owner']
assert hashlib.sha256(read(R / owner['path'])).hexdigest() == owner['sha256'] == closure['owner_sha256']
tools = json.loads(read(F / 'inputs/tools.json'))
tool = guarded(Path(tools['analysis']['aeneas']['path']))
assert executable_digest(tool) == tools['analysis']['aeneas']['sha256']
work = guarded(P / 'typing-translations/wire055002')
work.mkdir(parents=True, mode=0o700, exist_ok=False)
guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
for source, target in [('behavior_core.llbc', 'behavior_core.llbc'),
                       ('types.rs', 'owner.rs'), ('body-closure.json', 'body-closure.json'),
                       ('subject.json', 'producer-subject.json'), ('result.json', 'producer-result.json')]:
    guarded(work / target).write_bytes(read(producer / source))
options = list(subject['config']['aeneas_options'])
assert options.count('-print-unknown-externals') == 1
options.remove('-print-unknown-externals')
output = guarded(work / 'generated')
output.mkdir()
argv = [str(tool), *options, '-dest', str(output), str(work / 'behavior_core.llbc')]
guarded(work / 'subject.json').write_text(json.dumps(dict(
    format='core038.actual-wire-translation.v1', producer='wire-primitive-extract001',
    producer_subject_sha256=hashlib.sha256(read(producer / 'subject.json')).hexdigest(),
    source_owner=owner, source_mode='production', llbc_sha256=closure['llbc_sha256'],
    argv=argv, only_option_change='Remove optional crashing -print-unknown-externals diagnostic',
    no_added_opacity_or_exclusion=True, native_correspondence='unestablished',
    whole_product_complete=False), indent=2) + '\n')
env = {**os.environ, **tools['analysis_environment'], 'TMPDIR': str(P / 'tmp')}


def restrict():
    ceiling = subject['config']['aeneas_address_space_bytes']
    resource.setrlimit(resource.RLIMIT_AS, (ceiling, ceiling))


child = subprocess.run(argv, cwd=R, env=env, capture_output=True,
                       timeout=subject['config']['aeneas_timeout_seconds'], preexec_fn=restrict)
guarded(work / 'stdout.txt').write_bytes(child.stdout)
guarded(work / 'stderr.txt').write_bytes(child.stderr)
guarded(work / 'result.json').write_text(json.dumps(dict(
    format='core038.actual-wire-translation-result.v1', argv=argv, exit_code=child.returncode,
    stdout_sha256=hashlib.sha256(child.stdout).hexdigest(),
    stderr_sha256=hashlib.sha256(child.stderr).hexdigest(),
    native_correspondence='unestablished', whole_product_complete=False), indent=2) + '\n')
print(child.stdout.decode(errors='replace')[-2500:])
print(child.stderr.decode(errors='replace')[-2500:])
raise SystemExit(child.returncode)
