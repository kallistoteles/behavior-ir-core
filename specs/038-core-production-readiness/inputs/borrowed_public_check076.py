"""Independent public-only payload, original-product and timing checks."""
import gzip
import hashlib
import io
import json
import math
from pathlib import Path
import re
import sys
import tarfile

R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from source_manifest import verify
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def validate_public_package(root,result):
    root=guarded(root)
    index=json.loads(read(root/'index.json'))
    compressed=read(root/'manifest.json.gz');assert sha(compressed)==index['manifest_gzip_sha256']
    with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as stream:raw=stream.read(32*1024**2+1)
    assert len(raw)<=32*1024**2
    manifest=json.loads(raw)
    assert result['format']=='core038.complete-original-endpoint.v1' and not result['whole_product_complete']
    assert result['complete_workload_harness'] is False
    archive=read(root/'inputs.tar.xz');assert (len(archive),sha(archive))==(index['archive_bytes'],index['archive_sha256'])
    assert (index['archive_bytes'],index['archive_sha256'])==(manifest['archive_bytes'],manifest['archive_sha256'])
    files={row['name']:row for row in manifest['files']};assert len(files)==len(manifest['files'])==index['files']
    members={row['payload']:row for row in manifest['members']};assert len(members)==len(manifest['members'])==index['members']
    aliases={}
    for row in files.values():
        assert row['payload'] in members and row['encoding'] in ['raw','gzip-level1-mtime0']
        assert row['payload']==row['payload_sha256']+'.payload'
        aliases.setdefault(row['payload'],[]).append(row)
    seen=set();facts={};archived_result=None;root_results={};root_restarts={};project_results={}
    with tarfile.open(root/'inputs.tar.xz','r|xz') as tar:
        for member in tar:
            assert member.isfile() and re.fullmatch('[0-9a-f]{64}\\.payload',member.name)
            assert member.name in members and member.name not in seen and member.size<=32*1024**2
            data=tar.extractfile(member).read(32*1024**2+1);expected=members[member.name]
            assert (len(data),sha(data))==(expected['bytes'],expected['sha256'])
            for row in aliases[member.name]:
                original=gzip.compress(data,compresslevel=1,mtime=0) if row['encoding']=='gzip-level1-mtime0' else data
                assert (len(original),sha(original))==(row['original_bytes'],row['original_sha256'])
                assert (len(data),sha(data))==(row['payload_bytes'],row['payload_sha256'])
                if row['name']=='result.json':archived_result=json.loads(data)
                parts=row['name'].split('/')
                if len(parts)==3 and parts[0]=='roots' and parts[2]=='result.json':root_results[parts[1]]=json.loads(data)
                if len(parts)==3 and parts[0]=='roots' and parts[2]=='restart-result.json':root_restarts[parts[1]]=json.loads(data)
                if row['name'].startswith('project/cell-') and row['name'].endswith('.result.json'):
                    project_results[row['name'][len('project/cell-'):-len('.result.json')]]=json.loads(data)
                if row['name'].startswith('roots/') and '/observations/' in row['name']:
                    value=json.loads(data)
                    assert set(value)=={'invocation','bundle','commit_arguments','transition_record','before_history','after_history','post_state','original_property_outcomes'}
                    assert value['transition_record']==value['commit_arguments']['record']
                    assert value['original_property_outcomes']=={'status':'Valid'}
                    facts[row['name']]=dict(before=value['before_history']['position'],after=value['after_history']['position'],phase=value['post_state']['children']['c0000']['phase'])
            seen.add(member.name)
    assert seen==set(members)
    canonical=lambda value:json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)
    assert archived_result is not None and canonical(archived_result)==canonical(result),'PublishedResultArchiveMismatch'
    pairs=0;measured=0;warmups=0
    for cohort in result['cohorts']:
        case=cohort['case'];rows=cohort['all_samples']
        native=root_results[case]
        assert canonical(native['all_samples'])==canonical(rows),'CohortSampleArchiveMismatch'
        assert canonical(native)==canonical(project_results[case]['native_result']),'ProjectResultArchiveMismatch'
        assert canonical(root_restarts[case])==canonical(cohort['restart']),'RestartArchiveMismatch'
        for field in ['population','initial_history','warmup','sample_count','establishment_ns','history_acquisition_ns','amortization']:
            assert canonical(native[field])==canonical(cohort[field]),('CohortFieldArchiveMismatch',field)
        assert len(rows)==cohort['warmup']+cohort['sample_count']
        for offset,row in enumerate(rows):
            assert row['index']==offset and row['position']==cohort['initial_history']+offset+1
            a=f'roots/{case}/observations/actual-{offset:04}.json.gz'
            b=f'roots/{case}/observations/reference-{offset:04}.json.gz'
            assert files[a]['payload_sha256']==files[b]['payload_sha256']==row['all_eight_sha256']
            assert files[a]['payload_bytes']==row['all_eight_bytes']
            assert facts[a]==facts[b]==dict(before=row['position']-1,after=row['position'],phase='Terminal' if offset%2==0 else 'Active')
            assert row['product_plus_audit_ns']==row['complete_ns']+row['audit_ns']
            pairs+=1
        times=sorted(r['complete_ns'] for r in rows[cohort['warmup']:])
        for q in [50,95]:assert cohort[f'product_p{q}_ns']==times[math.ceil(len(times)*q/100)-1]
        restart=cohort['restart'];assert restart['exact_original_response'] and restart['no_append']
        assert restart['history']['position']==cohort['initial_history']+len(rows)
        if case!='smoke':measured+=cohort['sample_count'];warmups+=cohort['warmup']
    assert (pairs,measured,warmups)==(546,512,32)
    assert result['all_cells_meet_product_targets']==all(c['product_p50_ns']<=50_000_000 and c['product_p95_ns']<=100_000_000 for c in result['cohorts'] if c['case']!='smoke')
    verify(R,E,result['native_source_manifest'])
    value=dict(format='core038.complete-original-public-validation.v1',archive_members=len(seen),full_original_pairs=pairs,
               measured_operations=measured,warmups=warmups,exact_restarts=5,public_only_payload_reconstruction=True,
               native_source_unchanged=True,complete_workload_harness=False,whole_product_complete=False)
    
    return value

if __name__=='__main__':
    result=json.loads(read(E/'complete-original-endpoint-076.json'))
    value=validate_public_package(E/'complete-original-endpoint-076',result)
    target=guarded(E/'complete-original-public-validation-076.json');assert not target.exists()
    target.write_text(json.dumps(value,indent=2)+'\n')
    print(json.dumps(value))

