"""Bind performed original migration response results without widening acceptance."""
import hashlib,json,re,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
sys.path[:0]=[str(R/'experiments/kernel037')]
from runner import read,guarded
sha=lambda b:hashlib.sha256(b).hexdigest()
def result(name):
 raw=read(guarded(E/name/'receipt.json'));r=json.loads(raw)
 a=json.loads(read(guarded(E/(name+'-source-after.json'))))
 assert r['tree_empty'] and r['group_empty'] and not r['leftovers_killed'] and a['source_unchanged']
 out=read(guarded(E/name/'stdout.txt')).decode();err=read(guarded(E/name/'stderr.txt')).decode()
 groups=re.findall(r'test result: (\w+)\. (\d+) passed; (\d+) failed; (\d+) ignored',out)
 return {'run':name,'receipt_sha256':sha(raw),'exit_code':r['exit_code'],'stop_reason':r['stop_reason'],
 'rust_passed':sum(int(t[1]) for t in groups),'rust_failed':sum(int(t[2]) for t in groups),
 'python_test_counts':[int(n) for n in re.findall(r'Ran (\d+) tests in',err)],
 'wall_ns':r['wall_ns'],'native_source_manifest':a['manifest']}
qraw=read(guarded(E/'current-native-quality-012.json'));q=json.loads(qraw)
sraw=read(guarded(E/'migration-response-sources-001/index.json'));sources=json.loads(sraw)
assert q['canonical_gate_passed'] and q['rust_test_failed_occurrences']==0
checks=[result(n) for n in ['migration-response-red001','migration-response-green001',
 'migration-response-integrity-red001','migration-response-green002','migration-response-green003',
 'migration-response-green004','migration-response-crash001','migration-response-green005',
 'migration-response-clippy001','migration-response-clippy002','migration-response-clippy003',
 'migration-response-clippy004','migration-response-scoped001','migration-response-scoped002',
 'migration-response-consumer001','migration-response-workspace-prepare001',
 'migration-response-green006','migration-response-green007','migration-response-inventory002',
 'migration-response-inventory-controls002','migration-response-consumer-prepare001']]
by_name={c['run']:c for c in checks}
assert by_name['migration-response-integrity-red001']['exit_code']==101
assert by_name['migration-response-scoped002']['rust_passed']==86
assert by_name['migration-response-green007']['rust_passed']==14
assert by_name['migration-response-green006']['rust_passed']==13 and by_name['migration-response-green006']['rust_failed']==1
assert by_name['migration-response-consumer001']['rust_passed']==4
assert by_name['migration-response-crash001']['rust_passed']==1
controls=[result(n) for n in ['evidence128-red001','evidence128-green001','allocation-phase18-red','allocation-phase18-green']]
assert [c['exit_code'] for c in controls]==[1,0,1,0]
assert controls[1]['python_test_counts']==[4] and controls[3]['python_test_counts']==[6]
assert all(c['all_source_bytes_retained'] for c in sources['runs'])
value={'format':'core038.original-migration-response.v1','checks':checks,'resource_controls':controls,
 'canonical_quality':{'path':'evidence/current-native-quality-012.json','sha256':sha(qraw)},
 'complete_source_retention':{'path':'evidence/migration-response-sources-001/index.json','sha256':sha(sraw)},
 'process_exit_matrix':{'parent_unit_test':'journal::tests::migration_response_survives_real_process_exits',
 'history_formats':2,'publication_stages':['original support','transition'],
 'fault_boundaries':['after-temp-create','after-partial-write','after-complete-write','after-file-sync','before-rename','after-rename','before-directory-sync','after-directory-sync'],
 'actual_process_exits':32,'scope':'Actual exit86, journal reopen, original bytes and exactly one event. Filesystem/device premises remain; not device power-loss certification.'},
 'native_contracts':[
 'Existing Core outcome_json and canonical migration CLI bytes plus one newline; successful original and semantic refusal.',
 'Separate opaque MigrationSession around established Session and existing Store migration products; optional separately typed support capability.',
 'Immutable shared host operation-ID namespace; unchanged old RecoveryRecord strict decoding and no base Backend change.',
 'Support before commit; frozen original ID/material across acknowledgement uncertainty; actual event reconciliation after reopen and later writers.',
 'Signed rewritten-entity evidence/context, exact complete original response, no duplicate event, and no committed receipt for a refusal.',
 'Rebound checksum cannot substitute for Core/candidate/actual-event checks; checksum itself is not authentication and immutable host storage remains a premise.',
 'Write/partial-write/flush errors retain exact accepted/refused originals; changed target metadata cannot grant continuation.',
 'Deep admitted builder source/target and resolved migration recover from exact packages without wire readmission; missing required package rejects.'],
 'failure_classification':{
 'migration-response-red001':'Missing new API, tests-first compile failure.',
 'migration-response-integrity-red001':'Genuine support relabeling counterexample before checksum binding.',
 'migration-response-clippy001':'Owned comparison lint.',
 'migration-response-clippy002':'Compile-only pass for an unsuitable JSON/string comparison; replaced with exact serialized-text comparison before runtime acceptance.',
 'migration-response-clippy003':'Invalid intermediate Rust block syntax, compile failure.',
 'migration-response-scoped001':'Nonexistent test target, argument failure.',
 'migration-response-green006':'Bad builder target fixture,13 passes/1 failure; corrected fixture then14 pass in green007.'},
 'coverage_note':'Scoped002 has86 tests before the final builder test. Green007 and canonical030 cover the final14-test file. All-feature Store/Engine Clippy004 predates only that added test; final workspace Clippy is part of canonical030. These scopes are not conflated.',
 'scope':'Native original migration response adapter and its complete final-source canonical gate. No transition/history/command identity, trust/finality or cryptographic-backend change. Complete native/P1-P8/Safety, all-language comparisons, full performance/lifecycle and independent release remain required; no broad task checkbox is promoted.',
 'controller_sha256':sha(read(guarded(Path(__file__)))),'whole_product_complete':False}
p=guarded(E/'migration-response-001.json');assert not p.exists();p.write_text(json.dumps(value,indent=2)+'\n')
print(json.dumps({'scoped_passes':86,'final_integration_passes':14,'actual_process_exits':32,'public_consumer_passes':4,'canonical_rust_passes':q['rust_test_pass_occurrences'],'native_inputs':q['native_input_files_rechecked'],'retained_runs':len(sources['runs']),'whole_product_complete':False}))
