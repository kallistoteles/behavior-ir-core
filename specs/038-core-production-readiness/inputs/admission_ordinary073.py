"""Translate the exact ordinary-control-flow admission IR using bounded transport.

The producer remains a failed parent. No proof or semantic acceptance follows.
"""
import codecs
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import subprocess
import sys
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
name=sys.argv[1];assert len(sys.argv)==2 and name.isalnum()
work=guarded(P/'admission-ir073'/name);work.mkdir(parents=True,mode=0o700,exist_ok=False)
with guarded(work/'controller.py').open('xb') as output:
    output.write(read(Path(__file__)));output.flush();os.fsync(output.fileno())
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
from source_manifest import verify
from endpoint_baseline import executable_digest
load=lambda path:json.loads(read(guarded(path)))
sha=lambda raw:hashlib.sha256(raw).hexdigest()
registration=load(F/'inputs/admission-ir073-ordinary.json')
path=guarded(P/'typing-extractions/admission073implicit001/behavior_core.llbc')
assert registration['path']==str(path) and registration['max_bytes']==192*1024**2
receipt=load(F/'evidence/admission073-implicit-deallocation001/receipt.json')
after=load(F/'evidence/admission073-implicit-deallocation001-source-after.json')
assert receipt['exit_code']==1 and receipt['stop_reason']=='CacheGrowthLimit'
assert receipt['tree_empty'] and receipt['group_empty'] and not receipt['leftovers_killed'] and after['source_unchanged']
owner=path.parent;subject_raw=read(owner/'subject.json');subject=json.loads(subject_raw)
assert sha(subject_raw)==registration['producer_subject_sha256']
plan=load(F/'inputs/admission-extraction073-implicit-deallocation.json')
assert subject['config']==plan and subject['source_mode']=='production' and subject['projection'] is None
assert read(owner/'controller.py')==read(F/'inputs/admission_extract073.py')
commands=[json.loads(line) for line in read(F/'evidence/admission073-implicit-deallocation001/stdout.txt').decode().splitlines() if line.strip()]
assert len(commands)==1 and commands[0]['label']=='charon' and commands[0]['exit_code']==0 and not commands[0]['timeout']
assert sha(read(owner/'charon.stderr.txt'))==commands[0]['stderr_sha256']
assert commands[0]['argv']==[subject['tools']['charon']['path'],'cargo',*plan['charon_options'],'--start-from','crate::admit::admit_wire','--dest-file',str(path),'--','--package','behavior-core','--lib','--locked','--offline']
quality=load(F/'evidence/current-native-quality-019.json');assert len(verify(R,F/'evidence',quality['files_manifest']))==1631
def header(selected,limit,expected):
    selected=guarded(selected);info=selected.lstat();assert info.st_size==expected['bytes'] and info.st_size<=limit and info.st_uid==os.getuid()
    size=0;digest=hashlib.sha256();prefix=b'';tail=b''
    with selected.open('rb') as stream:
        for block in iter(lambda:stream.read(65536),b''):
            size+=len(block);assert size<=limit;digest.update(block)
            if not prefix:prefix=block
            tail=(tail+block)[-1024:]
    assert size==expected['bytes'] and digest.hexdigest()==expected['sha256']
    text=codecs.getincrementaldecoder('utf-8')().decode(prefix,final=False)
    match=re.search(r'"options"\s*:\s*',text);assert match and '"translated"' in text[:match.start()] and '"files"' not in text[:match.start()]
    options,end=json.JSONDecoder().raw_decode(text,match.end())
    assert re.search(rb'"has_errors"\s*:\s*false\s*}\s*$',tail)
    return options
options=header(path,registration['max_bytes'],registration)
old=load(F/'inputs/admission-ir073.json');baseline=header(Path(old['path']),old['max_bytes'],old)
expected={**baseline,'preset':None,'deallocate_all_locals':False,'no_code_duplication':False,'dest_file':str(path)}
assert options==expected, 'UnexpectedEffectiveAnalysisOptions'
guarded(work/'effective-options.json').write_text(json.dumps(options,indent=2)+'\n')
tools=load(F/'inputs/tools.json');assert subject['tools']==tools['analysis']
tool=tools['analysis']['aeneas'];assert executable_digest(Path(tool['path']))==tool['sha256']
generated=guarded(work/'generated');generated.mkdir()
argv=[tool['path'],*plan['aeneas_options'],'-dest',str(generated),str(path)]
env={**os.environ,**tools['analysis_environment'],'TMPDIR':str(P/'tmp')}
def restrict():resource.setrlimit(resource.RLIMIT_AS,(4*1024**3,4*1024**3))
timeout=False
try:
    child=subprocess.run(argv,cwd=R,env=env,capture_output=True,timeout=180,preexec_fn=restrict);code=child.returncode;stdout=child.stdout;stderr=child.stderr
except subprocess.TimeoutExpired as error:
    timeout=True;code=None;stdout=error.stdout or b'';stderr=error.stderr or b''
for channel,raw in [('stdout',stdout),('stderr',stderr)]:guarded(work/(channel+'.txt')).write_bytes(raw)
result=dict(format='core038.ordinary-admission-aeneas073.v1',argv=argv,exit_code=code,timeout=timeout,ir_registration=registration,tool_sha256=tool['sha256'],effective_options=options,only_effective_changes_from_no_duplication=['preset','deallocate_all_locals','no_code_duplication','dest_file'],stdout_sha256=sha(stdout),stderr_sha256=sha(stderr),translation_succeeded=code==0 and not timeout,producer_parent_still_failed=True,proof_status='not_checked',whole_product_complete=False)
guarded(work/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if code!=0 or timeout:raise SystemExit(1)
