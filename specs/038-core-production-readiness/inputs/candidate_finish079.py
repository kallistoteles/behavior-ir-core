"""Bind the final candidate to a new source subject; preserve the frozen red probe."""
import hashlib,json,sys
from pathlib import Path
from candidate_probe079 import R,F,E,P,W,frozen
from candidate_probe079 import main as probe_main
from runner import read,guarded,allocation_check
from run import select_allocation
from source_manifest import verify
from endpoint_baseline import command,executable_digest
from retention_io068 import sync_retained

def main():
    allocation_check(select_allocation(F,'phase53'))
    name=sys.argv[1]
    if not name.replace('-','').isalnum():raise ValueError('CandidateFinalRunName')
    frozen()
    sha=lambda raw:hashlib.sha256(raw).hexdigest()
    subject_path=guarded(E/(name+'-subject.json'));subject_raw=read(subject_path)
    native=json.loads(subject_raw)['files_manifest'];verify(R,E,native)
    tools=json.loads(read(F/'inputs/tools.json'))['native']
    before=dict(format='core038.candidate-final-build079.v1',native_manifest=native,outer_subject_sha256=sha(subject_raw),frozen_probe_subject_sha256=sha(read(W/'subject.json')),driver_sha256=sha(read(Path(__file__))),original_probe_controller_sha256=sha(read(F/'inputs/candidate_probe079.py')),tools=tools,whole_product_complete=False)
    for path in [W/'candidate.exe',W/'candidate-build.json',W/'final-build-context.json',W/'final-driver.py']:
        if guarded(path).exists():raise ValueError('CandidateFinalReuse:'+path.name)
    guarded(W/'final-driver.py').write_bytes(read(Path(__file__)))
    guarded(W/'final-build-context.json').write_text(json.dumps(before,indent=2)+'\n')
    sync_retained([W/'final-driver.py',W/'final-build-context.json'],[W])
    command(W,'build-candidate-final',[tools['cargo']['path'],'build','--release','--offline','--locked','-vv'],1200)
    binary=guarded(W/'candidate.exe');digest=executable_digest(P/'target/release/candidate-probe079',binary);binary.chmod(0o700)
    verify(R,E,native);frozen()
    guarded(W/'candidate-build.json').write_text(json.dumps({**before,'binary_sha256':digest,'bytes':binary.stat().st_size},indent=2)+'\n')
    sync_retained([binary,W/'candidate-build.json'],[W])
    for step in ['corpus','unbounded','bounded']:
        sys.argv=[str(F/'inputs/candidate_probe079.py'),step,'candidate'];probe_main()
    verify(R,E,native);frozen()
    print(json.dumps(dict(final_candidate_probe_passed=True,native_manifest=native,whole_product_complete=False)))

if __name__=='__main__':main()
