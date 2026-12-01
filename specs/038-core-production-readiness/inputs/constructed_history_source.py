"""Check the complete Store source frame around one existing-memo call."""
import hashlib,json,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
sys.path[:0]=[str(R/'experiments/kernel037')]
from runner import read,guarded
sha=lambda b:hashlib.sha256(b).hexdigest()
parent='4cf5bd16350f9c28b1c3e01dd83cc9f9c25837fb'
git='/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git'
paths=['crates/behavior-store/src/store.rs','crates/behavior-store/tests/history_identity_reuse.rs']
old=[];new=[];sources=[]
for path in paths:
 p=guarded(R/path);a=subprocess.check_output([git,'show',parent+':'+path],cwd=R);b=read(p)
 old.append(a);new.append(b);sources.append({'path':path,'old_bytes':len(a),'old_sha256':sha(a),'new_bytes':len(b),'new_sha256':sha(b)})
before=b'        let record_id = record.hash()?;'
after=(b'        // Retain only the pure digest of this complete immutable event. Later\n'
       b'        // history queries still acquire and compare actual backend records.\n'
       b'        let record_id = self.retained_record_hash(record.clone())?;')
assert new[0].count(after)==1 and new[0].replace(after,before,1)==old[0]
start=new[1].index(b'#[test]\n#[cfg(feature = "validation-work")]\nfn freshly_committed_identity_keeps_fresh_reads_without_rehashing_the_same_event()')
end=new[1].index(b'#[test]\nfn independent_writer_changes_the_exact_cached_history()',start)
assert new[1][:start]+new[1][end:]==old[1]
result={'format':'core038.constructed-history-source-frame.v1','source_parent':parent,'sources':sources,
 'store_frame':'The complete Store source is byte-identical to the parent after replacing this one memo call and its two comment lines with the original direct hash call. Existing memo, fresh history reads/checks, backend_mut invalidation, authority and publication bodies are unchanged.',
 'test_frame':'The complete integration test source is unchanged after removing the single new feature-enabled test. It checks both formats at three positions with complete expected identities and exact fresh-read counts.',
 'scope':'Exact source transformation/frame evidence only. Successful full-input pure-result reuse uses the existing memo contract; no native/compiler/library/heap adequacy or whole P1-P8 proof follows.',
 'controller_sha256':sha(read(guarded(Path(__file__)))),'whole_product_complete':False}
p=guarded(E/'constructed-history-source-001.json');assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'store_frame_exact':True,'test_frame_exact':True,'whole_product_complete':False}))
