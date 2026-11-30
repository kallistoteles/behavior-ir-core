"""Frozen current-source endpoint baseline. Diagnostics do not grant release acceptance."""
import hashlib,json,math,os,re,subprocess,sys,time,tomllib
from pathlib import Path
sys.dont_write_bytecode=True
R=Path(__file__).absolute().parents[3]
sys.path.insert(0,str(R/"experiments/kernel037"))
from runner import guarded,read
F=R/"specs/038-core-production-readiness";P=Path("/var/tmp/behavior-ir-core036-v2/w039")
def sha(data):return hashlib.sha256(data).hexdigest()
def executable_digest(path,copy_to=None):
 path=guarded(path)
 if path.stat().st_size>512*1024**2:raise ValueError("EndpointExecutableBound")
 digest=hashlib.sha256();target=None
 if copy_to is not None:target=guarded(copy_to).open("xb")
 try:
  with path.open("rb") as source:
   for block in iter(lambda:source.read(65536),b""):
    digest.update(block)
    if target is not None:target.write(block)
 finally:
  if target is not None:target.close()
 return digest.hexdigest()
def validate_result(value,cell):
 def demand(ok):
  if not ok:raise ValueError("EndpointProtocolMismatch")
 demand(value.get("format")=="core038.native-endpoint-baseline.v1")
 for key,source in [("population","population"),("initial_history","history"),("warmup","warmup"),("sample_count","samples")]:demand(value.get(key)==cell[source])
 demand(value.get("debug_assertions") is False and value.get("full_original_eight_observations") is False and value.get("whole_product_complete") is False)
 rows=value.get("samples");demand(isinstance(rows,list) and len(rows)==cell["samples"])
 previous=None;records=set();times=[]
 for offset,row in enumerate(rows):
  index=cell["warmup"]+offset;position=cell["history"]+index+1
  demand(row.get("index")==index and row.get("position")==position and row.get("action")==("finish" if index%2==0 else "activate"))
  fields=["complete_ns","decode_ns","prepare_ns","commit_with_recovery_ns","delivery_ns","reference_ns","audit_ns","response_bytes"]
  demand(all(type(row.get(key)) is int and row[key]>0 for key in fields))
  demand(sum(row[key] for key in fields[1:5])<=row["complete_ns"])
  demand(row.get("exact_reply_history_record_support") is True and row.get("affected_entities")==1 and row.get("file_syncs")==1 and row.get("directory_syncs")==1)
  demand(isinstance(row.get("response_sha256"),str) and re.fullmatch("[0-9a-f]{64}",row["response_sha256"]) is not None)
  history=row.get("history",{});demand(history.get("position")==position and history.get("state")!=previous and history.get("record") not in records)
  previous=history["state"];records.add(history["record"]);times.append(row["complete_ns"])
 times.sort()
 demand(value.get("p50_ns")==times[math.ceil(len(times)*.50)-1] and value.get("p95_ns")==times[math.ceil(len(times)*.95)-1])
 demand(value.get("final_history")==rows[-1]["history"])
def environment():
 env=dict(os.environ);env.update(CARGO_INCREMENTAL="0",CARGO_NET_OFFLINE="true",CARGO_BUILD_JOBS="1",CARGO_PROFILE_RELEASE_OPT_LEVEL="3",CARGO_PROFILE_RELEASE_DEBUG="0",CARGO_PROFILE_RELEASE_DEBUG_ASSERTIONS="false",CARGO_PROFILE_RELEASE_OVERFLOW_CHECKS="true",CARGO_PROFILE_RELEASE_LTO="false",CARGO_PROFILE_RELEASE_CODEGEN_UNITS="16",RUSTFLAGS="-C target-cpu=x86-64")
 return env

def project(name):
 if not name.isalnum():raise ValueError("EndpointProjectName")
 return guarded(P/"endpoint-projects"/name)
def plan():return json.loads(read(guarded(F/"inputs/performance-baseline-001.json")))
def checked(name):
 work=project(name);subject=json.loads(read(guarded(work/"subject.json")))
 for row in subject["sources"]:
  data=read(guarded(work/row["path"]))
  if len(data)!=row["bytes"] or sha(data)!=row["sha256"]:raise ValueError("EndpointFrozenSource")
 if sha(read(guarded(F/"inputs/performance-baseline-001.json")))!=subject["plan_sha256"]:raise ValueError("EndpointFrozenPlan")
 return work,subject

def command(work,label,argv,timeout):
 child=subprocess.run(argv,cwd=work,capture_output=True,env=environment(),timeout=timeout)
 guarded(work/(label+".stdout.txt")).write_bytes(child.stdout);guarded(work/(label+".stderr.txt")).write_bytes(child.stderr)
 guarded(work/(label+".command.json")).write_text(json.dumps({"argv":argv,"exit_code":child.returncode,"environment_overrides":{k:v for k,v in environment().items() if k.startswith("CARGO_PROFILE_RELEASE") or k in ["CARGO_INCREMENTAL","CARGO_BUILD_JOBS","RUSTFLAGS","RUSTC","CARGO_TARGET_DIR"]}},sort_keys=True)+"\n")
 if child.returncode:raise ValueError("EndpointCommandFailed:"+label)
 return child

def main():
 mode,name=sys.argv[1:3];work=project(name)
 tools=json.loads(read(guarded(F/"inputs/tools.json")));cargo=tools["native"]["cargo"]["path"]
 if mode=="prepare":
  work.mkdir(parents=True,exist_ok=False);guarded(work/"src").mkdir()
  guarded(work/"prepare-controller.py").write_bytes(read(Path(__file__)))
  for source,target in [("endpoint_main.rs","main.rs"),("endpoint_ld8.rs","ld8.rs")]:guarded(work/"src"/target).write_bytes(read(guarded(F/"inputs"/source)))
  manifest='[package]\nname="native-endpoint-baseline"\nversion="0.0.0"\nedition="2024"\n[workspace]\nresolver="3"\n[dependencies]\nbehavior-engine={path='+json.dumps(str(R/"crates/behavior-engine"))+'}\nserde_json="1"\nsha2="0.10"\n'
  guarded(work/"Cargo.toml").write_text(manifest);seed=read(guarded(R/"Cargo.lock"));guarded(work/"Cargo.lock").write_bytes(seed)
  command(work,"metadata",[cargo,"metadata","--manifest-path",str(work/"Cargo.toml"),"--offline","--format-version","1"],60)
  def identity(p):return tuple(p.get(k) for k in ["name","version","source","checksum"])
  expected={identity(p) for p in tomllib.loads(seed.decode())["package"]};actual={identity(p) for p in tomllib.loads(read(guarded(work/"Cargo.lock")).decode())["package"] if p["name"]!="native-endpoint-baseline"}
  if not actual<=expected:raise ValueError("EndpointDependencyIdentity")
  sources=[]
  for rel in ["Cargo.toml","Cargo.lock","src/main.rs","src/ld8.rs"]:
   data=read(guarded(work/rel));sources.append({"path":rel,"bytes":len(data),"sha256":sha(data)})
  cpu=read(guarded(Path("/proc/cpuinfo"))).decode();model=next((line.partition(":")[2].strip() for line in cpu.splitlines() if line.startswith("model name")),"unavailable")
  own_pid=os.getpid()
  if own_pid==2217256:raise ValueError("ReservedUnrelatedProcess")
  mounts=[]
  for line in read(guarded(Path("/proc")/str(own_pid)/"mountinfo")).decode().splitlines():
   left,right=line.split(" - ",1);fields=left.split();mount=Path(fields[4]);measurement=P/"tmp"
   if measurement==mount or mount in measurement.parents:mounts.append((len(str(mount)),str(mount),right.split()[0],right.split()[1],fields[5]))
  filesystem=max(mounts)
  guarded(work/"subject.json").write_text(json.dumps({"format":"core038.endpoint-build-subject.v1","sources":sources,"plan_sha256":sha(read(guarded(F/"inputs/performance-baseline-001.json"))),"native_tools":tools["native"],"hardware":{"kernel":os.uname().release,"machine":os.uname().machine,"cpu_model":model,"affinity":sorted(os.sched_getaffinity(0)),"measurement_filesystem":{"mount":filesystem[1],"type":filesystem[2],"source":filesystem[3],"options":filesystem[4]}},"release_environment":{k:v for k,v in environment().items() if k.startswith("CARGO_PROFILE_RELEASE") or k in ["CARGO_INCREMENTAL","CARGO_BUILD_JOBS","RUSTFLAGS"]},"whole_product_complete":False},indent=2)+"\n")
 elif mode=="build":
  work,subject=checked(name);label=sys.argv[3]
  if not label.isalnum() or guarded(work/(label+".command.json")).exists() or guarded(work/"build-result.json").exists():raise ValueError("EndpointBuildReuse")
  guarded(work/(label+"-controller.py")).write_bytes(read(Path(__file__)))
  command(work,label,[cargo,"build","--release","--offline","--locked","--manifest-path",str(work/"Cargo.toml"),"-vv"],1600)
  source=guarded(P/"target/release/native-endpoint-baseline");target=guarded(work/"endpoint.exe");binary_sha=executable_digest(source,target);target.chmod(0o700)
  stderr=read(guarded(work/(label+".stderr.txt"))).decode()
  if "overflow-checks=on" not in stderr or "opt-level=3" not in stderr:raise ValueError("EndpointReleaseFlagsAbsent")
  guarded(work/"build-result.json").write_text(json.dumps({"format":"core038.endpoint-build-result.v1","binary_sha256":binary_sha,"binary_bytes":target.stat().st_size,"subject_sha256":sha(read(work/"subject.json")),"controller_sha256":sha(read(Path(__file__))),"release_flags_observed":True},sort_keys=True)+"\n")
 elif mode in ["cell","restart"]:
  work,subject=checked(name);case=sys.argv[3];config=plan();cell=config["preflight"] if case=="smoke" else next(v for v in config["cells"] if v["id"]==case)
  if not case.replace("-","").isalnum():raise ValueError("EndpointCase")
  result=json.loads(read(guarded(work/"build-result.json")));binary=guarded(work/"endpoint.exe")
  if executable_digest(binary)!=result["binary_sha256"] or sha(read(work/"subject.json"))!=result["subject_sha256"]:raise ValueError("EndpointBinaryIdentity")
  root=guarded(P/"tmp"/("endpoint-"+name+"-"+case))
  label=mode+"-"+case
  if guarded(work/(label+".command.json")).exists():raise ValueError("EndpointCaseReuse")
  guarded(work/(label+"-controller.py")).write_bytes(read(Path(__file__)))
  started=time.monotonic_ns()
  if mode=="cell":
   command(work,label,[str(binary),"run",str(root),str(cell["population"]),str(cell["history"]),str(cell["warmup"]),str(cell["samples"])],1600)
   value=json.loads(read(guarded(root/"result.json")));validate_result(value,cell)
  else:
   command(work,label,[str(binary),"restart",str(root)],1600)
   value=json.loads(read(guarded(root/"restart-result.json")))
   if value.get("exact_original_response") is not True or value.get("no_append") is not True:raise ValueError("EndpointRestartProtocol")
  guarded(work/(label+".result.json")).write_text(json.dumps({"format":"core038.endpoint-run.v1","mode":mode,"case":cell,"root":str(root),"binary_sha256":result["binary_sha256"],"process_wall_ns":time.monotonic_ns()-started,"native_result":value,"whole_product_complete":False},sort_keys=True)+"\n")
 else:raise ValueError("EndpointMode")
 print(json.dumps({"mode":mode,"project":name,"status":"completed","whole_product_complete":False}))
if __name__=="__main__":main()
