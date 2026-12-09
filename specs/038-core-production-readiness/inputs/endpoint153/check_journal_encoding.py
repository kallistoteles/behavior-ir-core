"""Check the exact storage boundary and the reusable reader-eligibility premise."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import os
import re
import resource
import subprocess

HERE=Path(__file__).absolute().parent
LEAN="/nix/store/7m5ds60a41w276hsx3rybv76x3609l6k-lean4-4.30.0/bin/lean"
BWRAP="/nix/store/dk88liwfgr1c3zgv1ic54kd01x58if5q-bubblewrap-0.13.1/bin/bwrap"
MIB=1024**2

def cut(content, start, end):
    return content[content.index(start):content.index(end,content.index(start)+len(start))]

def fence():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    for key,n in [(resource.RLIMIT_AS,3072*MIB),(resource.RLIMIT_CPU,30),
                  (resource.RLIMIT_FSIZE,16*MIB),(resource.RLIMIT_CORE,0)]:
        resource.setrlimit(key,(n,n))

def lean(work,args):
    cmd=[BWRAP,"--unshare-all","--die-with-parent","--new-session","--clearenv",
         "--dev","/dev","--proc","/proc","--ro-bind","/nix/store","/nix/store",
         "--bind",str(work),str(work),"--chdir",str(work),"--setenv","TMPDIR",str(work),
         "--setenv","LEAN_PATH",str(work),"--",LEAN,"-j","1","-s","8192","-M","1024",
         "-DwarningAsError=true"]
    return subprocess.run(cmd+args,preexec_fn=fence,capture_output=True,timeout=50,text=True)

def main():
    parser=ArgumentParser(description=__doc__)
    for name in ("before","after","canonical","documents","store"):
        parser.add_argument(name,type=Path)
    opt=parser.parse_args()
    src={name:getattr(opt,name).read_text() for name in ("before","after","canonical","documents","store")}
    old_writer = cut(src["before"].split("    fn publish_document", 1)[1],
                     "        if bytes.len() as u64 > MAX_ENTRY_BYTES {", "macro_rules! reads")
    new_writer = cut(src["after"].split("    fn publish_bytes", 1)[1],
                     "        if bytes.len() as u64 > MAX_ENTRY_BYTES {", "macro_rules! reads")
    old_check='''        // Programmatically constructed values can serialize at a depth that
        // the strict journal reader rejects. Check compatibility before staging.
        drop(behavior_core::canonical::strict_value(value).map_err(error)?);'''
    assert old_writer.count(old_check)==1
    assert old_writer.replace(old_check,"        validate_reader()?;")==new_writer
    assert 'cache.commit_with_publication(expected, versions, removals, refs, input, head, || {' in src["after"]
    assert 'self.publish_transition(input, head)?;' in src["after"]
    assert 'CommitRecord::Hashed(record) = input' in src["after"]
    assert 'self.publish_bytes(filename, &bytes, || {' in src["after"]
    assert 'drop(behavior_core::canonical::strict_value(value).map_err(error)?);' in src["after"]
    assert 'record: (),\n        head: head.clone(),' in src["after"]
    assert 'reusable_strict_value_inside(&envelope, 0)' in src["after"]
    assert 'reusable_strict_value_inside(&value, 1)' in src["documents"]
    assert '64_usize\n        .checked_sub(containers)' in src["canonical"]
    assert 'journal_text: _journal_text,' in src["store"]
    assert 'let record = Arc::new(record);' in src["store"]

    work=HERE/"journal-proof"
    work.mkdir(exist_ok=True,mode=0o700)
    assert os.path.ismount("/dev/shm") and os.statvfs(work).f_bavail*os.statvfs(work).f_frsize>=32*MIB
    proof=(HERE/"JournalEncoding.lean").read_text()
    (work/"JournalEncoding.lean").write_text(proof)
    compiled=lean(work,["-o","JournalEncoding.olean","JournalEncoding.lean"])
    assert compiled.returncode==0,compiled.stdout+compiled.stderr
    allowed={"propext","Quot.sound"}
    roots=("envelope_eligible","bare_eligibility_insufficient")
    for root in roots:
        match=re.search(r"'JournalEncoding\."+root+r"' depends on axioms: \[(.*?)\]",
                        compiled.stdout)
        if match:
            assert set(match.group(1).split(", "))<=allowed,compiled.stdout
        else:
            assert f"'JournalEncoding.{root}' does not depend on any axioms" in compiled.stdout,compiled.stdout
    (work/"Audit.lean").write_text("""import JournalEncoding

open JournalEncoding
example (left right : List Shape) (record : Shape)
    (shell : eligible 64 (.container (left ++ [.leaf true] ++ right)) = true)
    (child : eligible 63 record = true) :
    eligible 64 (.container (left ++ [record] ++ right)) = true :=
  envelope_eligible left right record shell child
""")
    audit=lean(work,["Audit.lean"])
    assert audit.returncode==0,audit.stdout+audit.stderr
    control=proof.replace("(embedded : eligible 63 record = true)","(embedded : eligible 64 record = true)",1)
    assert control!=proof
    (work/"WrongDepth.lean").write_text(control)
    rejected=lean(work,["WrongDepth.lean"])
    assert rejected.returncode!=0 and "Type mismatch" in rejected.stdout,rejected.stdout+rejected.stderr
    evidence={"format":"core038.endpoint153-journal-encoding-proof.v1",
              "source_sha256":{k:sha256(v.encode()).hexdigest() for k,v in src.items()},
              "model_sha256":sha256(proof.encode()).hexdigest(),
              "identical_writer_after_reader_callback_replacement":True,
              "fresh_lean_exit":compiled.returncode,"independent_type_check_exit":audit.returncode,
              "axiom_audit":compiled.stdout.strip().splitlines(),
              "rejected_control":"prove outer frame from root-only eligibility",
              "scope":"original strict-value fast branch for an encoded child and an unchanged physical writer"}
    print(json.dumps(evidence,indent=2))

if __name__=="__main__":
    main()
