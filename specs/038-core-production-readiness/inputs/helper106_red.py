"""Observe the actual099 candidate helper IR's missing concrete str bodies.

This is a body-acquisition diagnostic, not native or Core proof admission.
"""
import hashlib
import io
import json
import sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033')
F=R/'specs/038-core-production-readiness'
I=F/'inputs'
E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039')
OLD=P/'typing-extractions/ascii099leaf001'
W=P/'helper106-red001'
sys.path[:0]=[str(R/'experiments/kernel037'),str(I)]
from runner import read,guarded
from phase_profile_logic import require_closed
from ir_stream084 import decompress_ir,checked_reference
from native_library104_inspect import required_bodies
from admission_native081 import checked_file
from admission_batch082 import run_guarded
from retention_io068 import sync_retained
H=lambda b:hashlib.sha256(b).hexdigest()
NAMES=['helper106_red.py','helper106-expectations.json','native_library104_inspect.py',
       'ir_stream084.py','admission_native081.py','admission_batch082.py','retention_io068.py']

def authority():
    n='ascii099-leaf-extract001'
    rr=read(E/n/'receipt.json');aa=read(E/(n+'-source-after.json'))
    require_closed(json.loads(rr),json.loads(aa),{0})
    out=read(E/n/'stdout.txt');result=read(OLD/'result.json')
    assert H(out)==json.loads(rr)['stdout_sha256'] and json.loads(out)==json.loads(result)
    reference=json.loads(read(OLD/'artifact.json'));checked_reference(reference)
    assert reference['raw_sha256']=='fbae344d2d97debe1d700727184bc8a44b3a26ca47ad9caf98533faf9d5c26ac'
    assert reference['raw_bytes']==509739
    assert checked_file(OLD/'behavior_core.llbc.gz')==json.loads(result)['artifact']
    return reference,dict(receipt_sha256=H(rr),after_sha256=H(aa),result_sha256=H(result))

def main():
    assert sys.argv[1:] in [['prepare'],['run']]
    binding=I/'helper106-red001-binding.json'
    if sys.argv[1]=='prepare':
        assert not guarded(P/'active-tree.json').exists()
        guarded(W).mkdir(mode=0o700)
        for n in NAMES:guarded(W/n).write_bytes(read(I/n))
        plan=dict(source_hashes={n:H(read(W/n))for n in NAMES},authority=authority()[1],
            scope='Actual099 isolated candidate helper IR only; missing stdlib body diagnostic. Not production source or Native/Core acceptance.',whole_product_complete=False)
        guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
        guarded(binding).write_text(json.dumps(dict(plan_sha256=H(read(W/'plan.json'))))+'\n')
        sync_retained([*[W/n for n in NAMES],W/'plan.json',binding],[W,I]);print('Prepared actual helper-body RED');return
    plan=json.loads(read(W/'plan.json'))
    def sources():
        assert H(read(W/'plan.json'))==json.loads(read(binding))['plan_sha256']
        for n,h in plan['source_hashes'].items():assert H(read(I/n))==H(read(W/n))==h
        assert authority()[1]==plan['authority']
    def action():
        reference,_=authority();buffer=io.BytesIO()
        with guarded(OLD/'behavior_core.llbc.gz').open('rb')as encoded:
            decompress_ir(encoded,buffer,reference)
        ir=json.loads(buffer.getvalue());buffer.close()
        expected=json.loads(read(W/'helper106-expectations.json'))
        failures=[]
        for name in expected['required_core_str_methods']:
            try:required_bodies(ir,[name])
            except ValueError as failure:
                assert str(failure)=='Native104MissingStructured:'+name
                failures.append(str(failure))
            else:raise ValueError('OldHelperAlreadyHasRequiredBody')
        assert len(failures)==2
        result=dict(status='actual099_helper_IR_rejects_missing_concrete_str_bodies',
            failures=failures,authority=plan['authority'],scope=plan['scope'],whole_product_complete=False)
        guarded(W/'result.json').write_text(json.dumps(result,indent=2)+'\n')
        sync_retained([W/'result.json'],[W]);print(json.dumps(result))
    run_guarded(sources,action)

if __name__=='__main__':main()
