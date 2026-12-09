"""Measure the single change of scoping the existing memo over Session::open."""
from pathlib import Path
import build
from run import OWN

base=build.instrument
def instrument(source):
    base(source)
    entry=source/"store/session.rs"
    old='        let _restart_probe = crate::restart_probe::time("session_open");\n'
    replacement=old+'''        let _memo_scope = (std::env::var("CORE155_REPLAY_MEMO").as_deref() == Ok("1"))
            .then(|| store.document_scope());
'''
    entry.write_text(build.replace(entry.read_text(),old,replacement))
    memo=source/"documents/candidate_memo.rs"
    old="fn compute(content: &Json) -> R<Arc<GovernanceCandidate>> {\n"
    replacement=old+'    let _restart_probe = crate::restart_probe::time("candidate_normalization");\n'
    text=build.replace(memo.read_text(),old,replacement)
    old="fn eligible(content: &Json, candidate: &GovernanceCandidate) -> bool {\n"
    replacement=old+'    let _restart_probe = crate::restart_probe::time("memo_eligibility");\n'
    memo.write_text(build.replace(text,old,replacement))

if __name__=="__main__":
    root=OWN/"memo-probe"
    root.mkdir(mode=0o700)
    build.OWN=root
    build.SOURCE=root/"source"
    build.HARNESS=root/"harness"
    build.BUILD=root/"build"
    build.PHASES+=["candidate_normalization","memo_eligibility"]
    build.instrument=instrument
    build.main()
