"""Losslessly preserve explicitly obsolete published source-manifest blobs."""
import gzip,hashlib,io,json,os,re,stat,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
sha=lambda x:hashlib.sha256(x).hexdigest()
policy_path=guarded(F/'inputs/native-primitive-manifest-preservation-001.json');policy=json.loads(read(policy_path));base=policy['published_commit'];assert re.fullmatch('[0-9a-f]{40}',base)
assert not guarded(P/'active-tree.json').exists()
stage=guarded(P/'native-primitive-manifest-preservation001')
if sys.argv[1:]==['--finish']:
 pp=guarded(stage/'plan.json');plan=json.loads(read(pp))
 assert plan['controller_sha256']==sha(read(stage/'controller.py'))and plan['policy_sha256']==sha(read(policy_path))
 assert {row['path']for row in plan['rows']}=={row['path']for row in policy['files']}
 for row in plan['rows']:
  path=guarded(R/row['path']);target=guarded(R/row['gzip_path']);assert not path.exists()and path.name not in policy['keepers']
  encoded=read(target);assert sha(encoded)==row['gzip_sha256']
  with gzip.GzipFile(fileobj=io.BytesIO(encoded))as stream:raw=stream.read(32*1024**2+1)
  assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])and raw==subprocess.check_output(['git','show',base+':'+row['path']],cwd=R)
 for quality_name in ['current-native-quality-015.json','current-native-quality-016.json']:
  assert guarded(E/json.loads(read(E/quality_name))['files_manifest']['path']).exists()
 guarded(E/'native-primitive-manifest-preservation001-plan.json').write_bytes(read(pp))
 result={'format':'core038.published-manifest-preservation-result.v1','plan_sha256':sha(read(pp)),'records_gzipped':len(plan['rows']),'bytes_reclaimed':sum(row['bytes']-row['gzip_bytes']for row in plan['rows']),'all_original_bytes_preserved':True,'finalization_controller_sha256':sha(read(guarded(Path(__file__)))),'scope':'Ten original replacements completed before a postcheck incorrectly assumed an already archived noncurrent reference was raw. Complete original plan/controller preserved. Every selected blob matches published Git and full gzip roundtrip; current015/016 and selected-current keeper files untouched.'}
 guarded(E/'native-primitive-manifest-preservation001-manifest.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result));raise SystemExit(0)
assert not sys.argv[1:]
stage.mkdir(mode=0o700,exist_ok=False)
guarded(stage/'controller.py').write_bytes(read(guarded(Path(__file__))))
guarded(stage/'policy.json').write_bytes(read(policy_path));rows=[]
for row in policy['files']:
 path=guarded(R/row['path']);assert path.parent==E and re.fullmatch('source-inputs-[0-9a-f]{64}[.]json',path.name)and path.name not in policy['keepers']
 raw=read(path);assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])and sha(raw)==path.name[len('source-inputs-'):-5]
 assert raw==subprocess.check_output(['git','show',base+':'+row['path']],cwd=R)
 st=path.lstat();assert stat.S_ISREG(st.st_mode)and st.st_uid==os.getuid()
 target=guarded(path.with_suffix('.json.gz'));assert not target.exists();encoded=gzip.compress(raw,compresslevel=9,mtime=0)
 with gzip.GzipFile(fileobj=io.BytesIO(encoded))as stream:assert stream.read(32*1024**2+1)==raw
 prepared=guarded(stage/(path.name+'.gz'));prepared.write_bytes(encoded)
 rows.append({**row,'gzip_path':str(target.relative_to(R)),'gzip_bytes':len(encoded),'gzip_sha256':sha(encoded),'prepared':str(prepared),'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid})
plan={'format':'core038.published-manifest-preservation.v1','controller_sha256':sha(read(guarded(Path(__file__)))),'policy_sha256':sha(read(policy_path)),'rows':rows,'keepers':policy['keepers'],'scope':'Only explicit obsolete published content-addressed native source-manifest records. Current015/016 and all actual primitive/current canonical/import-ownership inputs stay raw. Restore every exact historical raw path/bytes/SHA/mode/current owner before its consumer. Full published Git equality and gzip roundtrip preserve all bytes and meanings; no source/proof/result acceptance changes.'}
pp=guarded(stage/'plan.json');pp.write_text(json.dumps(plan,indent=2)+'\n')
for row in rows:
 path=guarded(R/row['path']);target=guarded(R/row['gzip_path']);assert sha(read(path))==row['sha256'];target.write_bytes(read(guarded(Path(row['prepared']))));os.chmod(target,row['mode'])
 with gzip.GzipFile(fileobj=io.BytesIO(read(target)))as stream:assert sha(stream.read(32*1024**2+1))==row['sha256']
 path.unlink()
assert all(Path(row['path']).name not in policy['keepers']for row in rows)
for quality_name in ['current-native-quality-015.json','current-native-quality-016.json']:
 assert guarded(E/json.loads(read(E/quality_name))['files_manifest']['path']).exists()
guarded(E/'native-primitive-manifest-preservation001-plan.json').write_bytes(read(pp))
result={'format':'core038.published-manifest-preservation-result.v1','plan_sha256':sha(read(pp)),'records_gzipped':len(rows),'bytes_reclaimed':sum(row['bytes']-row['gzip_bytes']for row in rows),'all_original_bytes_preserved':True}
guarded(E/'native-primitive-manifest-preservation001-manifest.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
