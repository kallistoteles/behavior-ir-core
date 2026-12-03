"""Losslessly retain closed WallLimit receipts; never promote their outcomes."""
import gzip,hashlib,io,json,os,re,stat,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from retention_io068 import sync_retained
sha=lambda x:hashlib.sha256(x).hexdigest()
name=sys.argv[1];assert re.fullmatch('[a-z0-9-]+',name)
policy_path=guarded(F/'inputs'/('failure-receipt-preservation-'+name+'.json'));policy=json.loads(read(policy_path))
assert policy['format']=='core038.closed-failure-preservation-policy.v1'
assert 0<len(policy['receipts'])<=20 and len({row['run']for row in policy['receipts']})==len(policy['receipts'])
assert policy['keep_raw']and all(re.fullmatch('canonical-[0-9]+',run)for run in policy['keep_raw'])
stage=guarded(P/'closed-failure-receipt-preservation'/name);stage.mkdir(mode=0o700,parents=True,exist_ok=False)
guarded(stage/'controller.py').write_bytes(read(guarded(Path(__file__))))
guarded(stage/'policy.json').write_bytes(read(policy_path));rows=[]
for row in policy['receipts']:
 run=row['run'];assert re.fullmatch('canonical-[0-9]+',run)and run not in policy['keep_raw']
 path=guarded(E/run/'receipt.json');raw=read(path);assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
 r=json.loads(raw);araw=read(guarded(E/(run+'-source-after.json')));after=json.loads(araw)
 assert r['exit_code']==-9 and r['stop_reason']=='WallLimit'and r['tree_empty']is True and r['group_empty']is True and after['source_unchanged']is True
 commit=row.get('git_commit')
 if commit is not None:
  assert re.fullmatch('[0-9a-f]{40}',commit)
  assert raw==subprocess.check_output(['git','show',commit+':'+str(path.relative_to(R))],cwd=R)
 st=path.lstat();assert stat.S_ISREG(st.st_mode)and st.st_uid==os.getuid()
 target=guarded(path.with_suffix('.json.gz'));assert not target.exists()
 encoded=gzip.compress(raw,compresslevel=9,mtime=0)
 with gzip.GzipFile(fileobj=io.BytesIO(encoded))as stream:assert stream.read(32*1024**2+1)==raw
 before=guarded(stage/(run+'-before.json'));before.write_bytes(raw)
 prepared=guarded(stage/(run+'.json.gz'));prepared.write_bytes(encoded)
 rows.append({'path':str(path.relative_to(R)),'gzip_path':str(target.relative_to(R)),'backup':str(before),'prepared':str(prepared),'bytes':len(raw),'sha256':sha(raw),'gzip_bytes':len(encoded),'gzip_sha256':sha(encoded),'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'git_commit':commit,'source_after_sha256':sha(araw),'original_exit_code':r['exit_code'],'original_stop_reason':r['stop_reason'],'original_leftovers_killed':r['leftovers_killed']})
plan={'format':'core038.closed-failure-receipt-preservation.v1','controller_sha256':sha(read(guarded(Path(__file__)))),'policy_sha256':sha(read(policy_path)),'rows':rows,'keep_raw':policy['keep_raw'],'scope':'Only explicit closed source-unchanged WallLimit receipts. Complete private original copies and prepared standard gzip precede replacements. Restore each exact raw path/bytes/SHA/mode/current owner before its consumer. Every failure/outcome is preserved; no gate or proof acceptance follows. No source, native binary, SDK, MIR or protected parameter artifact is touched.'}
pp=guarded(stage/'plan.json');pp.write_text(json.dumps(plan,indent=2)+'\n')
for row in rows:
 path=guarded(R/row['path']);target=guarded(R/row['gzip_path']);assert sha(read(path))==row['sha256']
 assert read(guarded(Path(row['backup'])))==read(path)
 target.write_bytes(read(guarded(Path(row['prepared']))));os.chmod(target,row['mode'])
 with gzip.GzipFile(fileobj=io.BytesIO(read(target)))as stream:decoded=stream.read(32*1024**2+1)
 assert (len(decoded),sha(decoded))==(row['bytes'],row['sha256'])
 assert json.loads(decoded)['stop_reason']==row['original_stop_reason']
 sync_retained([target,pp,Path(row['backup']),Path(row['prepared'])],[stage,stage.parent,stage.parent.parent,target.parent])
 path.unlink()
 sync_retained([],[path.parent])
guarded(E/('failure-receipt-preservation-'+name+'-plan.json')).write_bytes(read(pp))
result={'format':'core038.closed-failure-receipt-preservation-result.v1','plan_sha256':sha(read(pp)),'receipts_gzipped':len(rows),'bytes_reclaimed':sum(row['bytes']-row['gzip_bytes']for row in rows),'all_original_bytes_and_outcomes_preserved':True,'gate_acceptance':False}
guarded(E/('failure-receipt-preservation-'+name+'-manifest.json')).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
