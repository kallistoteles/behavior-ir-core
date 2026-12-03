"""Revalidate complete070 proof subjects, exact fault controls and Native fence."""
import hashlib,json,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
from source_manifest import verify
from command_construction_result import complete_export
from proof_check_cached_tool import validate_theorem_audit_v2
from kernel_export_v2 import validate_export
from evaluation_completion_contract070 import NEW,expand
from evaluation_completion_controls070 import CASES
sha=lambda raw:hashlib.sha256(raw).hexdigest()
load=lambda path:json.loads(read(guarded(path)))
def closed(run,expected):
    receipt=load(E/run/'receipt.json');require_closed(receipt,load(E/(run+'-source-after.json')),{expected});return receipt
def check():
    plan=load(F/'inputs/evaluation-completion-plan070.json');roots=load(F/'inputs/evaluation-completion-roots070.json')
    independent=load(F/'inputs/evaluation-operator-roots068.json')+load(F/'inputs/normalization-roots069.json')
    independent += [dict(id=f'EC{i:02d}',declaration=expand(name),expected_type=expand(expected)) for i,(name,expected) in enumerate(NEW,1)]
    assert roots==independent and len(roots)==57
    assert read(F/'model/Core038/EvaluationCompletionChecks.lean')==b'import Core038.EvaluationOperatorChecks\nimport Core038.NormalizationConsequencesChecks\n'
    for row in plan['foundations']:
        raw=read(R/row['path']);assert sha(raw[:row['prefix_bytes']])==row['prefix_sha256']
        if row['mode']=='exact':assert len(raw)==row['prefix_bytes']
    positives=[]
    for run,name,case in [('evaluation-completion070-proof003','completion070proof003','baseline'),('evaluation-completion070-benign001','completion070benign001','benign')]:
        receipt=closed(run,0);work=P/'registry-construction-checks'/name;subject=load(work/'subject.json');out=P/'tmp'/(name+'-proof-output');result=load(out/'result.json')
        assert subject['case']==case and result['status']=='proved_for_declared_subject'
        assert result['expected_roots']==roots and read(work/'roots.json')==read(F/'inputs/evaluation-completion-roots070.json')
        assert read(work/'plan.json')==read(F/'inputs/evaluation-completion-plan070.json')
        assert len(subject['sources'])==26 and set(result['source_sha256'])==set(plan['model_modules'])
        for row in subject['sources']:
            path=row['module'].replace('.','/')+'.lean';source=read(work/'project'/path)
            assert (len(source),sha(source))==(row['bytes'],row['sha256']) and result['source_sha256'][row['module']]==row['sha256']
            expected=read(F/'model'/path)
            if case=='benign' and row['module']=='Core038.NormalizationConsequencesChecks':expected+=b'\n-- Benign changed source: all57 independently frozen roots must recheck.\n'
            assert source==expected
        validate_theorem_audit_v2(result['audit'],roots)
        assert result['kernel_scope']=='selected_expected_root_transitive_dependencies' and result['all_imported_constants_rechecked'] is False
        exported=complete_export(out/'export-roots/stdout.txt');assert len(exported)<=32*1024**2 and sha(exported)==result['export_sha256']
        policy=validate_export(exported,roots);assert policy==result['export_policy'] and policy['root_count']==57
        assert set(policy['axioms'])<={'Classical.choice','Quot.sound','propext'}
        corrupted=complete_export(out/'wrong-root-proof.jsonl');assert len(corrupted)==len(exported) and corrupted!=exported
        assert sha(corrupted)==result['literal_replay_control']['wrong_proof_sha256'];validate_export(corrupted,roots)
        for row in result['commands']:
            for channel in ['stdout','stderr']:assert sha(complete_export(out/row['label']/(channel+'.txt')))==row[channel+'_sha256']
            assert row['exit_code']==(1 if row['label']=='fresh-kernel-wrong-proof' else 0)
        assert 'Core036 fresh default kernel accepts the solution' in read(out/'fresh-kernel/stdout.txt').decode()
        rejection=read(out/'fresh-kernel-wrong-proof/stdout.txt').decode();assert 'Core036 fresh default kernel rejects the solution' in rejection and 'mismatch' in rejection
        positives.append(dict(run=run,work=name,roots=57,selected_declarations=policy['declaration_count'],export_bytes=len(exported),export_sha256=sha(exported),invalid_proof_rejected=True))
    assert positives[0]['export_sha256']==positives[1]['export_sha256']
    controls=load(P/'completion-controls070001/result.json');assert controls['complete'] and len(controls['controls'])==4
    verified_controls=[]
    for row,(case,module,expected) in zip(controls['controls'],CASES):
        assert (row['case'],row['module'],row['required_rejection'])==(case,module,expected);closed(row['run'],1)
        work=P/'registry-construction-checks'/row['work'];subject=load(work/'subject.json');assert subject['case']==case
        assert read(work/'roots.json')==read(F/'inputs/evaluation-completion-roots070.json')
        assert load(work/(module+'.command.json'))['exit_code']==1
        assert load(work/'Core038.NormalizationConsequences.command.json')['exit_code']==0
        if module=='Audit':
            assert expected in read(work/(module+'.stdout.txt')).decode()
            assert load(work/'Core038.EvaluationCompletionChecks.command.json')['exit_code']==0
        else:
            import re
            source=read(work/'project'/(module.replace('.','/')+'.lean')).decode().splitlines()
            start=next(i+1 for i,line in enumerate(source) if line.startswith('theorem '+expected+' '))
            end=next((i+1 for i,line in enumerate(source) if i+1>start and line.startswith('theorem ')),len(source)+1)
            errors=[int(x) for x in re.findall(r'\.lean:(\d+):\d+: error(?:\([^)]*\))?:',read(work/(module+'.stdout.txt')).decode())]
            assert any(start<=line<end for line in errors)
        for source in subject['sources']:
            body=read(work/'project'/(source['module'].replace('.','/')+'.lean'));assert (len(body),sha(body))==(source['bytes'],source['sha256'])
        verified_controls.append({**row,'original_driver_semantic_control_flag':row['result_type_theorem_compiled'],'result_type_theorem_compiled':True})
    failures=[]
    for run in ['evaluation-completion070-proof001','evaluation-completion070-proof002']:
        r=closed(run,1);failures.append(dict(run=run,exit_code=r['exit_code'],stop_reason=r['stop_reason'],semantic_acceptance=False))
    development=[]
    for run in ['evaluation-completion070-red001']+[f'evaluation-completion070-dev{i:03d}' for i in range(2,20)]+['evaluation-completion070-cache-red001']:
        r=load(E/run/'receipt.json');require_closed(r,load(E/(run+'-source-after.json')),{0,1});development.append(dict(run=run,exit_code=r['exit_code'],development_only=True))
    closed('allocation-phase44-red001',1);closed('allocation-phase44-green001',0)
    quality=load(E/'current-native-quality-019.json');assert len(verify(R,E,quality['files_manifest']))==1631
    tasks=read(F/'tasks.md').decode();assert tasks.count('- [x]')==15 and tasks.count('- [ ]')==22
    return dict(format='core038.evaluation-completion-result070.v1',proofs=positives,controls=verified_controls,failed_attempts=failures,development=development,current_native_inputs=1631,native_runtime_changed=False,tasks_complete=15,tasks_open=22,whole_product_complete=False,
        resource_accounting=load(E/'completion-resource-accounting070001.json'),
        established='Complete24-form successful normal-output representation under explicit independent typing/registry/environment/state premises, recursive query-body representation, safe Boolean conversion and fixed/decimal bounds; exact valid-input fixtures. Proper-child representation is discharged by structural recursion.',
        remaining='Full admission/grid/exact-mode/progress and exact error correspondence, actual Rust P1-P8, original observations/Safety, final lifecycle/performance/independent release requirements remain open.')
def main():
    assert sys.argv[1:] in [[],['check']];result=check();path=guarded(E/'evaluation-completion-070.json')
    if sys.argv[1:]:assert load(path)==result
    else:assert not path.exists();path.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({key:result[key] for key in ['current_native_inputs','tasks_complete','tasks_open','whole_product_complete']}))
if __name__=='__main__':main()
