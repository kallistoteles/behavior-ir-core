"""Exact owned derivation of the099 acquisition with strict106 additions."""
import ast
import hashlib
import json
import sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');I=R/'specs/038-core-production-readiness/inputs'
sys.path[:0]=[str(R/'experiments/kernel037'),str(I)]
from runner import read,guarded
from retention_io068 import sync_retained
H=lambda b:hashlib.sha256(b).hexdigest()

def derive(base_name,destination,frames):
    base=read(I/base_name);candidate=base
    rows=[]
    for before,after,count in frames:
        a,b=before.encode(),after.encode()
        assert candidate.count(a)==count,(before,candidate.count(a),count)
        candidate=candidate.replace(a,b)
        rows.append(dict(before=before,after=after,occurrences=count))
    undone=candidate
    for row in reversed(rows):
        a,b=row['before'].encode(),row['after'].encode()
        assert undone.count(b)==row['occurrences']
        undone=undone.replace(b,a)
    assert undone==base
    ast.parse(candidate)
    path=guarded(I/destination)
    if path.exists():assert read(path)==candidate
    else:path.write_bytes(candidate)
    return dict(base=base_name,base_sha256=H(base),candidate_sha256=H(candidate),
                patches=rows,inverse_equals_base=True)

inspector=derive('ascii_extract_inspect099.py','helper106_inspect.py',[
 ("work!=P/'typing-extractions/ascii099leaf001'","work!=P/'typing-extractions/nativehelper106001'",1),
 ("    assert options['include'] == options['opaque'] == options['exclude'] == []\n",
  "    expected = json.loads(read(work/'helper106-expectations.json'))\n    assert options['include'] == ['core::str','core::num']\n    assert options['opaque'] == options['exclude'] == []\n    assert config['charon_options'] == expected['charon_options']\n    assert config['roots'] == expected['roots']\n    from native_library104_inspect import required_bodies\n    concrete_str = required_bodies(ir, expected['required_core_str_methods'])\n",1),
 ("            assert meta['source_text'] in owner\n","            assert meta['source_text'] in owner\n            assert meta['source_text'] == expected['helper_source_text'][root_name]\n",1),
 ("result = dict(retained_Pattern_traits=retained_patterns,","result = dict(concrete_str_bodies=concrete_str, frozen_expectations_sha256=sha(read(work/'helper106-expectations.json')), retained_Pattern_traits=retained_patterns,",1),
 ('core038.actual-ascii-leaf-ir099.v1','core038.actual-helper-str-ir106.v1',1)])
controller=derive('ascii_extract099.py','helper106_extract.py',[
 ("W=P/'typing-extractions/ascii099leaf001'","W=P/'typing-extractions/nativehelper106001'",1),
 ("NAMES=['ascii_extract099.py','ascii_extract_inspect099.py',","NAMES=['helper106_extract.py','helper106_inspect.py','helper106_derive.py','helper106-expectations.json','helper106-extract-derivation.json','native_library104_inspect.py',",1),
 ("select_allocation(F,'phase72')","select_allocation(F,'phase78')",1),
 ("select_profile(F,'core-work10g5-data3808')","select_profile(F,'core-work10g75-data3792')",1),
 ('cache_growth=112*1024**2','cache_growth=128*1024**2',1),
 ("['ascii099-native001','irnamed084-native001']","['ascii099-native001','irnamed084-native001','helper106-red001']",1),
 ("  quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])\n",
  "  expected=json.loads(read(W/'helper106-expectations.json'))\n  assert expected['source_mode']=='isolated_candidate_not_production'\n  assert expected['candidate_subject_sha256']==native_plan['candidate_subject_sha256']\n  assert expected['roots']==ROOTS\n  red_receipt=json.loads(read(E/'helper106-red001/receipt.json'))\n  red_stdout=read(E/'helper106-red001/stdout.txt');red_result=read(P/'helper106-red001/result.json')\n  assert sha(red_stdout)==red_receipt['stdout_sha256'] and json.loads(red_stdout)==json.loads(red_result)\n  assert json.loads(red_result)['status']=='actual099_helper_IR_rejects_missing_concrete_str_bodies'\n  assert json.loads(red_result)['failures']==['Native104MissingStructured:as_bytes','Native104MissingStructured:is_char_boundary']\n  quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])\n",1),
 ("options=['--preset','aeneas','--sysroot','default','--error-on-warnings','--mir','promoted']",
  "options=['--preset','aeneas','--sysroot','default','--error-on-warnings','--mir','promoted','--include','core::str','--include','core::num']\n  assert options==expected['charon_options']",1),
 ("  guarded(W/'plan.json').write_text",
  "  plan['native_producer_refs'] += [checked_file(E/'helper106-red001/receipt.json'),checked_file(E/'helper106-red001-source-after.json'),checked_file(P/'helper106-red001/result.json'),checked_file(E/'helper106-red001/stdout.txt')]\n  guarded(W/'plan.json').write_text",1),
 ('ascii-extract099-binding001.json','helper106-extract-binding001.json',2),
 ("str(F/'inputs/ascii_extract_inspect099.py')","str(F/'inputs/helper106_inspect.py')",1),
 ('core038.actual-ascii-leaf099-plan.v1','core038.actual-helper-str106-plan.v1',1),
 ('core038.actual-ascii-leaf099-subject.v1','core038.actual-helper-str106-subject.v1',1),
 ('core038.actual-ascii-leaf099-result.v1','core038.actual-helper-str106-result.v1',1)])
data=dict(inspector=inspector,controller=controller,
    scope='Fresh extraction of unchanged isolated099 candidate roots with added concrete stdlib transparency. Full-source/native controls remain; no actual IR editing, new opacity, skipped checks or production acceptance.',
    whole_orchestration_qualification='incomplete',whole_product_complete=False)
p=guarded(I/'helper106-extract-derivation.json')
if p.exists():assert json.loads(read(p))==data
else:p.write_text(json.dumps(data,indent=2)+'\n')
sync_retained([I/'helper106_inspect.py',I/'helper106_extract.py',I/'helper106_derive.py',p],[I])
print('106 acquisition and inspector parse; exact inverse retains099 checks')
