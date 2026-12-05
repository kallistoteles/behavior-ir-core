"""Retain complete dependency/profile diagnostics using the unchanged089 codec.

No compiler/Core authority follows from this recorder; complete orchestration
unit/test-first qualification remains incomplete.
"""
import hashlib,json,os,resource,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');S=P/'packet096-source001'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from phase_profile_logic import require_closed
from source_manifest import verify
from research_packet089 import bundle,verify_bundle
from retention_io068 import sync_retained
sha=lambda b:hashlib.sha256(b).hexdigest()
RUNS=['toolchain096-dependencies001','toolchain096-bootstrap001']

def main():
 assert not guarded(P/'active-tree.json').exists();guarded(S).mkdir(mode=0o700,exist_ok=False)
 names=['record_packet096.py','research_packet089.py','test_research_packet089.py'];captured={n:read(F/'inputs'/n) for n in names}
 for n,b in captured.items():guarded(S/n).write_bytes(b)
 guarded(S/'source-before.json').write_text(json.dumps({n:sha(b) for n,b in captured.items()})+'\n');sync_retained([S/n for n in names]+[S/'source-before.json'],[S,P])
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 for k,v in [(resource.RLIMIT_AS,1024**3),(resource.RLIMIT_CPU,180),(resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,8*1024**2)]:resource.setrlimit(k,(v,v))
 a=select_allocation(F,'phase67');allocation_check(a);p,d=select_profile(F,'compiler-build10g-data3808');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
 quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
 payload={};bundles=[];closures=[]
 def archive(label,rows):
  for i in range(0,len(rows),32):
   chunk=rows[i:i+32];name='toolchain096-'+label+'-'+str(i//32).zfill(3)+'.tar.xz';raw=bundle(chunk);assert verify_bundle(raw,chunk)==len(chunk);payload[name]=raw
   bundles.append(dict(path=name,members=[dict(path=n,bytes=len(b),sha256=sha(b)) for n,b in chunk]))
 def flat(root):
  rows=[]
  for path in sorted(guarded(root).iterdir()):
   if path.name in {'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'} or 'cleanup126' in path.name:raise ValueError('ProtectedPacketName')
   if path.suffix not in {'.py','.json','.txt','.md'}:continue
   if path.is_file():rows.append((path.name,read(path)))
  return rows
 for run in RUNS:
  receipt=read(E/run/'receipt.json');after=read(E/(run+'-source-after.json'));require_closed(json.loads(receipt),json.loads(after),{0})
  closures.append(dict(run=run,worker_exit=0,receipt_sha256=sha(receipt),source_after_sha256=sha(after)))
  subject=read(E/(run+'-subject.json'));ref=json.loads(receipt)['source_subject_ref'];assert ref['path']==run+'-subject.json' and (len(subject),sha(subject))==(ref['bytes'],ref['sha256'])
  rows=[('receipt.json',receipt),('source-after.json',after),('subject.json',subject),('stdout.txt',read(E/run/'stdout.txt')),('stderr.txt',read(E/run/'stderr.txt'))]
  rows += [('source-context/'+n,b) for n,b in flat(E/run/'source-context')]
  root=guarded(E/(run+'-supervisor-source-before'));raw=read(root/'index.json');frame=json.loads(raw);assert frame['run']==run and len(frame['files'])==7;rows.append(('supervisor-source-before/index.json',raw))
  for item in frame['files']:
   assert '/' not in item['copy'] and item['copy'].endswith('.py')
   raw=read(root/item['copy']);assert (len(raw),sha(raw))==(item['bytes'],item['sha256']);rows.append(('supervisor-source-before/'+item['copy'],raw))
  archive(run+'-closure',rows)
  work=P/run;rows=flat(work);sources=json.loads(read(work/'source-before.json'))
  for n,digest in sources.items():assert sha(read(work/n))==digest
  if run=='toolchain096-bootstrap001':rows.append(('source/Hello096.ml',read(work/'source/Hello096.ml')))
  archive(run+'-inputs-results',rows)
 for name in ['toolchain096-dependency-controls001','compiler-profile096-controls001','compiler-reserve096-controls001','cache-metadata096001']:
  archive(name,flat(P/name))
 archive('phase67',flat(P/'allocation-phase67-source001')+[('admission.json',read(E/'allocation-phase67-admission001.json')),('allocation-phase67.json',read(F/'inputs/allocation-phase67.json'))])
 archive('resource-admissions',[(n,read(E/n)) for n in ['compiler-profile096-admission001.json','compiler-reserve096-admission001.json']])
 archive('prior-sdk-cost-basis',[(n,read(P/'toolchain095-bootstrap001'/n)) for n in ['installed-metadata.json','result.json']])
 for name in ['closed-reading-copies096001','closed-reading-copies096002','closed-reading-copies096003','closed-reading-copies096004']:
  rows=flat(P/name)
  if name in ['closed-reading-copies096002','closed-reading-copies096003']:
   rows += [('public/'+name+suffix,read(E/(name+suffix))) for suffix in ['-plan.json.gz','-result.json']]
   rows.append(('public/RESTORE-'+name+'.md',read(E/('RESTORE-'+name+'.md'))))
  archive(name+'-custody',rows)
 boot=json.loads(read(P/'toolchain096-bootstrap001/result.json'));assert boot['status']=='private_sdk_operational' and boot['paths']==53 and boot['nar_bytes']==921585688 and boot['payload_contents_verified'] and boot['bytecode_compile_and_run']
 cost=json.loads(read(P/'toolchain096-dependencies001/incremental-cost.json'));assert cost['additional_paths']==44 and cost['additional_nar_bytes']==495882336 and cost['existing_private_sdk_paths']==9
 assert read(P/'toolchain096-bootstrap001/run-bytecode.stdout.txt')==b'core038-ocaml-bootstrap\n'
 for root,redfile,greenfile,count in [('toolchain096-dependency-controls001','red.json','green.json',6),('compiler-profile096-controls001','red002.json','green.json',10),('compiler-reserve096-controls001','red.json','green.json',10)]:
  red=json.loads(read(P/root/redfile));green=json.loads(read(P/root/greenfile));assert red['exit_code']==1 and green['exit_code']==0 and green['tests']==count
  test=next(n for n in green['source_hashes'] if n.startswith('test_'));assert red['test_sha256']==green['source_hashes'][test]
 assessment=dict(format='core038.toolchain096-assessment.v1',closures=closures,bundles=bundles,sdk=boot,incremental_nar_cost=dict(existing_paths=9,additional_paths=44,additional_nar_bytes=495882336),resource_amendments=['009:three storage ceilings','010:two Data free floors'],phase67_cumulative_seconds=504000,controls=dict(dependency_selector=6,profile009=10,profile010=10,phase67=6,scope='Actual missing-selector/module reds with full logs; reserve010 candidate001 also fails two positive controls before correcting a stale allocation-reference path. All candidate sources/logs retained. Whole orchestration incomplete.'),private_payloads='Both complete private Nix stores remain private. Public packet contains complete source, command streams, graph metadata, controls, resource and custody records, not SDK binary payloads.',remaining='Core absent; menhirLib already installed transitively. Custom Visitors20260520/hash0.1.5/easy_logging, C compiler, pinned sources, library discovery/build configuration and complete Aeneas compatibility remain open.',retention_gaps='Failed096001/096004 terminal exceptions were visible in tool transcripts, but no contemporaneous private exception-log files were written. Preserved controller sources and preparation state are not reconstructed exception logs. Both failed before copying/unlinking/Data writes.',whole_orchestration_qualification='incomplete',native_baseline=quality['files_manifest'],production_source_changed=False,scope='Operational separate dependency SDK plus prospective reviewed resources only. No rebuilt Aeneas, new native Core theorem, runtime speedup, release adoption or production acceptance.',whole_product_complete=False)
 payload['toolchain096-assessment.json']=(json.dumps(assessment,indent=2)+'\n').encode()
 total=sum(len(b) for b in payload.values());usage,free=observe(g);block=os.statvfs(E).f_frsize
 growth=dict(cache_growth=1024**2,temporary_growth=0,evidence_growth=total+32768,data_growth=sum(((len(b)+block-1)//block)*block for b in payload.values())+32768)
 guarded(S/'candidate-preflight.json').write_text(json.dumps(dict(files=len(payload),public_bytes=total,usage=usage,free=free,projection=growth))+'\n');admit(g.limits,usage,free,**growth)
 plan=dict(format='core038.research-packet096.v1',source_before_sha256={n:sha(b) for n,b in captured.items()},usage=usage,free=free,projection=growth,payloads=[dict(path=n,bytes=len(b),sha256=sha(b)) for n,b in payload.items()],whole_product_complete=False)
 guarded(S/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');sync_retained([S/'plan.json'],[S])
 for n,b in payload.items():
  with guarded(E/n).open('xb') as output:output.write(b)
  assert read(E/n)==b
 for n,b in captured.items():assert read(F/'inputs'/n)==b
 verify(R,E,quality['files_manifest']);sync_retained([E/n for n in payload],[E])
 report=dict(files=len(payload),public_bytes=total,archives=len(bundles),members=sum(len(b['members']) for b in bundles),source_unchanged=True,whole_product_complete=False)
 guarded(S/'result.json').write_text(json.dumps(report,indent=2)+'\n');sync_retained([S/'result.json'],[S]);print(json.dumps(report))

if __name__=='__main__':main()
