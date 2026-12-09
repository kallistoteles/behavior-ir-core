"""Measure the before/after hash-to-Journal encoding with exact retained entries."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import subprocess

HERE=Path(__file__).absolute().parent
MIB=1024**2
RETAINED=Path("/dev/shm/core038-endpoint145-build")
CORE=Path("/dev/shm/core038-replay144-retry")
DEPS=Path("/var/tmp/behavior-ir-core036-v2/w039/target/release/deps")
RUSTC="/nix/store/6w2dzfizkrgkjz3bgb9mm8y0fb4pmizq-rust-minimal-1.98.1/bin/rustc"
BWRAP="/nix/store/dk88liwfgr1c3zgv1ic54kd01x58if5q-bubblewrap-0.13.1/bin/bwrap"
LINKER="/nix/store/z4c6k0mrlkwl3s4w9ysxc8vq1wylm3ms-gcc-wrapper-15.3.0/bin/cc"
CONTROLS={
    "escaped_record": ("text.push_str(record);", 'text.push_str(&serde_json::to_string(record).map_err(error)?);'),
    "wrong_tag": ("let tag = record.format.as_str();", 'let tag = "wrong.domain";'),
    "ignored_depth": ("&& behavior_core::canonical::reusable_strict_value_inside(&value, 1)",
                      ""),
}

def read(p, limit=32*MIB):
    assert not {"parameters.bin","compression_prover_key.bin","core.mir","feature-before038.json"}.intersection(p.parts)
    with p.open("rb") as f:
        data=f.read(limit+1)
    assert len(data)<=limit
    return data

def verified_library(path, refs):
    body=read(path)
    ref=refs[str(path)]
    assert len(body)==ref["bytes"] and sha256(body).hexdigest()==ref["sha256"]
    return ref["sha256"]

def between(body, a, b):
    start=body.index(a)
    return body[start:body.index(b,start+len(a))]

def extract(journal, documents):
    reader=between(journal, "#[derive(Serialize, Deserialize)]", "/// A resident cache")
    reader=reader.replace("enum Entry<Record>", "pub(super) enum Entry<Record>",1)
    shell=between(journal, "fn transition_text(", "fn versions(")
    shell=shell.replace("fn transition_text(","pub(super) fn transition_text(",1)
    reference=between(documents, "fn document_hash_input<", "/// Decodes a document strictly")
    body=between(documents, "        let tag = self.hash_tag()?;", "    fn hash_tag(")
    assert body.count("Ok((self, hash, None))")==1 and body.count("Ok((self, hash, journal_text))")==1
    body=body.replace("        let tag = self.hash_tag()?;", "        let tag = record.format.as_str();",1)
    body=body.replace("document_hash_input(&self)","document_hash_input(record)",1)
    body=body.replace("Ok((self, hash, None))","Ok((hash, None))",1)
    body=body.replace("Ok((self, hash, journal_text))","Ok((hash, journal_text))",1)
    error=between(journal,"fn error(value:","fn boundary(")
    return (
        "use behavior_store::documents::{EntityVersion, Genesis, Head, RefChange, TransitionRecord, StoreError, R};\n"
        "use behavior_store::BackendError;\n"
        "use behavior_verify::hashing::document_hash;\n"
        "use serde::{Deserialize, Serialize};\nuse serde_json::Value as Json;\n"
        +reader+error+shell+reference
        +"pub(super) fn hash_with_bytes(record: &TransitionRecord) -> R<(String, Option<String>)> {\n"
        +body
    )

def limit():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    for key,n in [(resource.RLIMIT_AS,1536*MIB),(resource.RLIMIT_CPU,70),
                  (resource.RLIMIT_FSIZE,16*MIB),(resource.RLIMIT_CORE,0)]:
        resource.setrlimit(key,(n,n))

def execute(work,args):
    prefix=[BWRAP,"--unshare-all","--die-with-parent","--new-session","--clearenv",
            "--dev","/dev","--proc","/proc","--ro-bind","/nix/store","/nix/store"]
    for folder in (CORE,DEPS,RETAINED):
        prefix+=["--ro-bind",str(folder),str(folder)]
    prefix+=["--bind",str(work),str(work),"--chdir",str(work),"--setenv","TMPDIR",str(work),"--"]
    return subprocess.run(prefix+args,preexec_fn=limit,timeout=80,text=True,capture_output=True)

def main():
    parser=ArgumentParser(description=__doc__)
    for name in ("journal","documents","canonical","finish","activate","product_receipt"):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    received=json.loads(read(args.product_receipt,MIB))
    require={Path(x["file"]).name:x for x in received["files"]}
    for path in (args.finish,args.activate):
        data=read(path,MIB)
        saved=require[path.name]
        assert sha256(data).hexdigest()==saved["sha256"] and len(data)==saved["bytes"]
    content=read(RETAINED/"result.json",MIB)
    build=json.loads(content)
    assert build["status"]=="passed"
    libs={
        "serde":DEPS/"libserde-181e2bbbfb2ab4e4.rlib",
        "serde_json":DEPS/"libserde_json-30d4ecabb5419899.rlib",
        "sha2":DEPS/"libsha2-712c41dfb3dc9ff2.rlib",
        "thiserror":DEPS/"libthiserror-95163b2631cd35c7.rlib",
        "original_core":CORE/"libbehavior_core.rlib",
        "behavior_store":RETAINED/"libbehavior_store.rlib",
        "behavior_verify":RETAINED/"libbehavior_verify.rlib",
    }
    refs=dict(build["bindings"])
    for row in build["artifacts"].values():
        refs[row["path"]]=row
    refs[str(libs["thiserror"])]={"bytes":35256,"sha256":"927bda4798f3db17bea8876e850c15b68e0288ce525c57156a7a4516134afc83"}
    binds={name:verified_library(lib,refs) for name,lib in libs.items()}
    files={name:read(getattr(args,name),4*MIB) for name in
           ("journal","documents","canonical","finish","activate","product_receipt")}
    source=extract(files["journal"].decode(),files["documents"].decode())
    work=HERE/"journal-encoding-probe"
    work.mkdir(exist_ok=True,mode=0o700)
    assert os.path.ismount("/dev/shm") and os.statvfs(work).f_bavail*os.statvfs(work).f_frsize>=96*MIB
    (work/"main.rs").write_bytes(read(HERE/"journal_encoding_probe.rs",MIB))
    for f in ("canonical","finish","activate"):
        suffix=".rs" if f=="canonical" else ".json"
        (work/(f+suffix)).write_bytes(files[f])
    report={}
    detected={}
    for variant in ("original",*CONTROLS):
        mutated=source
        if variant in CONTROLS:
            a,b=CONTROLS[variant]
            assert mutated.count(a)==1
            mutated=mutated.replace(a,b)
        (work/"fast.rs").write_text(mutated)
        exe=work/variant
        cmd=[RUSTC,"--edition=2024","-Awarnings","-Copt-level=3","-Ccodegen-units=8",
             f"-Clinker={LINKER}","-o",str(exe),str(work/"main.rs")]
        cmd.extend("-Ldependency="+str(p) for p in (DEPS,CORE,RETAINED))
        cmd.extend("--extern="+name+"="+str(path) for name,path in libs.items())
        compiled=execute(work,cmd)
        assert compiled.returncode==0,compiled.stderr[:2400]
        cmd=[str(exe),str(work/"finish.json"),str(work/"activate.json")]
        output=execute(work,cmd if variant=="original" else cmd+["--compare-only"])
        if variant=="original":
            assert output.returncode==0,output.stderr[:800]
            report=json.loads(output.stdout)
        else:
            assert output.returncode==101 and "differs" in output.stderr[:800],output.stderr[:800]
            detected[variant]="rejected"
    report.update(format="core038.endpoint153-journal-encoding-probe.v1",
                  sample_source_sha256={k:sha256(v).hexdigest() for k,v in files.items()},
                  extracted_methods_sha256=sha256(source.encode()).hexdigest(),
                  retained_libraries=binds,controls=detected,physical_io_measured=False)
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    main()
