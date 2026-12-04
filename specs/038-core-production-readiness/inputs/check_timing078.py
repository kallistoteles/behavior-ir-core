"""Reconstruct and check diagnostic evidence using only public repository artifacts."""
import hashlib,json,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read
from check_feedback077 import load_package,validate as validate_baseline
from phase_profile_logic import check_inverse_frame,require_closed,expected_variant_inputs
sha=lambda raw:hashlib.sha256(raw).hexdigest()


def compare_inventory(expected,actual):
    if len(expected)!=22 or set(actual)!=set(expected):raise ValueError('CompleteProductInventory')
    if any(actual[name]!=raw for name,raw in expected.items()):raise ValueError('CompleteProductBytes')


def validate(files):
    value=lambda name:json.loads(files[name])
    report=value('source/actual-timing-078.json');subject=value('work/subject.json')
    frame=files['work/frame.json'];assert sha(frame)==subject['frame_sha256']==report['source_frame_sha256']
    frame=json.loads(frame);old={r['path']:files['native-before/'+r['path']] for r in frame['files']};new={r['path']:files['native-after/'+r['path']] for r in frame['files']}
    suffix=b'\n'+files['controllers/phase_profile_probe.rs'].replace(b'Core038',b'Core078').replace(b'core038',b'core078').replace(b'CORE038_TRACE',b'CORE078_TRACE')
    check_inverse_frame(old,new,frame['patches'],'crates/behavior-core/src/canonical.rs',suffix)
    quality=value('source/current-native-quality-021.json');ref=quality['files_manifest'];raw=files['source/'+ref['path']]
    assert (len(raw),sha(raw))==(ref['bytes'],ref['sha256']) and report['source']==subject['native_manifest']==ref
    native=json.loads(raw);assert len(native)==1631 and subject['private_native_inputs']==expected_variant_inputs(native,frame['files'])
    native={row['path']:row for row in native}
    for row in frame['files']:
        assert (len(old[row['path']]),sha(old[row['path']]))==(native[row['path']]['bytes'],native[row['path']]['sha256'])
        assert (len(new[row['path']]),sha(new[row['path']]))==(row['after']['bytes'],row['after']['sha256'])
    embedded=value('work/embedded-subject.json');assert len(embedded['extra_model_inputs'])==15
    for row in subject['private_model_inputs']+embedded['extra_model_inputs']:
        raw=files['models/'+row['path']];assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
        if 'git_blob' in row:assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['git_blob']
    baseline,index=load_package(E/'commit-diagnosis-077');assert validate_baseline(baseline)['cross_trace_files']==22 and index['archive_sha256']==report['baseline_archive_sha256']
    expected={name.removeprefix('roots/baseline256/'):raw for name,raw in baseline.items() if name.startswith('roots/baseline256/') and Path(name).name not in ['result.json','restart-result.json']}
    actual={name.removeprefix('root/'):raw for name,raw in files.items() if name.startswith('root/') and Path(name).name not in ['result.json','restart-result.json']}
    compare_inventory(expected,actual)
    assert report['files']==[dict(path=name,bytes=len(raw),sha256=sha(raw)) for name,raw in sorted(actual.items())]
    assert report['result']==value('work/result.json') and report['result']['native_result']==value('root/result.json')
    assert report['restart']==value('root/restart-result.json') and report['restart']['exact_original_response'] is True and report['restart']['no_append'] is True
    for name,code in {'latency078-profile-prepare001':1,'latency078-profile-prepare002':0,'latency078-profile-build001':1,'latency078-embedded-prepare001':0,'latency078-profile-build002':0,'latency078-profile-run001':0,'latency078-profile-finish001':0}.items():
        require_closed(value('runs/'+name+'/receipt.json'),value('runs/'+name+'-source-after.json'),{code})
    assert report['whole_product_complete'] is False
    return dict(format='core038.public-timing-validation078.v1',complete_products=22,original_pairs=2,restarts=1,failed_native_attempts_retained=2,embedded_model_inputs=15,full_inverse_rechecked=True,public_only_reconstruction=True,whole_product_complete=False)


if __name__=='__main__':
    files,index=load_package(E/'complete-timing-078');result=validate(files)
    controls=[]
    for kind in ['missing-product','changed-frame','boolean-exit']:
        altered=dict(files)
        if kind=='missing-product':altered.pop('root/observations/actual-0000.json.gz')
        elif kind=='changed-frame':
            key=next(name for name in altered if name.startswith('native-after/'));altered[key]=b'changed'+altered[key]
        else:
            key='runs/latency078-profile-build002/receipt.json';value=json.loads(altered[key]);value['exit_code']=False;altered[key]=json.dumps(value).encode()
        try:validate(altered)
        except (AssertionError,ValueError,KeyError):controls.append(kind)
        else:raise AssertionError('AcceptedControl:'+kind)
    result['controls_rejected']=controls
    (E/'public-timing-validation-078.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
