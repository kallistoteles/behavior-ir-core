"""Capture the exact supervisor/hook sources before failure-prone Native setup."""
import hashlib,json,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from retention_io068 import sync_retained

def capture(launcher,argv):
    args=list(argv[1:])
    while args and args[0].startswith('--'):args.pop(0)
    if not args or not args[0].replace('-','').isalnum():raise ValueError('SupervisorSourceRunName')
    name=args[0];launcher=Path(launcher).absolute();assert launcher.parent==F/'inputs'
    paths=[launcher,F/'inputs/run.py',Path(__file__),F/'inputs/guarded_process079.py',F/'inputs/guarded_storage078.py',R/'experiments/kernel037/runner.py',R/'experiments/transition-study036/recorder.py']
    root=guarded(E/(name+'-supervisor-source-before'));root.mkdir(mode=0o700);files=[]
    for i,source in enumerate(paths):
        raw=read(source);target=guarded(root/(str(i)+'-'+source.name))
        with target.open('xb') as stream:stream.write(raw)
        files.append(dict(path=str(source.relative_to(R)),copy=target.name,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
    index=dict(format='core038.supervisor-source-before079.v1',run=name,argv=list(argv),files=files,scope='Actual source captured before Native tool hashing, source collection and supervisor setup. Hooks retain existing resource accounting and all nonreserved process fields; the unrelated reserved PID is excluded before metadata access.',whole_product_complete=False)
    raw=(json.dumps(index,indent=2)+'\n').encode();target=guarded(root/'index.json');target.write_bytes(raw)
    sync_retained([target,*[root/r['copy'] for r in files]],[root,E])
    return dict(root_id='work',path=str(target.relative_to(E)),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def verify_capture(name,reference):
    expected=name+'-supervisor-source-before/index.json'
    if (set(reference)!={'root_id','path','bytes','sha256'} or reference['root_id']!='work' or reference['path']!=expected or type(reference['bytes']) is not int):raise ValueError('SupervisorSourceFrameRef')
    root=guarded(E/(name+'-supervisor-source-before'));raw=read(root/'index.json')
    if len(raw)!=reference['bytes'] or hashlib.sha256(raw).hexdigest()!=reference['sha256']:raise ValueError('SupervisorSourceFrameIdentity')
    value=json.loads(raw)
    if value['format']!='core038.supervisor-source-before079.v1' or value['run']!=name or len(value['files'])!=7:raise ValueError('SupervisorSourceFrameShape')
    launchers=[str((F/'inputs'/n).relative_to(R)) for n in ['run_guarded079.py','run_guarded_qa079b.py']]
    paths=[value['files'][0]['path'],str((F/'inputs/run.py').relative_to(R)),str(Path(__file__).relative_to(R)),str((F/'inputs/guarded_process079.py').relative_to(R)),str((F/'inputs/guarded_storage078.py').relative_to(R)),'experiments/kernel037/runner.py','experiments/transition-study036/recorder.py']
    if paths[0] not in launchers:raise ValueError('SupervisorSourceLauncher')
    for i,(row,path) in enumerate(zip(value['files'],paths)):
        if set(row)!={'path','copy','bytes','sha256'} or row['path']!=path or row['copy']!=str(i)+'-'+Path(path).name or type(row['bytes']) is not int:raise ValueError('SupervisorSourceFile')
        # Only the exact seven allowed source/copy paths reach filesystem access.
        for source in [R/path,root/row['copy']]:
            data=read(source)
            if (len(data),hashlib.sha256(data).hexdigest())!=(row['bytes'],row['sha256']):raise ValueError('SupervisorSourceFileIdentity')
    return value
