"""Isolate generic slice syntax support without substituting a Core result."""
import hashlib,json,os,resource,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
R=Path(__file__).absolute().parents[3];sys.path.insert(0,str(R/"experiments/kernel037"))
from runner import read,guarded
F=R/"specs/038-core-production-readiness";P=Path("/var/tmp/behavior-ir-core036-v2/w039")
def main():
    w=guarded(P/"slice-compat001");w.mkdir(exist_ok=False)
    data=read(F/"inputs/slice_compat.rs");src=guarded(w/"lib.rs");src.write_bytes(data)
    tools=json.loads(read(F/"inputs/tools.json"));env={**os.environ,**tools["analysis_environment"],"TMPDIR":str(P/"tmp"),"MALLOC_ARENA_MAX":"2"}
    llbc=guarded(w/"slice_compat.llbc");out=guarded(w/"generated");out.mkdir()
    commands=[("charon",[tools["analysis"]["charon"]["path"],"rustc","--preset","aeneas","--sysroot","default","--error-on-warnings","--dest-file",str(llbc),"--","--crate-type=lib","--edition=2024","--crate-name=slice_compat",str(src)]),
        ("aeneas",[tools["analysis"]["aeneas"]["path"],"-backend","lean","-warnings-as-errors","-emit-json","-strict-joins","-dest",str(out),str(llbc)])]
    results=[]
    def restrict():resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
    for label,argv in commands:
        with guarded(w/(label+".stdout.txt")).open("wb") as stdout,guarded(w/(label+".stderr.txt")).open("wb") as stderr:
            child=subprocess.run(argv,cwd=w,env=env,stdout=stdout,stderr=stderr,preexec_fn=restrict,timeout=120,check=False)
        results.append({"label":label,"argv":argv,"exit_code":child.returncode})
        if child.returncode:break
    result={"format":"core038.slice-compat.v1","source_sha256":hashlib.sha256(data).hexdigest(),"commands":results,"scope":"Generic slice standard-library call syntax only; no native Core refinement claim","native_correspondence":"unestablished"}
    guarded(w/"result.json").write_text(json.dumps(result,sort_keys=True)+"\n");print(json.dumps(result,sort_keys=True))
    if len(results)!=2 or results[-1]["exit_code"]:raise SystemExit(1)
if __name__=="__main__":main()
