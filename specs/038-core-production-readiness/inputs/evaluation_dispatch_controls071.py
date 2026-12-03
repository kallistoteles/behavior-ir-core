"""Qualify actual Rust fault plus weakened-type and injected-axiom controls."""
import json,re,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
from evaluation_dispatch_variants071 import verify_extraction
load=lambda path:json.loads(read(guarded(path)))
def main():
    assert len(sys.argv)==1 and not guarded(P/'active-tree.json').exists()
    stage=guarded(P/'dispatch071-controls001');stage.mkdir(mode=0o700,exist_ok=False);guarded(stage/'controller.py').write_bytes(read(Path(__file__)));rows=[]
    verify_extraction('mutant')
    run='evaluation-dispatch071-mutant001';work=P/'registry-construction-checks/dispatch071mutant001'
    require_closed(load(F/'evidence'/run/'receipt.json'),load(F/'evidence'/(run+'-source-after.json')),{1})
    assert load(work/'BehaviorCore.Funs.command.json')['exit_code']==0
    assert load(work/'Core038.EvaluationDispatch.command.json')['exit_code']==1
    source=read(work/'project/Core038/EvaluationDispatch.lean').decode().splitlines();start=next(i+1 for i,line in enumerate(source) if line.startswith('theorem integer_is_integer '));end=next(i+1 for i,line in enumerate(source) if i+1>start and line.startswith('theorem '))
    output=read(work/'Core038.EvaluationDispatch.stdout.txt').decode();errors=[int(x) for x in re.findall(r'\.lean:(\d+):\d+: error(?:\([^)]*\))?:',output)]
    assert any(start<=line<end for line in errors)
    rows.append(dict(case='actual-rust-mutant',run=run,work='dispatch071mutant001',required_rejection='integer_is_integer',generated_actual_body_compiled=True,semantic_acceptance=False))
    for case,expected in [('weak-root','Wrong expected theorem type'),('axiom-root','Unexpected transitive axiom')]:
        run='evaluation-dispatch071-'+case+'001';name='dispatch071'+case.replace('-','')+'001'
        argv=[sys.executable,'-B',str(F/'inputs/run.py'),'--phase45','--data-reserve3824',run,sys.executable,'-B',str(F/'inputs/evaluation_dispatch_gate071.py'),'audit',name,case]
        child=subprocess.run(argv,cwd=R,capture_output=True,timeout=3650)
        for channel,raw in [('stdout',child.stdout),('stderr',child.stderr)]:guarded(stage/(case+'.'+channel+'.txt')).write_bytes(raw)
        guarded(stage/(case+'.command.json')).write_text(json.dumps(dict(argv=argv,exit_code=child.returncode))+'\n');assert child.returncode==0
        require_closed(load(F/'evidence'/run/'receipt.json'),load(F/'evidence'/(run+'-source-after.json')),{1})
        work=P/'registry-construction-checks'/name
        assert read(work/'roots.json')==read(F/'inputs/evaluation-dispatch-roots071.json')
        assert load(work/'Core038.EvaluationDispatchChecks.command.json')['exit_code']==0
        assert load(work/'Audit.command.json')['exit_code']==1 and expected in read(work/'Audit.stdout.txt').decode()
        rows.append(dict(case=case,run=run,work=name,required_rejection=expected,all_application_modules_compiled=True,semantic_acceptance=False))
        guarded(stage/'result.json').write_text(json.dumps(dict(complete=False,controls=rows),indent=2)+'\n')
        argv=[sys.executable,'-B',str(F/'inputs/evaluation_dispatch_storage071.py'),run,name,'1'];child=subprocess.run(argv,cwd=R,capture_output=True,timeout=90)
        for channel,raw in [('stdout',child.stdout),('stderr',child.stderr)]:guarded(stage/(case+'.storage.'+channel+'.txt')).write_bytes(raw)
        guarded(stage/(case+'.storage.command.json')).write_text(json.dumps(dict(argv=argv,exit_code=child.returncode))+'\n');assert child.returncode==0
        print(json.dumps(rows[-1]),flush=True)
    guarded(stage/'result.json').write_text(json.dumps(dict(complete=True,controls=rows),indent=2)+'\n')
if __name__=='__main__':main()
