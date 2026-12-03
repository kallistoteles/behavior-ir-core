"""Revalidate complete admission acquisition and retain every failed parent."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import sys
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
mode=sys.argv[1];assert len(sys.argv)==2 and mode in ['write','check']
work=guarded(P/'admission-result073001')
if mode=='write':
    work.mkdir(mode=0o700,exist_ok=False)
    with guarded(work/'controller.py').open('xb') as output:
        output.write(read(Path(__file__)));output.flush();os.fsync(output.fileno())
else:assert read(work/'controller.py')==read(Path(__file__))
from phase_profile_logic import require_closed
from source_manifest import verify
sha=lambda raw:hashlib.sha256(raw).hexdigest()
load=lambda path:json.loads(read(guarded(path)))
quality=load(F/'evidence/current-native-quality-019.json');assert len(verify(R,F/'evidence',quality['files_manifest']))==1631
cases=[('allocation-phase46-green001',0),('admission073-nodup001',1),('admission073-default-methods001',1),('admission073-polymorphic001',1),('admission073-inspect001',0),('admission073-translate001',1),('admission073-shapes001',0),('admission073-implicit-deallocation001',1),('admission073-ordinary-translate001',1)]
closures=[]
for run,code in cases:
    receipt_raw=read(F/'evidence'/run/'receipt.json');after_raw=read(F/'evidence'/(run+'-source-after.json'));subject_raw=read(F/'evidence'/(run+'-subject.json'))
    receipt,after,subject=map(json.loads,[receipt_raw,after_raw,subject_raw])
    if run=='admission073-implicit-deallocation001':
        assert receipt['exit_code']==1 and receipt['stop_reason']=='CacheGrowthLimit' and not receipt['leftovers_killed']
        assert receipt['tree_empty'] and receipt['group_empty'] and after['source_unchanged']
    else:require_closed(receipt,after,{code})
    ref=receipt['source_subject_ref'];assert (len(subject_raw),sha(subject_raw))==(ref['bytes'],ref['sha256'])
    assert subject['files_manifest']==quality['files_manifest']
    for channel in ['stdout','stderr']:assert sha(read(F/'evidence'/run/(channel+'.txt')))==receipt[channel+'_sha256']
    closures.append(dict(run=run,exit_code=receipt['exit_code'],stop_reason=receipt['stop_reason'],leftovers_killed=receipt['leftovers_killed'],receipt_sha256=sha(receipt_raw),source_after_sha256=sha(after_raw),subject_sha256=sha(subject_raw)))
bootstrap=load(F/'evidence/allocation-phase46-bootstrap-red001.json')
assert bootstrap['previous_phase_expired'] and not bootstrap['supervised_heavy_work'] and bootstrap['exit_code']==1
frame=load(F/'evidence/allocation-phase46-source001.json');before=read(P/'allocation-phase46-source001/before.py');after=read(P/'allocation-phase46-source001/after.py')
assert (sha(before),sha(after))==(frame['before_sha256'],frame['after_sha256'])
inverse=after.decode()
for patch in reversed(frame['patches']):assert inverse.count(patch['after'])==1;inverse=inverse.replace(patch['after'],patch['before'],1)
assert inverse.encode()==before and after==read(F/'inputs/run.py')
assert 'Ran 6 tests' in read(F/'evidence/allocation-phase46-green001/stderr.txt').decode()
for name in ['admission073nodup001','admission073methods001']:
    root=P/'typing-extractions'/name
    result=load(root/'result.json');assert not result['charon_succeeded'] and not result['aeneas_succeeded']
    assert 'used `substitute` on an item coming from a trait' in read(root/'charon.stderr.txt').decode()
trace=read(P/'typing-extractions/admission073methods001/charon.stderr.txt').decode()
assert 'partial_monomorphization::MutabilityShapeBuilder' in trace and 'PartialMonomorphizer' in trace
catalog=load(P/'admission-ir073/inspect001/catalog.json')
assert catalog['counts']==dict(type_decls=350,fun_decls=1234,global_decls=694,trait_decls=101,trait_impls=748)
assert catalog['local_body_counts']=={'Structured':678} and catalog['body_counts']=={'Opaque':548,'Structured':683,'Intrinsic':3}
assert len(catalog['source_files'])==18 and len(catalog['controls'])==4 and len(catalog['roots'])==1
for row in catalog['source_files']:
    raw=read(R/row['path']);assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
assert not catalog['whole_product_complete'] and catalog['source_typecheck_enabled']
shapes=load(P/'admission-ir073/shapes001/shapes.json')
assert shapes[0]['encoded_body_bytes']==4253097 and shapes[0]['statements']==30577
assert shapes[1]['encoded_body_bytes']==3319206 and shapes[1]['statements']==25715
first=load(P/'admission-ir073/translate001/result.json');second=load(P/'admission-ir073/ordinarytranslate001/result.json')
assert first['exit_code']==2 and not first['timeout'] and not first['translation_succeeded']
assert 'Breaks to outer loops are not supported yet' in read(P/'admission-ir073/translate001/stdout.txt').decode()
assert second['exit_code']==1 and not second['timeout'] and not second['translation_succeeded']
assert 'without the `--preset=aeneas` option' in read(P/'admission-ir073/ordinarytranslate001/stdout.txt').decode()
preservation=load(P/'admission-ir-preservation073001/plan.json');preserved=[]
for row in preservation['rows']:
    registration=row['registration'];encoded=guarded(Path(row['gzip_path']))
    assert (encoded.stat().st_size,sha(read(encoded)))==(row['gzip_bytes'],row['gzip_sha256'])
    size=0;digest=hashlib.sha256()
    with gzip.open(encoded,'rb') as stream:
        for block in iter(lambda:stream.read(65536),b''):
            size+=len(block);assert size<=registration['max_bytes'];digest.update(block)
    assert (size,digest.hexdigest())==(registration['bytes'],registration['sha256'])
    preserved.append(dict(raw_path=registration['path'],raw_bytes=size,raw_sha256=digest.hexdigest(),gzip_path=str(encoded),gzip_bytes=row['gzip_bytes'],gzip_sha256=row['gzip_sha256']))
assert sum(row['raw_bytes'] for row in preserved)==229721123 and sum(row['gzip_bytes'] for row in preserved)==18776399
for label,producer in [('polymorphic001','admission073poly001'),('implicit-deallocation001','admission073implicit001')]:
    run='admission073-'+label;commands=[json.loads(line) for line in read(F/'evidence'/run/'stdout.txt').decode().splitlines() if line.strip()]
    assert len(commands)==1 and commands[0]['label']=='charon' and commands[0]['exit_code']==0 and not commands[0]['timeout']
    subject=load(P/'typing-extractions'/producer/'subject.json');assert subject['source_mode']=='production' and subject['projection'] is None
    assert subject['config']['roots']==['crate::admit::admit_wire']
    assert sha(read(P/'typing-extractions'/producer/'charon.stderr.txt'))==commands[0]['stderr_sha256']
value=dict(format='core038.complete-admission-acquisition073.v1',closures=closures,native_inputs_rechecked=1631,native_source_manifest=quality['files_manifest'],phase_bootstrap=bootstrap,complete_configured_graph=dict(counts=catalog['counts'],body_counts=catalog['body_counts'],local_body_counts=catalog['local_body_counts'],source_files=catalog['source_files'],artifact_controls=catalog['controls']),structured_output_bytes=41917859,ordinary_output_bytes=187803264,preserved_ir_payloads=preserved,ir_payload_publication='Complete full IR gzip payloads are privately preserved; public diagnostics must not be described as containing these raw payloads unless explicitly included.',aeneas_results=[dict(exit_code=first['exit_code'],reason='outer-loop breaks unsupported'),dict(exit_code=second['exit_code'],reason='named Aeneas preset required')],largest_body_shapes=[{key:row[key] for key in ['id','source_header','encoded_body_bytes','statements','loops','breaks']} for row in shapes[:3]],implementation_changes='Research source-acquisition/inspection/preservation only; no native runtime change.',new_core_proof_roots=0,whole_p1_status='open',whole_product_complete=False,controller_sha256=sha(read(Path(__file__))))
target=guarded(F/'evidence/admission-acquisition-073.json')
if mode=='write':assert not target.exists();target.write_text(json.dumps(value,indent=2)+'\n')
else:assert load(target)==value
print(json.dumps(dict(local_structured_functions=678,configured_functions=1234,source_files=18,preserved_raw_bytes=229721123,new_core_proof_roots=0,whole_product_complete=False)))
