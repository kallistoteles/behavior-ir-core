"""Independent sequential archive/source/receipt revalidation before publication."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
work=guarded(P/'admission-final072001');work.mkdir(mode=0o700,exist_ok=False)
with guarded(work/'controller.py').open('xb') as output:
    output.write(read(Path(__file__)));output.flush();os.fsync(output.fileno())
from phase_profile_logic import require_closed
from source_manifest import verify
load=lambda path:json.loads(read(guarded(path)))
sha=lambda raw:hashlib.sha256(raw).hexdigest()
require_closed(load(F/'evidence/admission072-retain002/receipt.json'),load(F/'evidence/admission072-retain002-source-after.json'),{0})
require_closed(load(F/'evidence/admission072-retain001/receipt.json'),load(F/'evidence/admission072-retain001-source-after.json'),{1})
child=subprocess.run([sys.executable,'-B',str(F/'inputs/admission_result072.py'),'check'],cwd=R,capture_output=True,timeout=60)
assert child.returncode==0,child.stderr.decode()
quality=load(F/'evidence/current-native-quality-019.json');native=verify(R,F/'evidence',quality['files_manifest'])
public=guarded(F/'evidence/admission-feasibility-072');index=load(public/'index.json');manifest=load(public/'manifest.json')
raw=read(public/'inputs.tar.xz');assert (len(raw),sha(raw))==(index['archive_bytes'],index['archive_sha256'])
assert raw==read(P/'admission-retention072002/inputs.tar.xz')
expected={row['sha256']:row['bytes'] for row in manifest['entries']};seen=set()
with tarfile.open(public/'inputs.tar.xz','r|xz') as archive:
    for member in archive:
        assert member.isfile() and member.name.startswith('payloads/')
        checksum=member.name[len('payloads/'):]
        assert checksum in expected and checksum not in seen and member.size==expected[checksum]
        with archive.extractfile(member) as stream:payload=stream.read(32*1024**2+1)
        assert (len(payload),sha(payload))==(expected[checksum],checksum);seen.add(checksum)
assert seen==set(expected) and len(seen)==manifest['payloads']
rows={row['path']:row for row in manifest['entries']}
assert not any(path.startswith('evidence/admission072-retain002/') for path in rows)
for row in native:
    assert rows['native/'+row['path']]['sha256']==row['sha256']
result=dict(format='core038.admission-final072.v1',archive=index,native_inputs_rechecked=len(native),
    all_payloads_independently_rechecked=True,sequential_archive_validation=True,
    failed_retention001_preserved=True,retention002_closed=True,
    current_result_rederived=True,whole_product_complete=False)
guarded(F/'evidence/admission-final-072.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
