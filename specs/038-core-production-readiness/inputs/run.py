"""Thin production allocation adapter over the unchanged reviewed supervisor."""
import hashlib,json,os,sys,subprocess
from pathlib import Path
sys.dont_write_bytecode=True
R=Path(__file__).absolute().parents[3]
sys.path.insert(0,str(R/'experiments/kernel037'))
from runner import GateRunner37,read,guarded,guard_owned_path
from source_manifest import collect,retain,verify
F=R/'specs/038-core-production-readiness'; P=Path('/var/tmp/behavior-ir-core036-v2/w039')
SHA='2d31524be91b5d003541745ec273c5f32b4e4150348d6ce81686a7c9a85eb707'
EVIDENCE64_SHA='63c5b1772b5220d482ac827a049aad13d8a01242ca0a004c4e6f0dff5f4be02d'
ENDPOINT_RELEASE_SHA='875887d9d6a5e37a17840581e216afc94403c01e36888b5c86d6b865a6443fbd'
ENDPOINT_RELEASE_CONFIG={'optimization':3,'debug':0,'debug_assertions':False,'overflow_checks':True,'lto':False,'codegen_units':16,'incremental':False,'scope':'Declared diagnostic release profile; no performance or full source-correspondence acceptance.'}
PRODUCTION_EVIDENCE_SHA='208e8965af70807cf8ac35b549019fd571f3f166d2f6ea5d325bc4efbc7e62d1'
GATES40_SHA='b27590ee733ffc32242776a6c94941c59ecf30d0a2f3107ce3de99d842f23a7c'
EVIDENCE160_SHA='cd0e596eeef00ca53643d6fcda4aaec77abe4df7852d64b0c59beae7e7dcf6c1'
EVIDENCE128_SHA='2320a2cc05e1a47837352cba499742de149e342896bcf9e83fb2eadb2af4a8c1'
EVIDENCE176_SHA='cf69f4a9f88cdc86646a5048b3819e7a1dd4cd13c598ccc0b7f41d9d477fb76a'
DATA_RESERVE3824_SHA='b08b8f3b30101b96f54194bf1f02eab3b139cb068416b62990d987da9c8a012f'
def select_profile(root, mode):
 if mode=='core-work10g75-root6g-data3792-active':
  from resource_root112 import selected_profile
  return selected_profile(root)
 if mode=='core-work10g75-data3792':
  from resource_profile105 import selected_profile
  return selected_profile(root)
 if mode=='core-work10g5-data3808':
  from resource_profile098 import selected_profile
  return selected_profile(root)
 if mode=='compiler-build10g-data3808':
  from resource_reserve096 import selected_profile
  return selected_profile(root)
 if mode=='compiler-build10g':
  from resource_profile096 import selected_profile
  return selected_profile(root)
 if mode=='data-reserve3824':
  base_path,base_sha=select_profile(root,'production-evidence176');base=json.loads(read(base_path))
  path=guarded(root/'inputs/profile-data-reserve3824.json');raw=read(path)
  if hashlib.sha256(raw).hexdigest()!=DATA_RESERVE3824_SHA:raise ValueError('DataReserveProfileIdentity')
  selected=json.loads(raw);restored=json.loads(raw)
  for field in ('data_admission_bytes','data_stop_bytes'):
   if selected['limits'][field]!=4009754624:raise ValueError('DataReserveProfileIdentity')
   restored['limits'][field]=base['limits'][field]
  for key in ('record_id','reason'):restored[key]=base[key]
  if restored!=base:raise ValueError('DataReserveProfileIdentity')
  allocation=select_allocation(root,'phase32');amendment=json.loads(read(guarded(root/'inputs/resource-amendment-008.json')))
  if (set(amendment)!={'format','base_profile','next_profile','allocation','only_resource_changes','reason'}
      or amendment.get('format')!='core038.resource-amendment.v8'
      or amendment.get('base_profile')!={'path':'inputs/profile-production-evidence176.json','sha256':base_sha}
      or amendment.get('next_profile')!={'path':'inputs/profile-data-reserve3824.json','sha256':DATA_RESERVE3824_SHA}
      or amendment.get('allocation')!={'path':'inputs/allocation-phase32.json','sha256':hashlib.sha256(read(allocation)).hexdigest()}
      or amendment.get('only_resource_changes')!=[{'field':'limits.'+field,'before':4026531840,'after':4009754624} for field in ('data_admission_bytes','data_stop_bytes')]):raise ValueError('DataReserveAmendmentIdentity')
  return path,DATA_RESERVE3824_SHA
 if mode=='production-evidence176':
  base_path,base_sha=select_profile(root,'production-evidence160');base=json.loads(read(base_path))
  path=guarded(root/'inputs/profile-production-evidence176.json');raw=read(path)
  if hashlib.sha256(raw).hexdigest()!=EVIDENCE176_SHA:raise ValueError('Evidence176ProfileIdentity')
  selected=json.loads(raw);restored=json.loads(raw)
  if selected['limits']['evidence_bytes']!=184549376:raise ValueError('Evidence176ProfileIdentity')
  restored['limits']['evidence_bytes']=base['limits']['evidence_bytes']
  for key in ('record_id','reason'):restored[key]=base[key]
  if restored!=base:raise ValueError('Evidence176ProfileIdentity')
  allocation=select_allocation(root,'phase31');amendment=json.loads(read(guarded(root/'inputs/resource-amendment-007.json')))
  if (set(amendment)!={'format','base_profile','next_profile','allocation','only_resource_change','reason'}
      or amendment.get('format')!='core038.resource-amendment.v7'
      or amendment.get('base_profile')!={'path':'inputs/profile-production-evidence160.json','sha256':base_sha}
      or amendment.get('next_profile')!={'path':'inputs/profile-production-evidence176.json','sha256':EVIDENCE176_SHA}
      or amendment.get('allocation')!={'path':'inputs/allocation-phase31.json','sha256':hashlib.sha256(read(allocation)).hexdigest()}
      or amendment.get('only_resource_change')!={'field':'limits.evidence_bytes','before':167772160,'after':184549376}):raise ValueError('Evidence176AmendmentIdentity')
  return path,EVIDENCE176_SHA
 if mode=='production-evidence160':
  base_path,base_sha=select_profile(root,'production-evidence128');base=json.loads(read(base_path))
  path=guarded(root/'inputs/profile-production-evidence160.json');raw=read(path)
  if hashlib.sha256(raw).hexdigest()!=EVIDENCE160_SHA:raise ValueError('Evidence160ProfileIdentity')
  selected=json.loads(raw);restored=json.loads(raw)
  if selected['limits']['evidence_bytes']!=167772160:raise ValueError('Evidence160ProfileIdentity')
  restored['limits']['evidence_bytes']=base['limits']['evidence_bytes']
  for key in ('record_id','reason'):restored[key]=base[key]
  if restored!=base:raise ValueError('Evidence160ProfileIdentity')
  allocation=select_allocation(root,'phase20');amendment=json.loads(read(guarded(root/'inputs/resource-amendment-006.json')))
  if (set(amendment)!={'format','base_profile','next_profile','allocation','only_resource_change','reason'}
      or amendment.get('format')!='core038.resource-amendment.v6'
      or amendment.get('base_profile')!={'path':'inputs/profile-production-evidence128.json','sha256':base_sha}
      or amendment.get('next_profile')!={'path':'inputs/profile-production-evidence160.json','sha256':EVIDENCE160_SHA}
      or amendment.get('allocation')!={'path':'inputs/allocation-phase20.json','sha256':hashlib.sha256(read(allocation)).hexdigest()}
      or amendment.get('only_resource_change')!={'field':'limits.evidence_bytes','before':134217728,'after':167772160}):raise ValueError('Evidence160AmendmentIdentity')
  return path,EVIDENCE160_SHA
 if mode=='production-evidence128':
  base_path,base_sha=select_profile(root,'production-gates40');base=json.loads(read(base_path))
  path=guarded(root/'inputs/profile-production-evidence128.json');raw=read(path)
  if hashlib.sha256(raw).hexdigest()!=EVIDENCE128_SHA:raise ValueError('Evidence128ProfileIdentity')
  selected=json.loads(raw);restored=json.loads(raw)
  if selected['limits']['evidence_bytes']!=134217728:raise ValueError('Evidence128ProfileIdentity')
  restored['limits']['evidence_bytes']=base['limits']['evidence_bytes']
  for key in ('record_id','reason'):restored[key]=base[key]
  if restored!=base:raise ValueError('Evidence128ProfileIdentity')
  allocation=select_allocation(root,'phase17');amendment=json.loads(read(guarded(root/'inputs/resource-amendment-005.json')))
  if (set(amendment)!={'format','base_profile','next_profile','allocation','only_resource_change','reason'}
      or amendment.get('format')!='core038.resource-amendment.v5'
      or amendment.get('base_profile')!={'path':'inputs/profile-production-gates40.json','sha256':base_sha}
      or amendment.get('next_profile')!={'path':'inputs/profile-production-evidence128.json','sha256':EVIDENCE128_SHA}
      or amendment.get('allocation')!={'path':'inputs/allocation-phase17.json','sha256':hashlib.sha256(read(allocation)).hexdigest()}
      or amendment.get('only_resource_change')!={'field':'limits.evidence_bytes','before':100663296,'after':134217728}):raise ValueError('Evidence128AmendmentIdentity')
  return path,EVIDENCE128_SHA
 if mode=='production-gates40':
  base_path,base_sha=select_profile(root,'production-evidence96');base=json.loads(read(base_path))
  path=guarded(root/'inputs/profile-production-gates40.json');raw=read(path)
  if hashlib.sha256(raw).hexdigest()!=GATES40_SHA:raise ValueError('Gates40ProfileIdentity')
  selected=json.loads(raw);restored=json.loads(raw)
  if selected['limits']['extended_child_seconds']!=2400:raise ValueError('Gates40ProfileIdentity')
  restored['limits']['extended_child_seconds']=base['limits']['extended_child_seconds']
  for key in ('record_id','reason'):restored[key]=base[key]
  if restored!=base:raise ValueError('Gates40ProfileIdentity')
  allocation=select_allocation(root,'phase11');amendment=json.loads(read(guarded(root/'inputs/resource-amendment-004.json')))
  if (set(amendment)!={'format','base_profile','next_profile','allocation','only_resource_change','reason'}
      or amendment.get('format')!='core038.resource-amendment.v4'
      or amendment.get('base_profile')!={'path':'inputs/profile-production-evidence96.json','sha256':base_sha}
      or amendment.get('next_profile')!={'path':'inputs/profile-production-gates40.json','sha256':GATES40_SHA}
      or amendment.get('allocation')!={'path':'inputs/allocation-phase11.json','sha256':hashlib.sha256(read(allocation)).hexdigest()}
      or amendment.get('only_resource_change')!={'field':'limits.extended_child_seconds','before':1800,'after':2400}):raise ValueError('Gates40AmendmentIdentity')
  return path,GATES40_SHA
 if mode=='production-evidence96':
  base_path,base_sha=select_profile(root,'endpoint-release');base=json.loads(read(base_path))
  path=guarded(root/'inputs/profile-production-evidence96.json');raw=read(path)
  if hashlib.sha256(raw).hexdigest()!=PRODUCTION_EVIDENCE_SHA:raise ValueError('ProductionEvidenceProfileIdentity')
  selected=json.loads(raw);restored=json.loads(raw)
  if selected['limits']['evidence_bytes']!=100663296:raise ValueError('ProductionEvidenceProfileIdentity')
  restored['limits']['evidence_bytes']=base['limits']['evidence_bytes']
  for key in ('record_id','reason'):restored[key]=base[key]
  if restored!=base:raise ValueError('ProductionEvidenceProfileIdentity')
  allocation=select_allocation(root,'phase10');amendment=json.loads(read(guarded(root/'inputs/resource-amendment-003.json')))
  if (set(amendment)!={'format','base_profile','next_profile','allocation','only_resource_change','reason'}
      or amendment.get('format')!='core038.resource-amendment.v3'
      or amendment.get('base_profile')!={'path':'inputs/profile-endpoint-release.json','sha256':base_sha}
      or amendment.get('next_profile')!={'path':'inputs/profile-production-evidence96.json','sha256':PRODUCTION_EVIDENCE_SHA}
      or amendment.get('allocation')!={'path':'inputs/allocation-phase10.json','sha256':hashlib.sha256(read(allocation)).hexdigest()}
      or amendment.get('only_resource_change')!={'field':'limits.evidence_bytes','before':67108864,'after':100663296}):raise ValueError('ProductionEvidenceAmendmentIdentity')
  return path,PRODUCTION_EVIDENCE_SHA
 if mode=='endpoint-release':
  base_path,base_sha=select_profile(root,'evidence64');base=json.loads(read(base_path))
  path=guarded(root/'inputs/profile-endpoint-release.json');raw=read(path)
  if hashlib.sha256(raw).hexdigest()!=ENDPOINT_RELEASE_SHA:raise ValueError('EndpointProfileIdentity')
  selected=json.loads(raw);restored=json.loads(raw)
  if selected['native_profile'].get('release')!=ENDPOINT_RELEASE_CONFIG:raise ValueError('EndpointProfileIdentity')
  restored['native_profile'].pop('release')
  for key in ('data_admission_bytes','data_stop_bytes'):
   if selected['limits'].get(key)!=4026531840:raise ValueError('EndpointProfileIdentity')
   restored['limits'][key]=base['limits'][key]
  for key in ('record_id','reason'):restored[key]=base[key]
  if restored!=base:raise ValueError('EndpointProfileIdentity')
  allocation=select_allocation(root,'phase6')
  amendment=json.loads(read(guarded(root/'inputs/resource-amendment-002.json')))
  if (set(amendment)!={'format','base_profile','next_profile','allocation','resource_changes','release_configuration','reason'}
      or amendment.get('format')!='core038.resource-amendment.v2'
      or amendment.get('base_profile')!={'path':'inputs/profile-evidence64.json','sha256':base_sha}
      or amendment.get('next_profile')!={'path':'inputs/profile-endpoint-release.json','sha256':ENDPOINT_RELEASE_SHA}
      or amendment.get('allocation')!={'path':'inputs/allocation-phase6.json','sha256':hashlib.sha256(read(allocation)).hexdigest()}
      or amendment.get('resource_changes')!=[{'field':'limits.'+key,'before':4294967296,'after':4026531840}for key in ('data_admission_bytes','data_stop_bytes')]
      or amendment.get('release_configuration')!=ENDPOINT_RELEASE_CONFIG):raise ValueError('EndpointAmendmentIdentity')
  return path,ENDPOINT_RELEASE_SHA
 base_path=guarded(root/'inputs/profile-qa-opt1.json');base_bytes=read(base_path)
 if hashlib.sha256(base_bytes).hexdigest()!=SHA:raise ValueError('EvidenceProfileIdentity')
 if mode=='standard':return base_path,SHA
 if mode!='evidence64':raise ValueError('UnknownEvidenceProfile')
 path=guarded(root/'inputs/profile-evidence64.json');raw=read(path)
 if hashlib.sha256(raw).hexdigest()!=EVIDENCE64_SHA:raise ValueError('EvidenceProfileIdentity')
 base=json.loads(base_bytes);next_profile=json.loads(raw)
 restored=json.loads(raw);restored['limits']['evidence_bytes']=base['limits']['evidence_bytes']
 for key in ('record_id','reason'):restored[key]=base[key]
 if restored!=base or next_profile['limits']['evidence_bytes']!=67108864:raise ValueError('EvidenceProfileIdentity')
 amendment=json.loads(read(guarded(root/'inputs/resource-amendment-001.json')))
 allocation=read(guarded(root/'inputs/allocation-phase4.json'))
 if (amendment.get('format')!='core038.resource-amendment.v1'
     or amendment.get('base_profile')!={'path':'inputs/profile-qa-opt1.json','sha256':SHA}
     or amendment.get('next_profile')!={'path':'inputs/profile-evidence64.json','sha256':EVIDENCE64_SHA}
     or amendment.get('allocation')!={'path':'inputs/allocation-phase4.json','sha256':hashlib.sha256(allocation).hexdigest()}
     or amendment.get('only_resource_change')!={'field':'limits.evidence_bytes','before':33554432,'after':67108864}):
  raise ValueError('EvidenceAmendmentIdentity')
 return path,EVIDENCE64_SHA
def select_allocation(root, phase):
 initial=guarded(root/'inputs/allocation.json')
 if phase=='phase1':return initial
 if phase not in ('phase2','phase3','phase4','phase5','phase6','phase7','phase8','phase9','phase10','phase11','phase12','phase13','phase14','phase15','phase16','phase17','phase18','phase19','phase20','phase21','phase22','phase23','phase24','phase25','phase26','phase27','phase28','phase29','phase30','phase31','phase32','phase33','phase34','phase35','phase36','phase37','phase38','phase39','phase40','phase41','phase42','phase43','phase44','phase45','phase46','phase47','phase48','phase49','phase50','phase51','phase52','phase53','phase54','phase55','phase56','phase57','phase58','phase59','phase60','phase61','phase62','phase63','phase64','phase65','phase66','phase67','phase68','phase69','phase70','phase71','phase72','phase73','phase74','phase75','phase76','phase77','phase78','phase79','phase80','phase81','phase82','phase83','phase84','phase85','phase86','phase87','phase88','phase89','phase90','phase91','phase92','phase93','phase94','phase95','phase96','phase97','phase98','phase99','phase100','phase101','phase102','phase103','phase104','phase105','phase106','phase107','phase108','phase109','phase110','phase111','phase112','phase113','phase114','phase115','phase116'):raise ValueError('UnknownAllocationPhase')
 predecessor=initial if phase=='phase2' else select_allocation(root,{'phase3':'phase2','phase4':'phase3','phase5':'phase4','phase6':'phase5','phase7':'phase6','phase8':'phase7','phase9':'phase8','phase10':'phase9','phase11':'phase10','phase12':'phase11','phase13':'phase12','phase14':'phase13','phase15':'phase14','phase16':'phase15','phase17':'phase16','phase18':'phase17','phase19':'phase18','phase20':'phase19','phase21':'phase20','phase22':'phase21','phase23':'phase22','phase24':'phase23','phase25':'phase24','phase26':'phase25','phase27':'phase26','phase28':'phase27','phase29':'phase28','phase30':'phase29','phase31':'phase30','phase32':'phase31','phase33':'phase32','phase34':'phase33','phase35':'phase34','phase36':'phase35','phase37':'phase36','phase38':'phase37','phase39':'phase38','phase40':'phase39','phase41':'phase40','phase42':'phase41','phase43':'phase42','phase44':'phase43','phase45':'phase44','phase46':'phase45','phase47':'phase46','phase48':'phase47','phase49':'phase48','phase50':'phase49','phase51':'phase50','phase52':'phase51','phase53':'phase52','phase54':'phase53','phase55':'phase54','phase56':'phase55','phase57':'phase56','phase58':'phase57','phase59':'phase58','phase60':'phase59','phase61':'phase60','phase62':'phase61','phase63':'phase62','phase64':'phase63','phase65':'phase64','phase66':'phase65','phase67':'phase66','phase68':'phase67','phase69':'phase68','phase70':'phase69','phase71':'phase70','phase72':'phase71','phase73':'phase72','phase74':'phase73','phase75':'phase74','phase76':'phase75','phase77':'phase76','phase78':'phase77','phase79':'phase78','phase80':'phase79','phase81':'phase80','phase82':'phase81','phase83':'phase82','phase84':'phase83','phase85':'phase84','phase86':'phase85','phase87':'phase86','phase88':'phase87','phase89':'phase88','phase90':'phase89','phase91':'phase90','phase92':'phase91','phase93':'phase92','phase94':'phase93','phase95':'phase94','phase96':'phase95','phase97':'phase96','phase98':'phase97','phase99':'phase98','phase100':'phase99','phase101':'phase100','phase102':'phase101','phase103':'phase102','phase104':'phase103','phase105':'phase104','phase106':'phase105','phase107':'phase106','phase108':'phase107','phase109':'phase108','phase110':'phase109','phase111':'phase110','phase112':'phase111','phase113':'phase112','phase114':'phase113','phase115':'phase114','phase116':'phase115'}[phase])
 previous=read(predecessor);base=json.loads(previous)
 selected=guarded(root/'inputs'/('allocation-'+phase+'.json'));next_allocation=json.loads(read(selected))
 clock_keys=('goal_created_utc_seconds','clock_sample_monotonic_ns','clock_sample_utc_ns','boot_id','repair_cap_seconds')
 if (next_allocation.get('format')!='core038.allocation.'+phase+'.v1'
     or next_allocation.get('predecessor')!={'path':str(predecessor.relative_to(root)),'sha256':hashlib.sha256(previous).hexdigest()}
     or any(next_allocation.get(key)!=base.get(key) for key in clock_keys)
     or next_allocation.get('phase_extension_seconds')!=7200
     or next_allocation.get('engineering_cap_seconds')!=base['engineering_cap_seconds']+7200
     or set(next_allocation)!=set(base)|{'phase_extension_seconds','predecessor'}):
  raise ValueError('PhaseAllocationIdentity')
 return selected

def main(*, qa075=False, supervisor_frame=None):
 phase='phase1'
 if len(sys.argv)>1 and sys.argv[1].startswith('--phase'):
  if sys.argv[1] not in ('--phase2','--phase3','--phase4','--phase5','--phase6','--phase7','--phase8','--phase9','--phase10','--phase11','--phase12','--phase13','--phase14','--phase15','--phase16','--phase17','--phase18','--phase19','--phase20','--phase21','--phase22','--phase23','--phase24','--phase25','--phase26','--phase27','--phase28','--phase29','--phase30','--phase31','--phase32','--phase33','--phase34','--phase35','--phase36','--phase37','--phase38','--phase39','--phase40','--phase41','--phase42','--phase43','--phase44','--phase45','--phase46','--phase47','--phase48','--phase49','--phase50','--phase51','--phase52','--phase53','--phase54','--phase55','--phase56','--phase57','--phase58','--phase59','--phase60','--phase61','--phase62','--phase63','--phase64','--phase65','--phase66','--phase67','--phase68','--phase69','--phase70','--phase71','--phase72','--phase73','--phase74','--phase75','--phase76','--phase77','--phase78','--phase79','--phase80','--phase81','--phase82','--phase83','--phase84','--phase85','--phase86','--phase87','--phase88','--phase89','--phase90','--phase91','--phase92','--phase93','--phase94','--phase95','--phase96','--phase97','--phase98','--phase99','--phase100','--phase101','--phase102','--phase103','--phase104','--phase105','--phase106','--phase107','--phase108','--phase109','--phase110','--phase111','--phase112','--phase113','--phase114','--phase115','--phase116'):raise ValueError('UnknownAllocationPhase')
  phase=sys.argv.pop(1)[2:]
 evidence_mode='standard'
 if len(sys.argv)>1 and sys.argv[1]=='--core-work10g75-root6g-data3792-active':
  sys.argv.pop(1);evidence_mode='core-work10g75-root6g-data3792-active'
 elif len(sys.argv)>1 and sys.argv[1]=='--core-work10g75-data3792':
  sys.argv.pop(1);evidence_mode='core-work10g75-data3792'
 elif len(sys.argv)>1 and sys.argv[1]=='--core-work10g5-data3808':
  sys.argv.pop(1);evidence_mode='core-work10g5-data3808'
 elif len(sys.argv)>1 and sys.argv[1]=='--compiler-build10g-data3808':
  sys.argv.pop(1);evidence_mode='compiler-build10g-data3808'
 elif len(sys.argv)>1 and sys.argv[1]=='--compiler-build10g':
  sys.argv.pop(1);evidence_mode='compiler-build10g'
 elif len(sys.argv)>1 and sys.argv[1]=='--data-reserve3824':
  sys.argv.pop(1);evidence_mode='data-reserve3824'
 elif len(sys.argv)>1 and sys.argv[1]=='--production-evidence176':
  sys.argv.pop(1);evidence_mode='production-evidence176'
 elif len(sys.argv)>1 and sys.argv[1]=='--evidence64':
  sys.argv.pop(1);evidence_mode='evidence64'
 elif len(sys.argv)>1 and sys.argv[1]=='--production-evidence160':
  sys.argv.pop(1);evidence_mode='production-evidence160'
 elif len(sys.argv)>1 and sys.argv[1]=='--production-evidence128':
  sys.argv.pop(1);evidence_mode='production-evidence128'
 elif len(sys.argv)>1 and sys.argv[1]=='--production-gates40':
  sys.argv.pop(1);evidence_mode='production-gates40'
 elif len(sys.argv)>1 and sys.argv[1]=='--production-evidence96':
  sys.argv.pop(1);evidence_mode='production-evidence96'
 elif len(sys.argv)>1 and sys.argv[1]=='--endpoint-release':
  sys.argv.pop(1);evidence_mode='endpoint-release'
 if len(sys.argv)<3:raise ValueError('RunArguments')
 profile_path,profile_sha=select_profile(F,evidence_mode)
 allocation=select_allocation(F,phase)
 allocation_bytes=read(allocation)
 allocation_ref={'path':str(allocation.relative_to(R)),'bytes':len(allocation_bytes),'sha256':hashlib.sha256(allocation_bytes).hexdigest(),'phase':phase}
 name=sys.argv[1]
 if not name.replace('-','').isalnum():raise ValueError('RunName')
 if supervisor_frame is not None:
  from supervisor_capture079 import verify_capture
  verify_capture(name,supervisor_frame)
 tools=json.loads(read(F/'inputs/tools.json')); native=tools['native']
 for item in native.values():
  path=guard_owned_path(Path(item['path']));resolved=guarded(path.resolve())
  if resolved.stat().st_size>512*1024**2:raise ValueError('ToolBinaryLimit')
  h=hashlib.sha256()
  with resolved.open('rb') as f:
   for block in iter(lambda:f.read(65536),b''):h.update(block)
  if h.hexdigest()!=item['sha256']:raise ValueError('NativeToolIdentity')
 env=dict(tools['analysis_environment'])
 env.pop('LD_LIBRARY_PATH',None);env.pop('CHARON_CACHE_DIR',None);env.pop('CHARON_TOOLCHAIN_IS_IN_PATH',None)
 schema='/nix/store/15120b86w96z11g40jksih7vmr49pqzb-python3-3.13.15-env/bin'
 base=env['PATH'].split(':')[2:]
 env.update(PATH=':'.join([schema,str(Path(native['rustc']['path']).parent),str(Path(native['cargo']['path']).parent),'/nix/store/r18v8s4xdj0qz2xxrm9fxij5xfi9galp-coreutils-full-9.11/bin']+base+os.environ.get('PATH','').split(':')),RUSTC=native['rustc']['path'],CARGO_HOME=str(P/'cargo-home'),CARGO_TARGET_DIR=str(P/'target'),TMPDIR=str(P/'tmp'),PYTHONDONTWRITEBYTECODE='1',RUST_TEST_THREADS='1',BEHAVIOR_BIN=str(P/'target/debug/behavior'),BEHAVIOR_COMMAND_DEMO_BIN=str(P/'target/consumer/debug/examples/durable_commands'),LC_ALL='C.UTF-8',CARGO_PROFILE_DEV_OPT_LEVEL='1',CARGO_PROFILE_TEST_OPT_LEVEL='1',CARGO_PROFILE_DEV_OVERFLOW_CHECKS='true',CARGO_PROFILE_TEST_OVERFLOW_CHECKS='true',CARGO_PROFILE_DEV_DEBUG_ASSERTIONS='true',CARGO_PROFILE_TEST_DEBUG_ASSERTIONS='true')
 qa_configuration=None
 if qa075:
  from qa_config075 import configure
  qa_configuration=configure(env,native)
 runner=GateRunner37(profile_path=profile_path,expected_sha=profile_sha,allocation_path=allocation)
 runner.control_paths=(F,R/'docs/production.md',R/'scripts/check-boundary.sh',R/'scripts/tests/test_check_boundary.sh',R/'crates/behavior-cli/src/lib.rs',R/'crates/behavior-cli/tests/cli_delivery.rs')
 if any('inputs/model_gate.py' in str(arg) for arg in sys.argv[2:]):
  proof_tools=json.loads(read(F/'inputs/semantic-model-tools.json'))
  checker_paths=[]
  for ref in proof_tools['checker_sources']:
   path=guarded(R/ref['path']);data=read(path)
   if len(data)!=ref['bytes'] or hashlib.sha256(data).hexdigest()!=ref['sha256']:raise ValueError('ModelCheckerSourceIdentity')
   checker_paths.append(path)
  runner.control_paths=(*runner.control_paths,*checker_paths)
 # Bind the actual allowed production source tree and changed/untracked CLI test.
 # These explicit index paths exclude all historical experimental artifacts.
 paths=subprocess.check_output(['/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git','ls-files','-z','--','crates','scripts','consumer','tests','schema','.github','api','.cargo','ARCHITECTURE.md','README.md','rustfmt.toml','.rustfmt.toml','rust-toolchain.toml','Cargo.toml','Cargo.lock'],cwd=R).decode().split('\0')
 paths=[x for x in paths if x]+['crates/behavior-cli/tests/cli_delivery.rs']
 for rel in ['crates/behavior-store/src/store/session.rs','crates/behavior-store/tests/session_protocol.rs','consumer/tests/session.rs','crates/behavior-store/src/journal.rs','crates/behavior-store/tests/journal_backend.rs','crates/behavior-store/src/recovery.rs','crates/behavior-core/tests/invocation_recovery.rs','docs/production.md']:
  if guarded(R/rel).exists():paths.append(rel)
 refs=collect(R,sorted(set(paths)))
 manifest=retain(F/'evidence',refs)
 subject=F/'evidence'/(name+'-subject.json')
 subject_data=(json.dumps({'format':'core038.native-quality-subject.v2','git_commit':subprocess.check_output(['/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git','rev-parse','HEAD'],cwd=R).decode().strip(),'controller_sha256':hashlib.sha256(read(Path(__file__))).hexdigest(),'allocation':allocation_ref,'profile_sha256':profile_sha,'profile_path':str(profile_path.relative_to(R)),'resource_amendment':('inputs/resource-amendment-013.json' if evidence_mode=='core-work10g75-root6g-data3792-active' else 'inputs/resource-amendment-012.json' if evidence_mode=='core-work10g75-data3792' else 'inputs/resource-amendment-011.json' if evidence_mode=='core-work10g5-data3808' else 'inputs/resource-amendment-010.json' if evidence_mode=='compiler-build10g-data3808' else 'inputs/resource-amendment-009.json' if evidence_mode=='compiler-build10g' else 'inputs/resource-amendment-008.json' if evidence_mode=='data-reserve3824' else 'inputs/resource-amendment-007.json' if evidence_mode=='production-evidence176' else 'inputs/resource-amendment-006.json' if evidence_mode=='production-evidence160' else 'inputs/resource-amendment-005.json' if evidence_mode=='production-evidence128' else 'inputs/resource-amendment-004.json' if evidence_mode=='production-gates40' else 'inputs/resource-amendment-003.json' if evidence_mode=='production-evidence96' else 'inputs/resource-amendment-002.json' if evidence_mode=='endpoint-release' else ('inputs/resource-amendment-001.json' if evidence_mode=='evidence64' else None)),'files_manifest':{'root_id':'work',**manifest},'source_freeze':'Exclusive native source ownership; F/CLI controls monitored; complete native inputs hashed before and after the closed child tree.','argv':sys.argv[2:],'environment':env,**({'qa_configuration':qa_configuration} if qa_configuration else {}),**({'supervisor_frame':supervisor_frame} if supervisor_frame is not None else {})},sort_keys=True)+'\n').encode()
 if guarded(subject).exists():raise ValueError('SubjectAlreadyExists')
 guarded(subject).write_bytes(subject_data)
 ref={'root_id':'work','path':subject.name,'bytes':len(subject_data),'sha256':hashlib.sha256(subject_data).hexdigest()}
 result=runner.run(sys.argv[2:],F/'evidence'/name,env=env,wall_seconds=json.loads(read(profile_path))['limits']['extended_child_seconds'],child_kind='extended',file_limit_bytes=1024**3,incremental_storage=False,source_subject_ref=ref)
 if not result.get('tree_empty') or not result.get('group_empty'):raise ValueError('UnclosedNativeTree')
 source_error=None
 try:
  verify(R,F/'evidence',manifest)
  if supervisor_frame is not None:verify_capture(name,supervisor_frame)
 except (OSError,ValueError) as error:source_error=type(error).__name__+': '+str(error)
 check={'format':'core038.native-source-after.v1','run':name,'manifest':manifest,'source_unchanged':source_error is None,'error':source_error}
 after=guarded(F/'evidence'/(name+'-source-after.json'))
 if after.exists():raise ValueError('SourceAfterAlreadyExists')
 after.write_text(json.dumps(check,sort_keys=True)+'\n')
 print(json.dumps({**{k:result.get(k) for k in ('exit_code','stop_reason','tree_empty','group_empty','wall_ns','outcome')},'source_unchanged':source_error is None},sort_keys=True))
 if source_error is not None:raise ValueError('NativeSourceAfterMismatch: '+source_error)
if __name__=='__main__':main()
