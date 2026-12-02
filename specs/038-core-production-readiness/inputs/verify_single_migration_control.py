"""Require an actual selected theorem failure from each changed-model control."""
import hashlib,json,re,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
case,run=sys.argv[1:3];work=sys.argv[3]if len(sys.argv)>3 else case
assert all(re.fullmatch('[a-z0-9-]+',s)for s in [case,run,work])
targets={'source-rules': ('MigrationSingleChecks', 'SC005'), 'target-globals': ('MigrationSingleChecks', 'SC021'), 'reference-errors': ('MigrationSingleChecks', 'SC019'), 'global-rule-order': ('MigrationSingleChecks', 'SC018'), 'requirement-count': ('MigrationSingleChecks', 'SC009'), 'skip-transform': ('MigrationSingleChecks', 'SC012'), 'skip-behavior': ('MigrationSingle', 'behavior_mismatch'), 'schema-gate': ('MigrationSingle', 'schema_irrelevant')}
module,theorem=targets[case];sha=lambda raw:hashlib.sha256(raw).hexdigest()
rp=guarded(E/run/'receipt.json');ap=guarded(E/(run+'-source-after.json'));r,a=json.loads(read(rp)),json.loads(read(ap));require_closed(r,a,{1})
assert work in r['argv'] and case in r['argv']
root=guarded(P/'single-migration-model-checks'/work);subject=json.loads(read(guarded(root/'subject.json')));assert subject['case']==case and subject['mode']=='smoke'
source=guarded(root/('project/Core038/'+module+'.lean'));raw=read(source);lines=raw.decode().splitlines();start=next(i+1 for i,line in enumerate(lines)if line.startswith('theorem '+theorem+' '))
end=next((i+1 for i,line in enumerate(lines)if i+1>start and line.startswith(('theorem ','def ','end '))),len(lines)+1)
command=json.loads(read(guarded(root/('Core038.'+module+'.command.json'))));assert command['exit_code']==1
stdout=read(guarded(root/('Core038.'+module+'.stdout.txt')));stderr=read(guarded(root/('Core038.'+module+'.stderr.txt')))
errors=[int(n)for n in re.findall(re.escape(module)+r'[.]lean:(\d+):\d+: error:',stdout.decode())]
assert any(start<=n<end for n in errors)
assert not any(marker in stdout+stderr for marker in [b'AssertionError',b'ModelControlAnchor',b'Variable name',b'heartbeat',b'maximum recursion depth',b'timeout'])
assert any(marker in stdout for marker in [b'unsolved goals',b'Not a definitional equality',b'Tactic `decide` failed',b'Tactic `rfl` failed']) or (b'Tactic `decide` proved' in stdout and b'is false' in stdout)
assert sha(raw)==next(row['sha256']for row in subject['sources']if row['module']=='Core038.'+module)
value={'format':'core038.single-migration-semantic-control.v1','case':case,'run':run,'work':work,'module':'Core038.'+module,'theorem':theorem,'theorem_line_interval':[start,end],'actual_error_lines':errors,'source_sha256':sha(raw),'verifier_sha256':sha(read(guarded(Path(__file__)))),'stdout_sha256':sha(stdout),'stderr_sha256':sha(stderr),'receipt_sha256':sha(read(rp)),'source_after_sha256':sha(read(ap)),'rejected_at_actual_selected_theorem':True,'native_source_changed':False,'scope':'Changed independent mathematical model, not an observed native runtime defect.'}
p=guarded(E/('single-migration-model-control-'+work+'.json'));assert not p.exists();p.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps({'case':case,'theorem':theorem,'effective':True}))
