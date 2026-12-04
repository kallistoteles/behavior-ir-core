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
from candidate_endpoint079 import checked, executable_digest, work as project
from guarded_inventory076 import walk_regular_files
from retention_io068 import sync_retained

sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda p: json.loads(read(p))
stage = guarded(P / 'candidate-retention079001')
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
    quality = load(E / 'current-native-quality-022.json')
    assert quality['canonical_gate_passed'] and quality['files_manifest'] == subject['native_source_manifest']
    passed = ['candidate079-endpoint-prepare001', 'candidate079-endpoint-build001']
    for case in cases:
        passed += ['candidate079-' + mode + '-' + case for mode in ['cell', 'restart', 'compare']]
    closures = [closure(name) for name in passed]
    cohorts = []
    comparisons = []
    for case in cases:
        root = guarded(P / 'tmp' / ('candidate079-' + case))
        value = load(root / 'result.json')
        restart = load(root / 'restart-result.json')
        compared = load(E / ('candidate-endpoint-comparison-079-' + case + '.json'))
        assert compared['native_source_manifest'] == subject['native_source_manifest']
        assert compared['derivation_controller_sha256'] == sha(read(F / 'inputs/candidate_compare079.py'))
        assert compared['raw_result_sha256'] == sha(read(root / 'result.json'))
        assert compared['full_original_file_set_equal'] and compared['all_eight_exact'] and compared['original_safety_outcomes_equal'] and compared['exact_restart_without_append']
        assert value['format'] == 'core038.complete-endpoint.v1' and value['full_original_eight_observations']
        assert restart['exact_original_response'] and restart['no_append'] and restart['history'] == value['final_history']
        for row in value['all_samples']:
            index = row['index']
            actual = payload(root / 'observations' / f'actual-{index:04}.json.gz', 'gzip-level1-mtime0')
            expected = payload(root / 'observations' / f'reference-{index:04}.json.gz', 'gzip-level1-mtime0')
            assert actual == expected and (len(actual), sha(actual)) == (row['all_eight_bytes'], row['all_eight_sha256'])
        quantile = lambda key, q: sorted(r[key] for r in value['samples'])[math.ceil(len(value['samples'])*q/100)-1]
        assert value['p50_ns'] == quantile('complete_ns', 50) and value['p95_ns'] == quantile('complete_ns', 95)
        summary = dict(case=case, population=value['population'], initial_history=value['initial_history'],
            warmup=value['warmup'], sample_count=value['sample_count'], product_p50_ns=value['p50_ns'], product_p95_ns=value['p95_ns'],
            product_plus_timed_audit_p50_ns=quantile('product_plus_audit_ns',50), product_plus_timed_audit_p95_ns=quantile('product_plus_audit_ns',95),
            phase_p50_ns=compared['phase_p50_ns'], establishment_ns=value['establishment_ns'], history_acquisition_ns=value['history_acquisition_ns'],
            restart_native_ns=restart['native_ns'], restart_position=restart['history']['position'],
            p50_target_met=compared['p50_target_met'], p95_target_met=compared['p95_target_met'],
            amortization=value['amortization'], all_samples=value['all_samples'], restart=restart)
        receipt = load(E / ('candidate079-cell-' + case) / 'receipt.json')
        observed = [r['observed_descendant_rss_bytes'] for r in receipt['tree_samples']]
        summary['resources'] = dict(initial=receipt['initial_resource_observation'], final=receipt['final_resource_observation'],
            maximum_observed_sampled_descendant_rss_bytes=max(observed, default=0), exact_aggregate_peak_available=False,
            memory_scope=receipt['aggregate_peak_reason'], sample_interval_target_ns=receipt['sample_target_interval_ns'], actual_sample_count=len(observed),
            process_wall_ns=load(project / ('cell-' + case + '.result.json'))['process_wall_ns'])
        cohorts.append(summary)
        comparisons.append(dict(path='evidence/candidate-endpoint-comparison-079-' + case + '.json',sha256=sha(read(E / ('candidate-endpoint-comparison-079-' + case + '.json'))),
            full_original_files_byte_compared=compared['full_original_files_byte_compared'], full_original_bytes_byte_compared=compared['full_original_bytes_byte_compared']))
    previous = load(E / 'complete-original-endpoint-076.json')
    assert previous['binary_sha256'] != built['binary_sha256']
    return dict(format='core038.complete-original-endpoint.v1', native_source_manifest=subject['native_source_manifest'],
        model_source_commit=subject['model_source_commit'], exact_model_source_files=len(subject['unchanged_external_model_sources']),
        binary_sha256=built['binary_sha256'], build_subject_sha256=built['subject_sha256'], workload_sha256=subject['workload_sha256'],
        closures=closures, resource_probe_packet=dict(path='evidence/complete-candidate079/index.json', sha256=sha(read(E/'complete-candidate079/index.json')), scope='Complete selected constructor observations and classified resource red/green, separate from endpoint timing.'),
        cohorts=cohorts, comparisons_to_076=comparisons,
        exact_complete_observation_pairs=sum(len(c['all_samples']) for c in cohorts),
        measured_operations=sum(c['sample_count'] for c in cohorts if c['case']!='smoke'), recorded_warmups=sum(c['warmup'] for c in cohorts),
        exact_restarts_without_append=len(cohorts), resident_full_original_products_compared=True, complete_workload_harness=False,
        all_cells_meet_product_targets=all(c['p50_target_met'] and c['p95_target_met'] for c in cohorts if c['case']!='smoke'),
        scope=dict(product='Decode through preparation, durable recovery support, exact-parent commit and actual reply write/flush/fsync/directory barrier/close. Complete Backend argument cloning is diagnostic overhead included here.',
            timed_audit='Independent Journal observer, original Safety validator, actual complete state acquisition, complete comparisons, standard-gzip subprocesses and file/directory barriers. Includes diagnostic retention, so it is not pure Core cost.',
            reference='Separate ordinary InMemory execution plus original Safety/full products and gzip retention. Timed separately.',
            residual='Loop preamble including reference parent acquisition, ledger assembly and final result retention lie outside named per-operation intervals. Whole process wall is retained separately.',
            comparison='Distinct source-bound binaries, identical full original bytes. Separately timed runs are diagnostic observations, not causal optimization estimates or population latency quantiles.',
            missing=['timed invalidation/program/profile/policy/release refusal lifecycle','timed competing-writer/uncertain-ack/delivery-failure lifecycle','complete all-work interval and diagnostic-retention breakdown','whole native mathematical correspondence','fresh independent release reproduction']),
        whole_product_complete=False)


def walk(root):
    yield from walk_regular_files(root)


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
            root=P/'tmp'/('candidate079-'+case)
            sources += [(path,'roots/'+case+'/'+str(path.relative_to(root))) for path in walk(root)]
        for path in walk(project):
            if path.name!='endpoint.exe':sources.append((path,'project/'+str(path.relative_to(project))))
        for row in checked()['unchanged_external_model_sources']:
            sources.append((R/row['path'],'models/'+row['path'].split('8c0849f/',1)[1]))
        for name in ['complete_endpoint074.rs','complete_capture074.rs','complete_observation074.rs',
                     'endpoint_ld8.rs','performance.json','performance076.json','performance079.json',
                     'performance079-source-binding.json','candidate_endpoint079.py','candidate_compare079.py',
                     'candidate_retain079.py','current_candidate_quality079.py','endpoint_admit079.py',
                     'guarded_inventory076.py','guarded_storage079.py','guarded_process079.py',
                     'supervisor_capture079.py','run_guarded079.py','run_guarded_qa079b.py',
                     'run.py','retention_io068.py','closed_copies079.py','profile-data-reserve3824.json',
                     'allocation-phase55.json','tools.json']:
            sources.append((F/'inputs'/name,'inputs/'+name))
        for root,label in [(P/'candidate-source079001','native-source-frames'),
                           (P/'candidate-quality079001','quality-derivation'),
                           (P/'inventory-race079001','inventory-controls'),
                           (P/'process-guard079001','process-controls'),
                           (P/'supervisor-source079001','supervisor-controls')]:
            for path in walk(root):sources.append((path,label+'/'+str(path.relative_to(root))))
        custody=P/'closed-published-copies079001'
        for name in ['controller.py','source-before.json','plan.json','invalid-mirror-control.payload']:
            sources.append((custody/name,'custody/'+name))
        # Other custody payloads are complete originals at immutable external BASE078
        # and their private mirrors, explicitly indexed in the retained restoration plan.
        for name in ['current-native-quality-021.json','current-native-quality-022.json',
                     'candidate079-source-final001.json','candidate079-conformance001.json',
                     'candidate079-quality-derivation001.json','inventory-race079001.json',
                     'inventory-race079-review001.json','process-guard079001.json',
                     'supervisor-source079-controls001.json','closed-published-copies079-plan.json.gz',
                     'closed-published-copies079-result.json','closed-published-copies079-accounting001.json']:
            sources.append((E/name,'evidence/'+name))
        for path in walk(E/'complete-candidate079'):
            sources.append((path,'candidate-probe-packet/'+str(path.relative_to(E/'complete-candidate079'))))
        evidence_runs=['canonical-057','canonical-058','canonical-059','canonical-060',
                       'candidate079-closed-copies001']
        evidence_runs += [item['run'] for item in result['closures']]
        native_manifests=set()
        for run in evidence_runs:
            for path in walk(E/run):sources.append((path,'runs/'+run+'/'+str(path.relative_to(E/run))))
            subject=load(E/(run+'-subject.json'))
            for suffix in ['-subject.json','-source-after.json']:
                sources.append((E/(run+suffix),'runs/'+run+suffix))
            if 'supervisor_frame' in subject:
                root=E/Path(subject['supervisor_frame']['path']).parent
                for path in walk(root):sources.append((path,'supervisor/'+run+'/'+str(path.relative_to(root))))
            ref=subject['files_manifest']
            assert ref['path'].startswith('source-inputs-') and ref['path'].endswith('.json') and '/' not in ref['path']
            native_manifests.add(ref['path'])
        native_manifests.add(load(E/'current-native-quality-021.json')['files_manifest']['path'])
        for name in sorted(native_manifests):sources.append((E/name,'native-manifests/'+name))
        for path in [E/'candidate079-endpoint-prepare001-preflight.json',E/'candidate079-endpoint-build001-preflight.json',
                     E/'candidate079-closed-copies001-preflight.json']:
            sources.append((path,'admissions/'+path.name))
        for case in cases:
            for mode in ['cell','restart','compare']:
                attempt='002' if case=='smoke' and mode=='compare' else '001'
                path=E/('candidate079-'+mode+'-'+case+'-preflight-'+attempt+'.json')
                sources.append((path,'admissions/'+path.name))
                context=load(path)
                controller=Path(context['source_before']['path'])
                sources.append((controller,'admission-sources/'+mode+'-'+case+'.py'))
                sources.append((controller.parent/'source-before.json','admission-sources/'+mode+'-'+case+'.json'))
        unused=E/'candidate079-compare-smoke-preflight-001.json'
        sources.append((unused,'admissions/'+unused.name))
        sources.append((stage/'result.json','result.json'))
        for case in cases:sources.append((E/('candidate-endpoint-comparison-079-'+case+'.json'),'comparisons/'+case+'.json'))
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
            fence=load(P/'active-tree.json')
            assert fence['output']==str(E/'candidate079-retain-publish001') and fence['controller_pid']==os.getppid()
            closure('candidate079-retain-pack001')
            packed=gzip.compress(read(stage/'manifest.json'),compresslevel=1,mtime=0)
            needed=manifest['archive_bytes']+len(packed)+len(read(stage/'result.json'))+256*1024
            vfs=os.statvfs(E);assert vfs.f_bavail*vfs.f_frsize-needed>=4009754624,('PublicationDataHeadroom',needed)
            target=guarded(E/'complete-original-endpoint-079');target.mkdir(mode=0o700,exist_ok=False)
            index=dict(format=manifest['format'],archive_bytes=manifest['archive_bytes'],archive_sha256=manifest['archive_sha256'],
                files=len(manifest['files']),members=len(manifest['members']),manifest_gzip_sha256=sha(packed),
                whole_product_complete=False,restoration=manifest['restoration'])
            for path,raw in [(target/'inputs.tar.xz',read(stage/'inputs.tar.xz')),(target/'manifest.json.gz',packed),
                             (target/'index.json',(json.dumps(index,indent=2)+'\n').encode()),
                             (E/'complete-original-endpoint-079.json',read(stage/'result.json'))]:
                with guarded(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
            sync_retained([target/'inputs.tar.xz',target/'manifest.json.gz',target/'index.json',
                           E/'complete-original-endpoint-079.json'],[target,E])
    print(json.dumps(dict(mode=mode,files=len(manifest['files']),members=len(manifest['members']),archive_bytes=manifest['archive_bytes'],whole_product_complete=False)))


if __name__=='__main__':main()


