"""Check catalog elaboration against closed cached imports; never proof acceptance."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from model_gate import tools
from phase_profile_logic import require_closed
config=tools()
from check_proofs import theorem_audit_source_v2,validate_theorem_audit_v2
sha=lambda raw:hashlib.sha256(raw).hexdigest()
base=guarded(P/'migration-model-checks/proof2');require_closed(json.loads(read(E/'migration-model-proof002/receipt.json')),json.loads(read(E/'migration-model-proof002-source-after.json')),{1})
subject=json.loads(read(base/'subject.json'));imports=[]
for row in subject['sources']:
 relative=row['module'].replace('.','/')
 assert sha(read(guarded(F/'model'/(relative+'.lean'))))==row['sha256']==sha(read(guarded(base/'project'/(relative+'.lean'))))
 path=guarded(base/'compiled'/(relative+'.olean'));raw=read(path);imports.append({'path':str(path),'bytes':len(raw),'sha256':sha(raw)})
name=sys.argv[1];assert name.replace('-','').isalnum();work=guarded(P/'migration-audit-diagnosis'/name);work.mkdir(mode=0o700,parents=True,exist_ok=False)
guarded(work/'controller.py').write_bytes(read(guarded(Path(__file__))))
roots=json.loads(read(F/'inputs/migration-model-roots.json'));guarded(work/'roots.json').write_bytes(read(F/'inputs/migration-model-roots.json'))
old=json.loads(read(base/'roots.json'));assert [(r['id'],r['declaration'])for r in roots]==[(r['id'],r['declaration'])for r in old]
source=guarded(work/'AuditDiagnostic.lean');source.write_text(theorem_audit_source_v2('Core038.MigrationChecks',roots))
env=dict(os.environ);env.update(config['environment']);env.update(LEAN_PATH=str(base/'compiled'),LEAN_NUM_THREADS='1',MALLOC_ARENA_MAX='2');env.pop('LD_PRELOAD',None)
argv=[str(guarded(Path(config['sdk']))/'bin/lean'),'-j1','-s131072','-M4096',str(source)]
child=subprocess.run(argv,env=env,cwd=work,capture_output=True,timeout=120)
for suffix,raw in [('stdout.txt',child.stdout),('stderr.txt',child.stderr)]:guarded(work/suffix).write_bytes(raw)
if child.returncode==0:
 rows=[json.loads(line.removeprefix('CORE036_PROOF_AUDIT '))for line in child.stdout.decode().splitlines()if line.startswith('CORE036_PROOF_AUDIT ')];assert len(rows)==1;validate_theorem_audit_v2(rows[0],roots)
for row in imports:assert sha(read(guarded(Path(row['path']))))==row['sha256']
guarded(work/'result.json').write_text(json.dumps({'format':'core038.migration-audit-diagnosis.v1','argv':argv,'exit_code':child.returncode,'imports':imports,'roots':len(roots),'catalog_sha256':sha(read(work/'roots.json')),'diagnostic_cached_import_only':True,'fresh_kernel_acceptance':False,'native_correspondence':'unestablished'},indent=2)+'\n')
print(child.stdout.decode(errors='replace'));print(child.stderr.decode(errors='replace'));raise SystemExit(child.returncode)
