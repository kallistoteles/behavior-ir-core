"""Complete current native-source copies with one explicit owner-file change."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from source_manifest import verify

name, case = sys.argv[1:3]
assert name.isalnum() and case in ['mutant', 'benign']
quality = json.loads(read(F / 'evidence/current-native-quality-017.json'))
manifest_ref = quality['files_manifest']
verify(R, F / 'evidence', manifest_ref)
manifest = json.loads(read(F / 'evidence' / manifest_ref['path']))
project = guarded(P / 'command-source-variants' / name)
project.mkdir(parents=True, mode=0o700, exist_ok=False)
owner = 'crates/behavior-core/src/commands.rs'
rows = []
for entry in manifest:
    raw = read(R / entry['path'])
    assert (len(raw), hashlib.sha256(raw).hexdigest()) == (entry['bytes'], entry['sha256'])
    copied = raw
    if entry['path'] == owner:
        text = raw.decode()
        if case == 'mutant':
            before, after = 'Type::Entity(_) | Type::Exact(_) => false,', 'Type::Entity(_) | Type::Exact(_) => true,'
            assert text.count(before) == 1
            copied = text.replace(before, after, 1).encode()
        else:
            copied += b'\n// Benign actual-source control; function bodies and metadata unchanged.\n'
    target = guarded(project / entry['path'])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(copied)
    rows.append(dict(path=entry['path'], original_sha256=entry['sha256'],
                     candidate_sha256=hashlib.sha256(copied).hexdigest(),
                     bytes=len(copied), changed=raw != copied))
assert [row['path'] for row in rows if row['changed']] == [owner]
subject = dict(format='core038.actual-command-source-variant.v1', case=case, files=rows,
               original_git_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=R, text=True).strip(),
               original_manifest=manifest_ref, no_workspace_or_dependency_changes=True,
               scope='Whole native-source tree copied from the exact current quality table. Only one owner-file body line or appended comment changes. Production source is untouched; not a production correspondence acceptance.',
               controller_sha256=hashlib.sha256(read(Path(__file__))).hexdigest())
guarded(project / 'candidate-subject.json').write_text(json.dumps(subject, indent=2) + '\n')
guarded(project / 'controller.py').write_bytes(read(Path(__file__)))
verify(R, F / 'evidence', manifest_ref)
print(json.dumps(dict(project=str(project), files=len(rows), changed=[owner], case=case)))
