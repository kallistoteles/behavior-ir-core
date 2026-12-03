"""Revalidate source-bound dispatch evidence without claiming whole native Core."""
import hashlib,json,re,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
from source_manifest import verify
from command_construction_result import complete_export
from proof_check_cached_tool import validate_theorem_audit_v2
from kernel_export_v2 import validate_export
from evaluation_dispatch_variants071 import verify_extraction
sha=lambda raw:hashlib.sha256(raw).hexdigest()
load=lambda path:json.loads(read(guarded(path)))
def closed(run,codes):
    receipt=load(E/run/'receipt.json');require_closed(receipt,load(E/(run+'-source-after.json')),codes);return receipt
def check():
    roots=load(F/'inputs/evaluation-dispatch-roots071.json');assert len(roots)==9
    assert [row['declaration'].split('.')[-1] for row in roots]==['primitive_integer_test','native_dispatch','related_dispatch','nominal_dispatch','dispatch_total','optional_not_integer','exact_not_integer','integer_is_integer','boolean_not_integer']
    normalize=lambda value:' '.join(value.split())
    assert normalize(roots[2]['expected_type'])==normalize('''∀ (native : behavior_core.semantic.types.Type) (model : Core038.Values.Ty), Core038.CommandScalar.Represents native model → behavior_core.eval.is_integer native = Aeneas.Std.Result.ok (Core038.Expressions.integerType model)''')
    assert normalize(roots[7]['expected_type'])=='behavior_core.eval.is_integer .Int = Aeneas.Std.Result.ok true'
    foundations=load(F/'inputs/evaluation-dispatch-foundations071.json')
    for row in foundations['foundations']:assert sha(read(F/row['path']))==row['sha256']
    assert sha(read(P/'dispatch071-library002/manifest.json'))==foundations['library_manifest_sha256']
    positives=[]
    for run,name,case in [('evaluation-dispatch071-proof001','dispatch071proof001','baseline'),('evaluation-dispatch071-benign-proof001','dispatch071benignproof001','benign')]:
        receipt=closed(run,{0});work=P/'registry-construction-checks'/name;subject=load(work/'subject.json');out=P/'tmp'/(name+'-proof-output');result=load(out/'result.json')
        assert subject.get('case','baseline')==case and result['status']=='proved_for_declared_subject'
        assert result['expected_roots']==roots and read(work/'roots.json')==read(F/'inputs/evaluation-dispatch-roots071.json')
        assert len(subject['sources'])==13 and set(result['source_sha256'])=={row['module'] for row in subject['sources']}
        if case=='baseline':
            producer=P/'typing-extractions/dispatch071001';closure=load(producer/'body-closure.json');closed('evaluation-dispatch071-extract001',{0})
            assert load(producer/'subject.json')['source_mode']=='production'
            assert subject['producer_closure_sha256']==sha(read(producer/'body-closure.json'))
        else:
            producer,_,closure,_=verify_extraction('benign')
            assert load(work/'producer-closure.json')==closure and subject['producer_closure_sha256']==sha(read(work/'producer-closure.json'))
        assert subject['producer_subject_sha256']==sha(read(producer/'subject.json'))
        assert subject['native_correspondence']=='unestablished' and subject['whole_product_complete'] is False
        for row in subject['sources']:
            relative=row['module'].replace('.','/')+'.lean';source=read(work/'project'/relative)
            assert (len(source),sha(source))==(row['bytes'],row['sha256']) and result['source_sha256'][row['module']]==row['sha256']
            if row['module']=='BehaviorCore.TypesExternal':expected=read(F/'model/TypingPrimitives/TypesExternal.lean')
            elif row['module']=='BehaviorCore.FunsExternal':expected=read(F/'model/TypingPrimitives/DispatchFunsExternal.lean')
            elif row['module'].startswith('BehaviorCore.'):expected=read(producer/'generated'/(row['module'].split('.')[-1]+'.lean'))
            else:expected=read(F/'model'/relative)
            assert source==expected
        fence=load(work/'generated-fence.json');assert fence['reproduction_equal'] and fence['llbc_sha256']==closure['llbc_sha256'] and len(fence['files'])==5
        assert load(work/'reproduction.command.json')['exit_code']==0
        for row in fence['files']:
            body=read(work/'reproduced'/row['name']);assert body==read(producer/'generated'/row['name']) and (len(body),sha(body))==(row['bytes'],row['sha256'])
        validate_theorem_audit_v2(result['audit'],roots)
        original=complete_export(out/'export-roots/stdout.txt');invalid=complete_export(out/'wrong-root-proof.jsonl')
        assert len(original)==len(invalid)==12391785 and original!=invalid
        assert sha(original)==result['export_sha256'] and sha(invalid)==result['literal_replay_control']['wrong_proof_sha256']
        policy=validate_export(original,roots);validate_export(invalid,roots);assert policy==result['export_policy'] and policy['declaration_count']==3533
        assert set(policy['axioms'])<={'Classical.choice','Quot.sound','propext'}
        for command in result['commands']:
            assert command['exit_code']==(1 if command['label']=='fresh-kernel-wrong-proof' else 0)
            for channel in ['stdout','stderr']:assert sha(complete_export(out/command['label']/(channel+'.txt')))==command[channel+'_sha256']
        assert 'Core036 fresh default kernel accepts the solution' in read(out/'fresh-kernel/stdout.txt').decode()
        negative=read(out/'fresh-kernel-wrong-proof/stdout.txt').decode();assert 'Core036 fresh default kernel rejects the solution' in negative and 'mismatch' in negative
        usage=receipt['initial_resource_observation']['growth_apparent_unique_inode_bytes'];assert 8589934592-usage['cache']>=64*1024**2 and 1073741824-usage['temporary']>=80*1024**2
        positives.append(dict(run=run,work=name,roots=9,selected_declarations=3533,export_bytes=len(original),export_sha256=sha(original),invalid_proof_rejected=True,generated_sources_reproduced=5,prospective_role_margins_met=True))
    assert positives[0]['export_sha256']==positives[1]['export_sha256']
    controls=load(P/'dispatch071-controls001/result.json');assert controls['complete'] and len(controls['controls'])==3
    verify_extraction('mutant')
    for row in controls['controls']:
        closed(row['run'],{1});work=P/'registry-construction-checks'/row['work']
        assert load(work/'BehaviorCore.Funs.command.json')['exit_code']==0
        if row['case']=='actual-rust-mutant':
            assert load(work/'Core038.EvaluationDispatch.command.json')['exit_code']==1
            source=read(work/'project/Core038/EvaluationDispatch.lean').decode().splitlines();start=next(i+1 for i,line in enumerate(source) if line.startswith('theorem integer_is_integer '));end=next(i+1 for i,line in enumerate(source) if i+1>start and line.startswith('theorem '))
            errors=[int(x) for x in re.findall(r'\.lean:(\d+):\d+: error(?:\([^)]*\))?:',read(work/'Core038.EvaluationDispatch.stdout.txt').decode())];assert any(start<=line<end for line in errors)
        else:
            assert read(work/'roots.json')==read(F/'inputs/evaluation-dispatch-roots071.json')
            assert load(work/'Core038.EvaluationDispatchChecks.command.json')['exit_code']==0
            assert load(work/'Audit.command.json')['exit_code']==1 and row['required_rejection'] in read(work/'Audit.stdout.txt').decode()
    failures=[]
    for suffix in ['red001','red002','red003','red004','dev001','dev002','dev003']:
        run='evaluation-dispatch071-'+suffix;closed(run,{1});failures.append(dict(run=run,semantic_acceptance=False,scope='intended_missing-law_red' if suffix=='red004' else 'setup_or_development_failure'))
    closed('allocation-phase45-red001',{1});closed('allocation-phase45-green001',{0})
    q=load(E/'current-native-quality-019.json');assert len(verify(R,E,q['files_manifest']))==1631
    tasks=read(F/'tasks.md');assert tasks.count(b'- [x]')==15 and tasks.count(b'- [ ]')==37
    return dict(format='core038.actual-dispatch-result071.v1',proofs=positives,controls=controls['controls'],failed_attempts=failures,current_native_inputs=1631,native_runtime_changed=False,original_tasks_complete=15,original_tasks_open=22,convergence_tasks_added=15,total_tasks=52,whole_product_complete=False,
        established='Actual analyzed Rust is_integer source body agrees with independent integerType across the complete existing data-level Type and nominal metadata relation; no desired dispatch outcome premise. All generated source bodies remain untouched.',
        remaining='The explicit immutable logical Arc primitive does not establish native allocation/lifetime/heap or compiler/cfg adequacy. Complete admission/evaluation/P1-P8, coverage comparisons,50/100ms lifecycle and independent release remain required.',
        preservation_note='Early setup controllers red001/red002 have honestly labelled post-termination reconstruction, not an independently captured at-run source hash. The existing failure records remain unchanged; T052 tracks forward source-capture and restoration work.')
def main():
    assert sys.argv[1:] in [[],['check']];result=check();path=guarded(E/'evaluation-dispatch-071.json')
    if sys.argv[1:]:assert load(path)==result
    else:assert not path.exists();path.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({key:result[key] for key in ['current_native_inputs','original_tasks_complete','original_tasks_open','convergence_tasks_added','total_tasks','whole_product_complete']}))
if __name__=='__main__':main()
