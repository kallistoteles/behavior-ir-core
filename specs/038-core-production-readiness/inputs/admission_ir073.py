"""Bounded second stage for one registered complete actual admission IR.

Generic read() remains32MiB. This one closed, source-bound48MiB registration
is used only for diagnosis/acquisition, never as Core proof acceptance.
"""
import copy
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys

R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
mode,name=sys.argv[1:];assert mode in ['inspect','translate','shape'] and name.isalnum()
work=guarded(P/'admission-ir073'/name);work.mkdir(parents=True,mode=0o700,exist_ok=False)
with guarded(work/'controller.py').open('xb') as output:
    output.write(read(Path(__file__)));output.flush();os.fsync(output.fileno())
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
from phase_profile_logic import require_closed
from source_manifest import verify
from endpoint_baseline import executable_digest

sha=lambda raw:hashlib.sha256(raw).hexdigest()
load=lambda path:json.loads(read(guarded(path)))
registration=load(F/'inputs/admission-ir073.json')
owner=guarded(P/'typing-extractions/admission073poly001')
allowed=owner/'behavior_core.llbc';cap=48*1024**2
require_closed(load(F/'evidence/admission073-polymorphic001/receipt.json'),load(F/'evidence/admission073-polymorphic001-source-after.json'),{1})
producer_raw=read(owner/'subject.json');assert sha(producer_raw)==registration['producer_subject_sha256']
producer=json.loads(producer_raw);plan=load(F/'inputs/admission-extraction073-polymorphic.json')
assert producer['config']==plan and producer['source_mode']=='production' and producer['projection'] is None
assert producer['tools']==load(F/'inputs/tools.json')['analysis']
assert read(owner/'controller.py')==read(F/'inputs/admission_extract073.py')
commands=[json.loads(line) for line in read(F/'evidence/admission073-polymorphic001/stdout.txt').decode().splitlines() if line.strip()]
assert len(commands)==1 and commands[0]['label']=='charon' and commands[0]['exit_code']==0 and not commands[0]['timeout']
assert sha(read(owner/'charon.stderr.txt'))==commands[0]['stderr_sha256']
assert commands[0]['argv']==[producer['tools']['charon']['path'],'cargo',*plan['charon_options'],'--start-from','crate::admit::admit_wire','--dest-file',str(allowed),'--','--package','behavior-core','--lib','--locked','--offline']
assert 'ReceiptLimit' in read(F/'evidence/admission073-polymorphic001/stderr.txt').decode()
quality=load(F/'evidence/current-native-quality-019.json');native=verify(R,F/'evidence',quality['files_manifest'])

def reference(row):
    # Scope is checked before any target metadata access.
    if row.get('path')!=str(allowed):raise ValueError('AdmissionIRScope')
    if row.get('max_bytes')!=cap:raise ValueError('AdmissionIRRegistration')
    if type(row.get('bytes')) is not int or not 0<row['bytes']<=cap:raise ValueError('AdmissionIRSize')
    if len(row.get('sha256',''))!=64:raise ValueError('AdmissionIRRegistration')
    path=guarded(allowed);info=path.lstat()
    if not path.is_file() or info.st_uid!=os.getuid() or info.st_size!=row['bytes']:raise ValueError('AdmissionIRIdentity')
    size=0;digest=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(65536),b''):
            size+=len(block)
            if size>cap:raise ValueError('AdmissionIRSize')
            digest.update(block)
    if size!=row['bytes'] or digest.hexdigest()!=row['sha256']:raise ValueError('AdmissionIRIdentity')
    return path

path=reference(registration)
guarded(work/'registration.json').write_bytes(read(F/'inputs/admission-ir073.json'))
guarded(work/'producer-subject.json').write_bytes(producer_raw)
if mode in ['inspect','shape']:
    resource.setrlimit(resource.RLIMIT_AS,(registration['inspector_address_space_bytes'],registration['inspector_address_space_bytes']))
    controls=[]
    for patch,wanted in [({'path':str(P/'unregistered.llbc')},'AdmissionIRScope'),({'max_bytes':cap+1},'AdmissionIRRegistration'),({'bytes':cap+1},'AdmissionIRSize'),({'sha256':'0'*64},'AdmissionIRIdentity')]:
        candidate={**registration,**patch}
        try:reference(candidate)
        except ValueError as error:
            assert str(error)==wanted;controls.append(dict(patch=patch,rejected=str(error)))
        else:raise AssertionError('AdmissionIRControlSurvived')
    # The sole registered48MiB exception, after complete bounded-stream hashing.
    with path.open('rb') as stream:raw=stream.read(cap+1)
    assert len(raw)==registration['bytes'] and sha(raw)==registration['sha256']
    ir=json.loads(raw);del raw
    assert not ir['has_errors'] and ir['charon_version'].startswith('0.1.315')
    translated=ir['translated'];options=translated['options']
    assert options['start_from']==['crate::admit::admit_wire'] and options['no_code_duplication'] is True
    assert options['monomorphize_mut'] is None and not options['ullbc']
    assert options['include']==options['opaque']==options['exclude']==[]
    assert not options['no_typecheck'] and not options['no_normalize'] and not options['skip_borrowck']
    source_files=[]
    native_names={row['path'] for row in native}
    for item in translated['files']:
        if not item or item['crate_name']!='behavior_core' or item['contents'] is None:continue
        relative=item['name'].get('Local')
        assert relative in native_names
        content=item['contents'].encode();assert content==read(R/relative)
        source_files.append(dict(path=relative,bytes=len(content),sha256=sha(content),file_id=item['id']))
    functions=[];roots=[];body_counts={};local_counts={};examples=[]
    for fn in translated['fun_decls']:
        if fn is None:continue
        meta=fn['item_meta'];body=fn['body']
        kind=next(iter(body)) if isinstance(body,dict) else str(body)
        body_counts[kind]=body_counts.get(kind,0)+1
        if meta['is_local']:local_counts[kind]=local_counts.get(kind,0)+1
        row=dict(id=fn['def_id'],name=meta['name'],local=meta['is_local'],started_from=meta['started_from'],opacity=meta['opacity'],body_kind=kind,source_text_present=bool(meta['source_text']),has_errors=meta['has_errors'])
        functions.append(row)
        if meta['started_from']:
            assert meta['is_local'] and meta['name'][-1].get('Ident',[None])[0]=='admit_wire'
            assert isinstance(body,dict) and 'Structured' in body
            assert meta['source_text'] in read(R/'crates/behavior-core/src/admit/mod.rs').decode()
            roots.append(dict(**row,source_text=meta['source_text'],body_sha256=sha(json.dumps(body,sort_keys=True,separators=(',',':')).encode())))
    assert len(roots)==1
    if mode=='shape':
        shapes=[]
        for fn in translated['fun_decls']:
            if fn is None or not isinstance(fn['body'],dict) or 'Structured' not in fn['body']:continue
            body=fn['body'];pending=[body];loops=0;breaks={};switches=0;statements=0
            while pending:
                value=pending.pop()
                if isinstance(value,list):pending.extend(value)
                elif isinstance(value,dict):
                    if 'Loop' in value:loops+=1
                    if 'Break' in value:
                        key=json.dumps(value['Break'],sort_keys=True);breaks[key]=breaks.get(key,0)+1
                    if 'Switch' in value:switches+=1
                    if 'statements' in value and isinstance(value['statements'],list):statements+=len(value['statements'])
                    pending.extend(value.values())
            meta=fn['item_meta'];source=meta.get('source_text') or ''
            shapes.append(dict(id=fn['def_id'],name=meta['name'],local=meta['is_local'],source_header=source.splitlines()[0] if source else None,span=meta['span'],encoded_body_bytes=len(json.dumps(body,separators=(',',':')).encode()),loops=loops,breaks=breaks,switches=switches,statements=statements))
        shapes.sort(key=lambda row:(-row['encoded_body_bytes'],row['id']))
        guarded(work/'shapes.json').write_text(json.dumps(shapes,indent=2)+'\n')
        summary=[]
        for row in shapes[:20]:
            pretty='::'.join(element['Ident'][0] if 'Ident' in element else 'impl' for element in row['name'])
            summary.append({**{key:row[key] for key in ['id','source_header','encoded_body_bytes','loops','breaks','switches','statements']},'name':pretty})
        print(json.dumps(dict(largest_actual_bodies=summary)))
    counts={key:sum(item is not None for item in translated[key]) for key in ['type_decls','fun_decls','global_decls','trait_decls','trait_impls']}
    result=dict(format='core038.complete-admission-ir073.v1',ir_registration=registration,counts=counts,body_counts=body_counts,local_body_counts=local_counts,source_files=source_files,functions=functions,roots=roots,controls=controls,source_typecheck_enabled=True,producer_parent_still_failed=True,scope='Complete actual configured admission graph acquisition and source-file consistency, not a proof of native semantics, dependency refinement or production readiness.',whole_product_complete=False)
    guarded(work/'catalog.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({key:result[key] for key in ['counts','body_counts','local_body_counts','source_typecheck_enabled','whole_product_complete']}))
else:
    require_closed(load(F/'evidence/admission073-inspect001/receipt.json'),load(F/'evidence/admission073-inspect001-source-after.json'),{0})
    inspection=load(P/'admission-ir073/inspect001/catalog.json');assert inspection['ir_registration']==registration
    tools=load(F/'inputs/tools.json');tool=tools['analysis']['aeneas']
    assert executable_digest(Path(tool['path']))==tool['sha256']
    generated=guarded(work/'generated');generated.mkdir()
    argv=[tool['path'],*plan['aeneas_options'],'-dest',str(generated),str(path)]
    env={**os.environ,**tools['analysis_environment'],'TMPDIR':str(P/'tmp'),'RUST_BACKTRACE':'1'}
    def restrict():resource.setrlimit(resource.RLIMIT_AS,(registration['aeneas_address_space_bytes'],registration['aeneas_address_space_bytes']))
    timeout=False
    try:
        child=subprocess.run(argv,cwd=R,env=env,capture_output=True,timeout=180,preexec_fn=restrict);code=child.returncode;stdout=child.stdout;stderr=child.stderr
    except subprocess.TimeoutExpired as error:
        timeout=True;code=None;stdout=error.stdout or b'';stderr=error.stderr or b''
    for channel,raw in [('stdout',stdout),('stderr',stderr)]:guarded(work/(channel+'.txt')).write_bytes(raw)
    result=dict(format='core038.complete-admission-aeneas073.v1',argv=argv,exit_code=code,timeout=timeout,ir_registration=registration,tool_sha256=tool['sha256'],stdout_sha256=sha(stdout),stderr_sha256=sha(stderr),translation_succeeded=code==0 and not timeout,proof_status='not_checked',whole_product_complete=False)
    guarded(work/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
    if code!=0 or timeout:raise SystemExit(1)
