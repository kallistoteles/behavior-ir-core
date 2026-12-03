"""Serial performed semantic/audit controls with theorem-specific rejection."""
import json,re,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
CASES=[('wrong-add','Core038.NormalizationConsequencesChecks','integer_add_exact'),('skip-fixed-step','Core038.NormalizationConsequencesChecks','fixed_sum_preserves_intermediate_overflow'),('weak-root','Audit','Wrong expected theorem type'),('axiom-root','Audit','Unexpected transitive axiom')]
def main():
    assert len(sys.argv)==1 and not guarded(P/'active-tree.json').exists()
    stage=guarded(P/'completion-controls070001');stage.mkdir(mode=0o700,exist_ok=False)
    guarded(stage/'controller.py').write_bytes(read(Path(__file__)));results=[]
    for case,module,expected in CASES:
        run='evaluation-completion070-control-'+case+'001';name='completion070'+case.replace('-','')+'001'
        mode='audit' if module=='Audit' else 'smoke'
        argv=[sys.executable,'-B',str(F/'inputs/run.py'),'--phase44','--data-reserve3824',run,sys.executable,'-B',str(F/'inputs/evaluation_completion_gate070.py'),mode,name,case]
        child=subprocess.run(argv,cwd=R,capture_output=True,timeout=3650)
        for channel,raw in [('stdout',child.stdout),('stderr',child.stderr)]:guarded(stage/(case+'.'+channel+'.txt')).write_bytes(raw)
        guarded(stage/(case+'.command.json')).write_text(json.dumps(dict(argv=argv,exit_code=child.returncode))+'\n')
        assert child.returncode==0
        receipt=json.loads(read(F/'evidence'/run/'receipt.json'));after=json.loads(read(F/'evidence'/(run+'-source-after.json')))
        require_closed(receipt,after,{1});work=guarded(P/'registry-construction-checks'/name)
        assert read(work/'roots.json')==read(F/'inputs/evaluation-completion-roots070.json')
        command=json.loads(read(work/(module+'.command.json')));output=read(work/(module+'.stdout.txt')).decode();assert command['exit_code']==1
        if module=='Audit':
            assert expected in output
            assert json.loads(read(work/'Core038.EvaluationCompletionChecks.command.json'))['exit_code']==0
        else:
            # The complete result-type preservation theorem must still compile.
            # Rejection must occur in the separate exact semantic fixture.
            assert json.loads(read(work/'Core038.NormalizationConsequences.command.json'))['exit_code']==0
            source=read(work/'project'/(module.replace('.','/')+'.lean')).decode().splitlines()
            start=next(i+1 for i,line in enumerate(source) if line.startswith('theorem '+expected+' '))
            end=next((i+1 for i,line in enumerate(source) if i+1>start and line.startswith('theorem ')),len(source)+1)
            errors=[int(x) for x in re.findall(r'\.lean:(\d+):\d+: error(?:\([^)]*\))?:',output)]
            assert any(start<=line<end for line in errors)
            assert any(message in output for message in ['unsolved goals','Type mismatch','type mismatch','Tactic `decide` proved that the proposition','Tactic `rfl` failed'])
        row=dict(case=case,run=run,work=name,module=module,required_rejection=expected,exit_code=1,stop_reason=None,result_type_theorem_compiled=module!='Audit')
        results.append(row);guarded(stage/'result.json').write_text(json.dumps(dict(complete=False,controls=results),indent=2)+'\n')
        storage=[sys.executable,'-B',str(F/'inputs/evaluation_completion_storage070.py'),run,name,'1']
        child=subprocess.run(storage,cwd=R,capture_output=True,timeout=90)
        for channel,raw in [('stdout',child.stdout),('stderr',child.stderr)]:guarded(stage/(case+'.storage.'+channel+'.txt')).write_bytes(raw)
        guarded(stage/(case+'.storage.command.json')).write_text(json.dumps(dict(argv=storage,exit_code=child.returncode))+'\n');assert child.returncode==0
        print(json.dumps(row),flush=True)
    guarded(stage/'result.json').write_text(json.dumps(dict(complete=True,controls=results),indent=2)+'\n')
if __name__=='__main__':main()
