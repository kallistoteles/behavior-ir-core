"""Derive and losslessly package every completed original-product cohort."""
import gzip
import hashlib
import io
import json
import math
import os
from pathlib import Path
import stat
import sys
import tarfile

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from phase_profile_logic import require_closed
from complete_endpoint074 import checked, executable_digest, work as project

sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda p: json.loads(read(p))
stage = guarded(P / 'complete-retention074001')
cases = ['smoke', 'n2-h8', 'n256-h8', 'n2-h128', 'n256-h128']


def closure(name, codes={0}):
    raw = read(E / name / 'receipt.json')
    after = read(E / (name + '-source-after.json'))
    value = json.loads(raw)
    require_closed(value, json.loads(after), codes)
    return dict(run=name, receipt_sha256=sha(raw), source_after_sha256=sha(after),
                exit_code=value['exit_code'], stop_reason=value['stop_reason'])


def payload(path, encoding):
    raw = read(path)
    if encoding == 'gzip-level1-mtime0':
        encoded = raw
        with gzip.GzipFile(fileobj=io.BytesIO(encoded)) as stream:
            raw = stream.read(32*1024**2 + 1)
        assert len(raw) <= 32*1024**2
        assert gzip.compress(raw, compresslevel=1, mtime=0) == encoded
    return raw


def derive():
    subject = checked()
    built = load(project / 'build-result.json')
    assert executable_digest(project / 'endpoint.exe') == built['binary_sha256']
    assert sha(read(project / 'subject.json')) == built['subject_sha256']
    passed = ['complete-endpoint074-prepare001', 'complete-endpoint074-build001',
              'complete-endpoint074-smoke001', 'complete-endpoint074-green001',
              'complete-endpoint074-smoke-restart001']
    for case in cases[1:]:
        tag = case.replace('-', '')
        passed += ['complete-endpoint074-'+tag+'-001', 'complete-endpoint074-'+tag+'-green001',
                   'complete-endpoint074-'+tag+'-restart001']
    closures = [closure(name) for name in passed]
    red = closure('complete-endpoint074-red001', {1})
    assert 'Legacy endpoint omits required complete original observations' in read(E / red['run'] / 'stderr.txt').decode()
    cohorts = []
    for case in cases:
        root = guarded(P / 'tmp' / ('complete074-' + case))
        value = load(root / 'result.json')
        restart = load(root / 'restart-result.json')
        assert value['format'] == 'core038.complete-endpoint.v1'
        assert value['full_original_eight_observations'] and not value['whole_product_complete']
        assert restart['exact_original_response'] and restart['no_append']
        assert restart['history'] == value['final_history']
        assert len(value['all_samples']) == value['warmup'] + value['sample_count']
        for row in value['all_samples']:
            index = row['index']
            actual = payload(root / 'observations' / f'actual-{index:04}.json.gz', 'gzip-level1-mtime0')
            expected = payload(root / 'observations' / f'reference-{index:04}.json.gz', 'gzip-level1-mtime0')
            assert actual == expected and sha(actual) == row['all_eight_sha256']
            assert len(actual) == row['all_eight_bytes']
            assert set(json.loads(actual)) == {'invocation', 'bundle', 'commit_arguments', 'transition_record',
                'before_history', 'after_history', 'post_state', 'original_property_outcomes'}
            assert json.loads(actual)['original_property_outcomes'] == {'status': 'Valid'}
        quantile = lambda key, q: sorted(r[key] for r in value['samples'])[math.ceil(len(value['samples'])*q/100)-1]
        assert value['p50_ns'] == quantile('complete_ns', 50)
        assert value['p95_ns'] == quantile('complete_ns', 95)
        summary = dict(case=case, population=value['population'], initial_history=value['initial_history'],
            warmup=value['warmup'], sample_count=value['sample_count'],
            product_p50_ns=value['p50_ns'], product_p95_ns=value['p95_ns'],
            product_plus_timed_audit_p50_ns=quantile('product_plus_audit_ns',50),
            product_plus_timed_audit_p95_ns=quantile('product_plus_audit_ns',95),
            phase_p50_ns={key:quantile(key,50) for key in ['decode_ns','prepare_ns','commit_with_recovery_ns','delivery_ns','audit_ns','reference_ns']},
            establishment_ns=value['establishment_ns'], history_acquisition_ns=value['history_acquisition_ns'],
            restart_native_ns=restart['native_ns'], restart_position=restart['history']['position'],
            p50_target_met=value['p50_ns']<=50_000_000, p95_target_met=value['p95_ns']<=100_000_000,
            amortization=value['amortization'], all_samples=value['all_samples'], restart=restart)
        if case != 'smoke':
            name='complete-endpoint074-'+case.replace('-','')+'-001'
            receipt=load(E/name/'receipt.json')
            observed=[r['observed_descendant_rss_bytes'] for r in receipt['tree_samples']]
            summary['resources']=dict(initial=receipt['initial_resource_observation'], final=receipt['final_resource_observation'],
                maximum_observed_sampled_descendant_rss_bytes=max(observed, default=0),
                exact_aggregate_peak_available=False, memory_scope=receipt['aggregate_peak_reason'],
                sample_interval_target_ns=receipt['sample_target_interval_ns'], actual_sample_count=len(observed),
                process_wall_ns=load(project/('cell-'+case+'.result.json'))['process_wall_ns'])
        cohorts.append(summary)
    return dict(format='core038.complete-original-endpoint.v1', native_source_manifest=subject['native_source_manifest'],
        model_source_commit=subject['model_source_commit'], exact_model_source_files=len(subject['unchanged_external_model_sources']),
        binary_sha256=built['binary_sha256'], build_subject_sha256=built['subject_sha256'],
        workload_sha256=subject['workload_sha256'], closures=closures, legacy_red=red, cohorts=cohorts,
        exact_complete_observation_pairs=sum(len(c['all_samples']) for c in cohorts),
        measured_operations=sum(c['sample_count'] for c in cohorts if c['case']!='smoke'),
        recorded_warmups=sum(c['warmup'] for c in cohorts), exact_restarts_without_append=len(cohorts),
        resident_full_original_products_compared=True, complete_workload_harness=False,
        all_cells_meet_product_targets=all(c['p50_target_met'] and c['p95_target_met'] for c in cohorts if c['case']!='smoke'),
        scope=dict(product='Decode through preparation, durable recovery support, exact-parent commit and actual reply write/flush/fsync/directory barrier/close. Complete Backend argument cloning is diagnostic overhead included here.',
            timed_audit='Independent Journal observer, original Safety validator, actual complete state acquisition, complete comparisons, standard-gzip subprocesses and file/directory barriers. Includes diagnostic retention, so it is not pure Core cost.',
            reference='Separate ordinary InMemory execution plus its original Safety/full products and gzip retention. Timed separately.',
            residual='Small loop preamble (including reference parent acquisition), cross-check/ledger assembly and final result retention lie outside the named per-operation intervals. Whole process wall is retained separately. Product plus timed audit must not be described as all performed work.',
            comparison='Same production binary in all cells. This is a new complete-product diagnostic baseline, not a causal implementation-optimization comparison.',
            missing=['timed invalidation and program/profile/policy/release refusal lifecycle cases','timed competing-writer/uncertain-ack/delivery-failure lifecycle cases','complete all-work interval and finer diagnostic-retention breakdown','whole native mathematical correspondence','fresh independent release reproduction']),
        whole_product_complete=False)


def walk(root):
    root=guarded(root)
    if root.is_dir():
        for child in sorted(root.iterdir()):
            assert child.name not in ['parameters.bin','compression_prover_key.bin']
            yield from walk(child)
    else:
        assert root.is_file()
        yield root


def verify_archive(manifest):
    archive=guarded(stage/'inputs.tar.xz')
    assert (len(read(archive)),sha(read(archive)))==(manifest['archive_bytes'],manifest['archive_sha256'])
    expected={row['payload']:row for row in manifest['members']}
    seen=set()
    with tarfile.open(archive,'r|xz') as tar:
        for item in tar:
            assert item.isfile() and item.name in expected and item.name not in seen
            row=expected[item.name];assert item.size==row['bytes']<=32*1024**2
            raw=tar.extractfile(item).read(32*1024**2+1)
            assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
            seen.add(item.name)
    assert seen==set(expected)
    for row in manifest['files']:
        raw=read(Path(row['source']))
        assert (len(raw),sha(raw))==(row['original_bytes'],row['original_sha256'])
        decoded=payload(Path(row['source']),row['encoding'])
        assert (len(decoded),sha(decoded))==(row['payload_bytes'],row['payload_sha256'])


def main():
    mode=sys.argv[1]
    assert mode in ['pack','publish','check']
    if mode=='pack':
        stage.mkdir(mode=0o700,exist_ok=False)
        guarded(stage/'controller.py').write_bytes(read(Path(__file__)))
        result=derive()
        guarded(stage/'result.json').write_text(json.dumps(result,separators=(',',':'))+'\n')
        sources=[]
        for case in cases:
            root=P/'tmp'/('complete074-'+case)
            sources += [(path,'roots/'+case+'/'+str(path.relative_to(root))) for path in walk(root)]
        for path in walk(project):
            if path.name!='endpoint.exe':sources.append((path,'project/'+str(path.relative_to(project))))
        for row in checked()['unchanged_external_model_sources']:
            sources.append((R/row['path'],'models/'+row['path'].split('8c0849f/',1)[1]))
        for name in ['complete_endpoint074.py','complete_endpoint074.rs','complete_capture074.rs','complete_observation074.rs',
                     'test_complete_endpoint074.py','complete_retain074.py','endpoint_ld8.rs','performance.json']:
            sources.append((F/'inputs'/name,'inputs/'+name))
        for item in result['closures']+[result['legacy_red']]:
            run=item['run']
            for path in walk(E/run):sources.append((path,'runs/'+run+'/'+str(path.relative_to(E/run))))
            for suffix in ['-subject.json','-source-after.json']:
                sources.append((E/(run+suffix),'runs/'+run+suffix))
        sources += [(stage/'result.json','result.json'),(F/'evidence/current-native-quality-019.json','native-quality-019.json')]
        rows=[];unique={}
        assert len({name for path,name in sources})==len(sources)
        for path,name in sources:
            path=guarded(path);raw=read(path);info=path.lstat()
            assert stat.S_ISREG(info.st_mode)
            encoding='gzip-level1-mtime0' if '/observations/' in str(path) and path.suffix=='.gz' else 'raw'
            decoded=payload(path,encoding);checksum=sha(decoded);member=checksum+'.payload'
            row=dict(name=name,source=str(path),original_bytes=len(raw),original_sha256=sha(raw),mode=stat.S_IMODE(info.st_mode),
                     encoding=encoding,payload=member,payload_bytes=len(decoded),payload_sha256=checksum)
            rows.append(row);unique.setdefault(member,row)
        assert sum(row['payload_bytes'] for row in unique.values())<=512*1024**2
        archive=guarded(stage/'inputs.tar.xz')
        with tarfile.open(archive,'w:xz',preset=6) as tar:
            for member,row in sorted(unique.items()):
                raw=payload(Path(row['source']),row['encoding'])
                item=tarfile.TarInfo(member);item.size=len(raw);item.mode=0o600;item.mtime=0
                tar.addfile(item,io.BytesIO(raw))
        with archive.open('rb') as stream:os.fsync(stream.fileno())
        members=[dict(payload=name,bytes=row['payload_bytes'],sha256=row['payload_sha256']) for name,row in sorted(unique.items())]
        manifest=dict(format='core038.complete-products-retention.v1',files=rows,members=members,
            archive_bytes=len(read(archive)),archive_sha256=sha(read(archive)),controller_sha256=sha(read(Path(__file__))),
            restoration='Every member is a full original payload. For raw encoding, restore directly. For gzip-level1-mtime0, standard gzip.compress(payload,compresslevel=1,mtime=0) under the pinned Python exactly recreates the complete original file; this roundtrip is verified for every encoded original. Restore recorded mode and verify full original bytes/SHA before old raw-only consumers. Executable remains private and source/binary identity is retained.',
            whole_product_complete=False)
        guarded(stage/'manifest.json').write_text(json.dumps(manifest,separators=(',',':'))+'\n')
        verify_archive(manifest)
    else:
        manifest=load(stage/'manifest.json')
        assert manifest['controller_sha256']==sha(read(Path(__file__)))
        verify_archive(manifest)
        assert derive()==load(stage/'result.json')
        if mode=='publish':
            assert not guarded(P/'active-tree.json').exists()
            closure('complete-endpoint074-retain001')
            packed=gzip.compress(read(stage/'manifest.json'),compresslevel=1,mtime=0)
            needed=manifest['archive_bytes']+len(packed)+len(read(stage/'result.json'))+256*1024
            vfs=os.statvfs(E);assert vfs.f_bavail*vfs.f_frsize-needed>=4009754624,('PublicationDataHeadroom',needed)
            target=guarded(E/'complete-original-endpoint-074');target.mkdir(mode=0o700,exist_ok=False)
            index=dict(format=manifest['format'],archive_bytes=manifest['archive_bytes'],archive_sha256=manifest['archive_sha256'],
                files=len(manifest['files']),members=len(manifest['members']),manifest_gzip_sha256=sha(packed),
                whole_product_complete=False,restoration=manifest['restoration'])
            for path,raw in [(target/'inputs.tar.xz',read(stage/'inputs.tar.xz')),(target/'manifest.json.gz',packed),
                             (target/'index.json',(json.dumps(index,indent=2)+'\n').encode()),
                             (E/'complete-original-endpoint-074.json',read(stage/'result.json'))]:
                with guarded(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
            fd=os.open(target,os.O_RDONLY|os.O_DIRECTORY)
            try:os.fsync(fd)
            finally:os.close(fd)
    print(json.dumps(dict(mode=mode,files=len(manifest['files']),members=len(manifest['members']),archive_bytes=manifest['archive_bytes'],whole_product_complete=False)))


if __name__=='__main__':main()
