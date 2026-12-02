"""Bounded single-fixture proof diagnosis; cached imports confer no proof acceptance."""
import hashlib,json,os,re,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from model_gate import tools
name,case=sys.argv[1:3];assert re.fullmatch('[a-z0-9-]+',name)and re.fullmatch('MC[0-9]{3}',case)
work=guarded(P/'migration-model-diagnosis'/name);work.mkdir(mode=0o700,parents=True,exist_ok=False)
guarded(work/'controller.py').write_bytes(read(guarded(Path(__file__))))
base=guarded(P/'migration-model-checks/baseline5');model=read(guarded(F/'model/Core038/Migrations.lean'));assert model==read(guarded(base/'project/Core038/Migrations.lean'))
fixtures=read(guarded(F/'model/Core038/MigrationChecks.lean')).decode();prefix=fixtures[:fixtures.index('theorem MC001')]
proof_macro=model.decode();proof_macro=proof_macro[proof_macro.index('set_option linter.unusedSimpArgs false in\nmacro "migration_case"'):proof_macro.index('\nend Core038.Migrations')]
proof_macro=proof_macro.replace('"migration_case"','"migration_probe_case"').replace('(simp [execute','(simp +decide [execute')
start=prefix.index('macro "migration_closed_case"');prefix=prefix[:start]+proof_macro+'\n'+prefix[start:];prefix=prefix.replace('   migration_case))','   migration_probe_case))')
selected=re.findall(r'^theorem '+case+r' .*$',fixtures,re.M);assert len(selected)==1
project=guarded(work/'project');project.mkdir();source=guarded(project/'Probe.lean');source.write_text(prefix+selected[0]+'\nend Core038.Migrations.Checks\n')
config=tools();sdk=guarded(Path(config['sdk']));env=dict(os.environ);env.update(config['environment']);env.update(LEAN_PATH=str(base/'compiled'),LEAN_NUM_THREADS='1',MALLOC_ARENA_MAX='2');env.pop('LD_PRELOAD',None)
argv=[str(sdk/'bin/lean'),'-j1','-s131072','-M4096','-R',str(project),str(source)]
try:
 child=subprocess.run(argv,env=env,cwd=project,capture_output=True,timeout=60);stdout,stderr,code=child.stdout,child.stderr,child.returncode;timeout=False
except subprocess.TimeoutExpired as error:
 stdout,stderr,code=error.stdout or b'',error.stderr or b'',None;timeout=True
for suffix,raw in [('stdout.txt',stdout),('stderr.txt',stderr)]:guarded(work/suffix).write_bytes(raw)
guarded(work/'result.json').write_text(json.dumps({'format':'core038.migration-model-diagnosis.v1','argv':argv,'case':case,'exit_code':code,'inner_timeout_seconds':60,'timed_out':timeout,'model_sha256':hashlib.sha256(model).hexdigest(),'fixture_sha256':hashlib.sha256(fixtures.encode()).hexdigest(),'diagnostic_cached_import_only':True,'fresh_kernel_acceptance':False,'native_correspondence':'unestablished'},indent=2)+'\n')
print(stdout.decode(errors='replace'));print(stderr.decode(errors='replace'));raise SystemExit(1 if timeout else code)
