"""Explicit compiler build capacity; all existing usage and old limits retained.

The pure frame validator takes an already hash-verified decoded base profile.
Selection binds both raw profiles, the amendment and original allocation identity.
"""
import copy,hashlib,json
from runner import read,guarded
BASE_SHA='b08b8f3b30101b96f54194bf1f02eab3b139cb068416b62990d987da9c8a012f'
PROFILE_SHA='917c33b42095c1faa43f17208a382de3306433dacd8acf189b1c93b3c17cf8c2'
AMENDMENT_SHA='8bba86f64df6c7c46de1e98e8e7e04680b8cb45d1a43318129ebd1326ba1be5b'
ALLOCATION_SHA='23d2856a06dd1f6ec5bd9bf81f5065340bdea3a709421ab887fa70e572d88b87'
CHANGES={'cache_bytes':(8589934592,10737418240),
 'temporary_bytes':(1073741824,1207959552),
 'combined_bytes':(10737418240,13019119616)}

def canonical(value):
 return json.dumps(value,sort_keys=True,allow_nan=False,separators=(',',':'))

def validate_extension(base,candidate,amendment):
 try:
  if candidate['record_id']!='core038-compiler-build10g' or not isinstance(candidate['reason'],str) or not candidate['reason']:
   raise ValueError('CompilerProfileContext')
  restored=copy.deepcopy(candidate)
  for field,(before,after) in CHANGES.items():
   if type(base['limits'][field]) is not int or base['limits'][field]!=before or type(candidate['limits'][field]) is not int or candidate['limits'][field]!=after:
    raise ValueError('CompilerProfileCeiling')
   restored['limits'][field]=before
  for field in ('record_id','reason'):restored[field]=base[field]
  if canonical(restored)!=canonical(base):raise ValueError('CompilerProfileFrame')
  expected=dict(format='core038.resource-amendment.v9',
   base_profile=dict(path='inputs/profile-data-reserve3824.json',sha256=BASE_SHA),
   next_profile=dict(path='inputs/profile-compiler-build10g.json',sha256=PROFILE_SHA),
   allocation=dict(path='inputs/allocation-phase66.json',sha256=ALLOCATION_SHA),
   only_resource_changes=[dict(field='limits.'+name,before=before,after=after) for name,(before,after) in CHANGES.items()],reason=candidate['reason'])
  if canonical(amendment)!=canonical(expected):raise ValueError('CompilerProfileAmendment')
 except (KeyError,TypeError) as error:raise ValueError('CompilerProfileSchema') from error

def selected_profile(root):
 from run import select_profile,select_allocation
 base_path,base_sha=select_profile(root,'data-reserve3824');base_raw=read(base_path)
 path=guarded(root/'inputs/profile-compiler-build10g.json');raw=read(path)
 amended=read(guarded(root/'inputs/resource-amendment-009.json'))
 allocation=read(select_allocation(root,'phase66'))
 sha=lambda b:hashlib.sha256(b).hexdigest()
 if (base_sha!=BASE_SHA or sha(base_raw)!=BASE_SHA or sha(raw)!=PROFILE_SHA
     or sha(amended)!=AMENDMENT_SHA or sha(allocation)!=ALLOCATION_SHA):
  raise ValueError('CompilerProfileIdentity')
 validate_extension(json.loads(base_raw),json.loads(raw),json.loads(amended))
 return path,PROFILE_SHA
