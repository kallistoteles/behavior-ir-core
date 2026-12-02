"""Serial supervised semantic/audit controls; every result is independently qualified."""
import hashlib,json,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
py=sys.executable;I=F/'inputs';sha=lambda raw:hashlib.sha256(raw).hexdigest()
def load(p):return json.loads(read(guarded(p)))
def call(script,*args):subprocess.run([py,'-B',str(I/script),*args],cwd=R,check=True)
def run(name,work,mode,case):
 call('run.py','--phase26','--production-evidence160',name,py,'-B',str(I/'single_migration_gate.py'),work,mode,case)
 require_closed(load(E/name/'receipt.json'),load(E/(name+'-source-after.json')),{1})
call('cleanup153.py','single-migration','benign1','single-migration-model-benign001')
call('cleanup152.py','single003')
cases=['skip-behavior','schema-gate','source-rules','target-globals','reference-errors','global-rule-order','requirement-count','skip-transform']
for index,case in enumerate(cases,1):
 name='single-migration-model-'+case+'001';run(name,case,'smoke',case)
 call('verify_single_migration_control.py',case,name)
 if index%2==0:call('cleanup152.py','single-controls'+str(index))
 print(json.dumps({'semantic_control':case,'effective':True}),flush=True)
for case,message in [('wrong-root','Wrong expected theorem type'),('axiom-root','Unexpected transitive axiom')]:
 name='single-migration-model-'+case+'001';run(name,case,'proof',case)
 work=guarded(P/'single-migration-model-checks'/case)
 assert load(work/'check/lean-Core038-MigrationSingleChecks/result.json')['exit_code']==0
 assert load(work/'check/lean-Audit/result.json')['exit_code']==1
 raw=read(guarded(work/'check/lean-Audit/stdout.txt'));assert message.encode()in raw and b'heartbeat'not in raw
 if case=='axiom-root':assert b'injectedSingleBehavior'in raw
 value={'case':case,'work':case,'run':name,'diagnostic':message,'stdout_sha256':sha(raw),'native_correspondence':'unestablished'}
 target=guarded(E/('single-migration-model-audit-control-'+case+'.json'));assert not target.exists();target.write_text(json.dumps(value,indent=2)+'\n')
 call('cleanup153.py','single-migration',case,name)
 call('cleanup152.py','single-'+case)
 print(json.dumps({'audit_control':case,'effective':True}),flush=True)
print(json.dumps({'effective_semantic_controls':len(cases),'effective_audit_controls':2,'whole_product_complete':False}))
