"""Losslessly preserve explicitly named published successful historical receipts."""
import gzip,hashlib,io,json,os,re,stat,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
sha=lambda raw:hashlib.sha256(raw).hexdigest()
name=sys.argv[1];assert re.fullmatch('[a-z0-9-]+',name)
policy_path=guarded(F/'inputs'/('receipt-preservation-'+name+'.json'));policy=json.loads(read(policy_path));base=policy['published_commit'];assert re.fullmatch('[0-9a-f]{40}',base)
assert policy['keep_raw']==['canonical-034'] and 0<len(policy['runs'])<=20 and len(set(policy['runs']))==len(policy['runs'])
stage=guarded(P/'closed-receipt-preservation'/name);stage.mkdir(mode=0o700,parents=True,exist_ok=False)
guarded(stage/'controller.py').write_bytes(read(guarded(Path(__file__))))
guarded(stage/'policy.json').write_bytes(read(policy_path));rows=[]
for run in policy['runs']:
 assert re.fullmatch('canonical-[0-9]+',run) and run not in policy['keep_raw']
 path=guarded(E/run/'receipt.json');after=guarded(E/(run+'-source-after.json'));raw=read(path);a=read(after);require_closed(json.loads(raw),json.loads(a),{0})
 relative=str(path.relative_to(R));assert raw==subprocess.check_output(['git','show',base+':'+relative],cwd=R)
 st=path.lstat();assert stat.S_ISREG(st.st_mode)and st.st_uid==os.getuid()
 target=guarded(path.with_suffix('.json.gz'));assert not target.exists();encoded=gzip.compress(raw,compresslevel=9,mtime=0)
 with gzip.GzipFile(fileobj=io.BytesIO(encoded))as stream:decoded=stream.read(32*1024**2+1)
 assert decoded==raw
 prepared=guarded(stage/(run+'.json.gz'));prepared.write_bytes(encoded)
 rows.append({'path':relative,'gzip_path':str(target.relative_to(R)),'prepared':str(prepared),'bytes':len(raw),'sha256':sha(raw),'gzip_bytes':len(encoded),'gzip_sha256':sha(encoded),'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'published_commit':base,'source_after_sha256':sha(a)})
plan={'format':'core038.closed-successful-receipt-preservation.v1','controller_sha256':sha(read(guarded(Path(__file__)))),'policy_sha256':sha(read(policy_path)),'rows':rows,'restoration':'Restore every exact raw receipt path from complete standard gzip with recorded bytes/SHA/mode/current owner before its historical consumer. Original successful outcomes and source-after records remain unchanged; current canonical034 stays raw. No source, native binary, SDK, MIR or protected parameter artifact is touched.'}
pp=guarded(stage/'plan.json');pp.write_text(json.dumps(plan,indent=2)+'\n')
for row in rows:
 path=guarded(R/row['path']);target=guarded(R/row['gzip_path']);assert sha(read(path))==row['sha256']
 target.write_bytes(read(guarded(Path(row['prepared']))));os.chmod(target,row['mode'])
 with gzip.GzipFile(fileobj=io.BytesIO(read(target)))as stream:decoded=stream.read(32*1024**2+1)
 assert (len(decoded),sha(decoded))==(row['bytes'],row['sha256']);path.unlink()
guarded(E/('receipt-preservation-'+name+'-plan.json')).write_bytes(read(pp))
result={'format':'core038.closed-successful-receipt-preservation-result.v1','plan_sha256':sha(read(pp)),'receipts_gzipped':len(rows),'bytes_reclaimed':sum(row['bytes']-row['gzip_bytes']for row in rows),'all_original_bytes_preserved':True}
guarded(E/('receipt-preservation-'+name+'-manifest.json')).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
