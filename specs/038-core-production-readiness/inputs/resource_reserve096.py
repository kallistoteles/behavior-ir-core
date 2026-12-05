"""Explicit sixteen-MiB Data reserve amendment; other limits and all usage retained.

The pure frame validator takes an already hash-verified decoded base profile.
Selection binds both raw profiles, the amendment and original allocation identity.
"""
import copy,hashlib,json
from runner import read,guarded
BASE_SHA='917c33b42095c1faa43f17208a382de3306433dacd8acf189b1c93b3c17cf8c2'
PROFILE_SHA='d1d058ebf42e76aff14adbb51962f769554afbfa350f27c8be32957797034e06'
AMENDMENT_SHA='182bf674151f06d04804a5869bef0b54ef4e37ed7facd7f49843966657370924'
ALLOCATION_SHA='9b88109a455128697db954cb7d153479f976d5f72005059a053af055f62caf70'
CHANGES={'data_admission_bytes':(4009754624,3992977408),
 'data_stop_bytes':(4009754624,3992977408)}

def canonical(value):
 return json.dumps(value,sort_keys=True,allow_nan=False,separators=(',',':'))

def validate_extension(base,candidate,amendment):
 try:
  if candidate['record_id']!='core038-compiler-build10g-data3808' or not isinstance(candidate['reason'],str) or not candidate['reason']:
   raise ValueError('CompilerProfileContext')
  restored=copy.deepcopy(candidate)
  for field,(before,after) in CHANGES.items():
   if type(base['limits'][field]) is not int or base['limits'][field]!=before or type(candidate['limits'][field]) is not int or candidate['limits'][field]!=after:
    raise ValueError('CompilerProfileCeiling')
   restored['limits'][field]=before
  for field in ('record_id','reason'):restored[field]=base[field]
  if canonical(restored)!=canonical(base):raise ValueError('CompilerProfileFrame')
  expected=dict(format='core038.resource-amendment.v10',
   base_profile=dict(path='inputs/profile-compiler-build10g.json',sha256=BASE_SHA),
   next_profile=dict(path='inputs/profile-compiler-build10g-data3808.json',sha256=PROFILE_SHA),
   allocation=dict(path='inputs/allocation-phase67.json',sha256=ALLOCATION_SHA),
   only_resource_changes=[dict(field='limits.'+name,before=before,after=after) for name,(before,after) in CHANGES.items()],reason=candidate['reason'])
  if canonical(amendment)!=canonical(expected):raise ValueError('CompilerProfileAmendment')
 except (KeyError,TypeError) as error:raise ValueError('CompilerProfileSchema') from error

def selected_profile(root):
 from run import select_profile,select_allocation
 base_path,base_sha=select_profile(root,'compiler-build10g');base_raw=read(base_path)
 path=guarded(root/'inputs/profile-compiler-build10g-data3808.json');raw=read(path)
 amended=read(guarded(root/'inputs/resource-amendment-010.json'))
 allocation=read(select_allocation(root,'phase67'))
 sha=lambda b:hashlib.sha256(b).hexdigest()
 if (base_sha!=BASE_SHA or sha(base_raw)!=BASE_SHA or sha(raw)!=PROFILE_SHA
     or sha(amended)!=AMENDMENT_SHA or sha(allocation)!=ALLOCATION_SHA):
  raise ValueError('CompilerProfileIdentity')
 validate_extension(json.loads(base_raw),json.loads(raw),json.loads(amended))
 return path,PROFILE_SHA
