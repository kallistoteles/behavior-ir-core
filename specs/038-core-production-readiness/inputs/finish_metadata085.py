"""Finish the recorded partial retirement only after complete transport and alias checks."""
import hashlib,json,os,resource,stat,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from preserve_failed_graph083 import verify_transport
from admission_native081 import checked_file
from retention_io068 import sync_retained
sha=lambda raw:hashlib.sha256(raw).hexdigest()

def main():
 assert not guarded(P/'active-tree.json').exists()
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 for key,ceiling in [(resource.RLIMIT_AS,1024**3),(resource.RLIMIT_CPU,120),(resource.RLIMIT_FSIZE,32*1024**2),(resource.RLIMIT_CORE,0)]:resource.setrlimit(key,(ceiling,ceiling))
 allocation=select_allocation(F,'phase60');allocation_check(allocation)
 profile,digest=select_profile(F,'data-reserve3824');gate=GateRunner37(profile_path=profile,expected_sha=digest,allocation_path=allocation);gate.control_paths=(F,)
 usage,free=observe(gate);growth=dict(cache_growth=16*1024**2,temporary_growth=0,evidence_growth=16*1024,data_growth=16*1024);admit(gate.limits,usage,free,**growth)
 stage=guarded(P/'successful-metadata085-preservation002');plan_raw=read(stage/'plan.json');plan=json.loads(plan_raw)
 assert read(E/'successful-metadata085-preservation002.json')==plan_raw
 temporary=guarded(Path(plan['temporary_transport']));final=guarded(Path(plan['transport']))
 assert checked_file(temporary,16*1024**2)==dict(path=str(temporary),bytes=plan['transport_bytes'],sha256=plan['transport_sha256'])
 verify_transport(temporary,plan['rows'],compare_originals=False)
 rows=plan['rows'];assert len(rows)==3
 out=P/'typing-target/x86_64-unknown-linux-gnu/debug/build/behavior-core/c27209ba30f9e0e1/out'
 assert [row['path'] for row in rows]==[str(out/'libbehavior_core-c27209ba30f9e0e1.rmeta'),str(out/'libbehavior_core-c27209ba30f9e0e1.rlib'),str(P/'typing-target/x86_64-unknown-linux-gnu/debug/libbehavior_core.rlib')]
 for row in rows[:2]:assert not guarded(Path(row['path'])).exists()
 remaining=guarded(Path(rows[2]['path']));info=remaining.lstat();row=rows[2]
 assert (info.st_dev,info.st_ino,info.st_size,info.st_nlink,stat.S_IMODE(info.st_mode),info.st_uid,info.st_gid,info.st_mtime_ns)==(row['device'],row['inode'],row['bytes'],1,row['mode'],row['uid'],row['gid'],row['mtime_ns'])
 assert checked_file(remaining,32*1024**2)=={key:row[key] for key in ['path','bytes','sha256']}
 assert not final.exists()
 report=dict(format='core038.metadata085-partial-retirement-repair.v1',original_attempt='successful-metadata085-preservation002',
  original_failure='Per-name validation and unlink shared one loop. Removing the first rlib alias changed the later alias link count.',
  original_failure_preserved=True,two_prior_absences_verified=True,remaining_alias_links=1,remaining_alias_identity_verified=True,
  complete_archive_verified_before_final_unlink=True,archive=str(final),archive_sha256=plan['transport_sha256'],
  regression_tests='inputs/test_retire_links085.py',future_validation_precedes_all_unlinks=True,
  all_original_bytes_retained=True,unique_raw_bytes=plan['unique_raw_bytes'],whole_product_complete=False)
 guarded(stage/'finish-controller.py').write_bytes(read(Path(__file__)))
 guarded(stage/'finish-preflight.json').write_text(json.dumps(dict(usage=usage,free=free,projection=growth))+'\n')
 guarded(stage/'finish-plan.json').write_text(json.dumps(report,indent=2)+'\n')
 sync_retained([temporary,stage/'plan.json',stage/'finish-controller.py',stage/'finish-plan.json',stage/'finish-preflight.json'],[stage,P/'tmp'])
 remaining.unlink();sync_retained([],[remaining.parent,out])
 os.replace(temporary,final);verify_transport(final,rows,compare_originals=False)
 usage_after,free_after=observe(gate);report.update(usage_after=usage_after,free_after=free_after,complete_archive_bytes=final.stat().st_size)
 public=guarded(E/'successful-metadata085-preservation002-result.json');public.write_text(json.dumps(report,indent=2)+'\n')
 guarded(stage/'finish-result.json').write_bytes(read(public));sync_retained([final,public,stage/'finish-result.json'],[stage,E,P/'tmp'])
 print(json.dumps(report))
if __name__=='__main__':main()
