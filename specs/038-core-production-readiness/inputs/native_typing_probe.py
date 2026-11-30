"""Compile/run actual native Core type and library observations; not a refinement theorem."""
import hashlib,json,subprocess,sys,time,tomllib
from pathlib import Path
sys.dont_write_bytecode=True
R=Path(__file__).absolute().parents[3]
sys.path.insert(0,str(R/"experiments/kernel037"))
from runner import guarded,read
F=R/"specs/038-core-production-readiness";P=Path("/var/tmp/behavior-ir-core036-v2/w039")
sys.path.insert(0,str(F/"inputs"))
from endpoint_baseline import command,executable_digest,environment
OWNER="70158ea665cddff0775201f9a0bebef647f757e83d8cda6ca2080603e3edb0bd"
def sha(data):return hashlib.sha256(data).hexdigest()
def main():
 work=guarded(P/"native-typing-probe001");work.mkdir(mode=0o700,exist_ok=False);guarded(work/"src").mkdir()
 source=read(F/"inputs/native_typing_primitive_probe.rs");guarded(work/"src/main.rs").write_bytes(source);guarded(work/"controller.py").write_bytes(read(Path(__file__)));guarded(work/"command-controller.py").write_bytes(read(F/"inputs/endpoint_baseline.py"))
 owner=read(R/"crates/behavior-core/src/semantic/types.rs")
 if sha(owner)!=OWNER:raise ValueError("NativeTypingOwnerSource")
 manifest='[package]\nname="native-typing-primitive-probe"\nversion="0.0.0"\nedition="2024"\n[workspace]\nresolver="3"\n[dependencies]\nbehavior-core={path='+json.dumps(str(R/"crates/behavior-core"))+'}\nserde_json="1"\n'
 guarded(work/"Cargo.toml").write_text(manifest);lock=read(R/"Cargo.lock");guarded(work/"Cargo.lock").write_bytes(lock)
 tools=json.loads(read(F/"inputs/tools.json"));cargo=tools["native"]["cargo"]["path"]
 command(work,"metadata",[cargo,"metadata","--offline","--format-version","1","--manifest-path",str(work/"Cargo.toml")],60)
 def identity(p):return tuple(p.get(k) for k in ["name","version","source","checksum"])
 expected={identity(p) for p in tomllib.loads(lock.decode())["package"]};actual={identity(p) for p in tomllib.loads(read(work/"Cargo.lock").decode())["package"] if p["name"]!="native-typing-primitive-probe"}
 if not actual<=expected:raise ValueError("NativeTypingProbeDependencyChanged")
 refs=[]
 for rel in ["src/main.rs","Cargo.toml","Cargo.lock","controller.py","command-controller.py"]:
  data=read(work/rel);refs.append({"path":rel,"bytes":len(data),"sha256":sha(data)})
 subject={"format":"core038.native-typing-probe-subject.v1","sources":refs,"actual_owner":{"path":"crates/behavior-core/src/semantic/types.rs","bytes":len(owner),"sha256":OWNER},"native_compiler":tools["native"]["rustc"],"explicit_environment":{k:v for k,v in environment().items() if k.startswith("CARGO_PROFILE_RELEASE") or k in ["CARGO_INCREMENTAL","CARGO_BUILD_JOBS","RUSTFLAGS"]},"whole_product_complete":False}
 guarded(work/"subject.json").write_text(json.dumps(subject,indent=2)+"\n")
 command(work,"build",[cargo,"build","--release","--offline","--locked","--manifest-path",str(work/"Cargo.toml"),"-vv"],1200)
 binary=guarded(work/"probe.exe");digest=executable_digest(P/"target/release/native-typing-primitive-probe",binary);binary.chmod(0o700)
 start=time.monotonic_ns();child=command(work,"run",[str(binary)],120);elapsed=time.monotonic_ns()-start;value=json.loads(child.stdout)
 if value["actual_core_type_clone_cases"]!=49173 or value["metadata_field_rejections"]!=36 or value["native_adequacy_proved"] or value["whole_product_complete"]:raise ValueError("NativeTypingProbeResult")
 if sha(read(R/"crates/behavior-core/src/semantic/types.rs"))!=OWNER:raise ValueError("NativeTypingOwnerChanged")
 result={"format":"core038.native-typing-probe-result.v1","subject_sha256":sha(read(work/"subject.json")),"binary_sha256":digest,"binary_bytes":binary.stat().st_size,"observed_run_ns":elapsed,"observations":value,"native_adequacy_proved":False,"scope":"Finite actual native Core type/standard-library observations and explicit out-of-domain counterexamples. Allocation/refcount abort, entire native heap/library/cfg/compiler relation and complete language remain unproved."}
 guarded(work/"result.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result))
if __name__=="__main__":main()
