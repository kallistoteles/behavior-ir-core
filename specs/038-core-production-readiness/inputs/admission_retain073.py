"""Publish diagnostics/source metadata; full registered IR transports stay private."""
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import sys
import tarfile
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
stage=guarded(P/'admission-retention073001');stage.mkdir(mode=0o700,exist_ok=False)
with guarded(stage/'controller.py').open('xb') as output:
    output.write(read(Path(__file__)));output.flush();os.fsync(output.fileno())
from phase_profile_logic import require_closed
from retention_io068 import sync_retained
load=lambda path:json.loads(read(guarded(path)))
sha=lambda raw:hashlib.sha256(raw).hexdigest()
require_closed(load(F/'evidence/admission073-result001/receipt.json'),load(F/'evidence/admission073-result001-source-after.json'),{0})
entries={};payloads={}
excluded={'parameters.bin','compression_prover_key.bin','core.mir','behavior_core.llbc','link-smoke'}
def add(name,path):
    assert name not in entries and not Path(name).is_absolute() and '..' not in Path(name).parts
    assert not any(part in excluded for part in Path(name).parts)
    path=guarded(path);info=path.lstat();assert stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid()
    raw=read(path);digest=sha(raw);payloads.setdefault(digest,raw)
    entries[name]=dict(path=name,bytes=len(raw),sha256=digest,mode=stat.S_IMODE(info.st_mode))
def tree(prefix,root):
    pending=[guarded(root)]
    while pending:
        directory=pending.pop()
        for item in os.scandir(directory):
            if item.name in excluded:continue
            path=guarded(Path(item.path));info=item.stat(follow_symlinks=False)
            if stat.S_ISDIR(info.st_mode):pending.append(path)
            else:add(prefix+'/'+str(path.relative_to(root)),path)
for path in guarded(F/'inputs').iterdir():
    if path.name in excluded:continue
    if path.suffix in ['.py','.json','.md'] and ('073' in path.name or 'phase46' in path.name or path.name in ['run.py','performance.json']):add('feature/inputs/'+path.name,path)
for relative in ['checkpoint-073.md','tasks.md','readiness.md','contracts/correspondence.md','evidence/admission-acquisition-073.json']:
    add('feature/'+relative,F/relative)
for item in guarded(F/'evidence').iterdir():
    if item.name in excluded or item.name.startswith('admission073-retain'):continue
    if item.name.startswith(('admission073-','allocation-phase46-','performance073-')):
        if item.is_dir():tree('evidence/'+item.name,item)
        else:add('evidence/'+item.name,item)
for name in ['admission073nodup001','admission073methods001','admission073poly001','admission073implicit001']:
    tree('private/typing-extractions/'+name,P/'typing-extractions'/name)
for name in ['inspect001','translate001','shapes001','ordinarytranslate001']:
    tree('private/admission-ir073/'+name,P/'admission-ir073'/name)
for name in ['allocation-phase46-source001','admission073-controller-frame001','admission073-ir-shape-frame001','admission-result073001','performance-freeze073001']:
    tree('private/'+name,P/name)
for relative in ['admission-ir-preservation073001/controller.py','admission-ir-preservation073001/plan.json','admission-ir-preservation073001/preserve-result.json','test-executable-preservation-admission073cache001/controller.py','test-executable-preservation-admission073cache001/plan.json','test-executable-preservation-admission073cache001/result.json']:
    add('private/'+relative,P/relative)
catalog=load(P/'admission-ir073/inspect001/catalog.json')
for row in catalog['source_files']:add('native/'+row['path'],R/row['path'])
quality=load(F/'evidence/current-native-quality-019.json')
add('native-source-manifest.json',F/'evidence'/quality['files_manifest']['path'])
manifest=dict(format='core038.admission-diagnostics-retention073.v1',entries=[entries[key] for key in sorted(entries)],payloads=len(payloads),scope='Complete declared source/diagnostic/command/status/catalog metadata. This public archive excludes the full raw IR payloads and reproduciable host-link-smoke executables; those remain privately preserved. It is not complete Core proof evidence.',private_ir_payloads=load(F/'evidence/admission-acquisition-073.json')['preserved_ir_payloads'],unchanged_native_source_parent='533b7b2329c5746cf0146c3057662fe4427438cf',whole_product_complete=False)
guarded(stage/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
archive=guarded(stage/'diagnostics.tar.xz')
with tarfile.open(archive,'w:xz',preset=8) as tar:
    for digest,raw in sorted(payloads.items()):
        member=tarfile.TarInfo('payloads/'+digest);member.size=len(raw);member.mode=0o600;tar.addfile(member,io.BytesIO(raw))
seen=set()
with tarfile.open(archive,'r|xz') as tar:
    for member in tar:
        assert member.isfile() and member.name.startswith('payloads/');digest=member.name[len('payloads/'):]
        assert digest in payloads and digest not in seen and member.size==len(payloads[digest])
        with tar.extractfile(member) as stream:raw=stream.read(32*1024**2+1)
        assert raw==payloads[digest];seen.add(digest)
assert seen==set(payloads)
sync_retained([archive,stage/'manifest.json',stage/'controller.py'],[stage,stage.parent])
raw=read(archive);assert os.statvfs(F).f_bavail*os.statvfs(F).f_frsize>=4009754624+2*len(raw)+1024**2
public=guarded(F/'evidence/admission-acquisition-073');public.mkdir(mode=0o700,exist_ok=False)
for source in [archive,stage/'manifest.json']:
    with guarded(public/source.name).open('xb') as output:output.write(read(source));output.flush();os.fsync(output.fileno())
result=dict(paths=len(entries),payloads=len(payloads),archive_bytes=len(raw),archive_sha256=sha(raw),full_ir_payloads_public=False,full_ir_payloads_preserved_privately=True,whole_product_complete=False)
guarded(public/'index.json').write_text(json.dumps(result,indent=2)+'\n')
sync_retained([public/name for name in ['diagnostics.tar.xz','manifest.json','index.json']],[public,public.parent])
print(json.dumps(result))
