"""Bind exact guard and application body preservation; not a native adequacy proof."""
import hashlib,json,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037')]
from runner import read,guarded
sha=lambda b:hashlib.sha256(b).hexdigest()
git='/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git'
parent='880695f885db27d525dd9e8ad0be79d11b79011f'
old=subprocess.check_output([git,'show',parent+':crates/behavior-store/src/memory.rs'],cwd=R)
assert len(old)<32*1024**2
new=read(guarded(R/'crates/behavior-store/src/memory.rs'))
def function(source,needle):
 start=source.index(needle);end=source.index(b'\n    }\n',start)+len(b'\n    }\n');return source[start:end]
original_guard=function(old,b'    pub(crate) fn check_commit_product(')
actual_guard=function(new,b'    pub(crate) fn check_commit_product(')
instrument=b'        #[cfg(test)]\n        product_work::note();\n'
assert actual_guard.count(instrument)==1 and actual_guard.replace(instrument,b'')==original_guard
guard=read(guarded(P/'publication-check-body001/guard.txt'));apply=read(guarded(P/'publication-check-body001/apply.txt'))
helper=function(new,b'    pub(crate) fn commit_with_publication(')
assert helper.count(guard)==1 and helper.count(apply)==1
assert guard+b'        publish()?;\n'+apply in helper
old_commit=function(old,b'    fn commit(');assert guard+apply in old_commit
assert b'commit_with_publication' in function(new,b'    fn commit(')
result={'format':'core038.publication-product-body-preservation.v1','source_parent':parent,
 'old_memory_sha256':sha(old),'new_memory_sha256':sha(new),
 'production_guard':{'bytes':len(original_guard),'sha256':sha(original_guard),'exact_equal_excluding_test_only_counter':True},
 'original_guard_branch':{'bytes':len(guard),'sha256':sha(guard),'exact_body_move':True},
 'original_application':{'bytes':len(apply),'sha256':sha(apply),'exact_body_move':True},
 'callback_order':'unchanged guard and HeadMoved return; publish()?; unchanged infallible application',
 'controller_sha256':sha(read(guarded(Path(__file__)))),
 'scope':'Exact source-body equality and lexical ordering only. Native library/borrow/IO adequacy and full P5 remain open; the guard-elimination argument requires deterministic guard outputs at the same immutable product and unchanged exclusively borrowed cache.',
 'whole_product_complete':False}
p=guarded(F/'evidence/publication-check-body-001.json');assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
