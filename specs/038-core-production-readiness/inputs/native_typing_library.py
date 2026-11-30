"""Reported-native-commit source intake; source provenance is not compiler attestation."""
import difflib,hashlib,json,sys,tarfile,io,subprocess,urllib.request,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
R=Path(__file__).absolute().parents[3]
sys.path.insert(0,str(R/"experiments/kernel037"))
from runner import guarded,read
F=R/"specs/038-core-production-readiness";E=F/"evidence";P=Path("/var/tmp/behavior-ir-core036-v2/w039")
EXPECTED_PLAN="346d4a3fa00890f8cb96ddb99d5ce1dc3df28bf8ccd955ba1b8cd074ca90bc8b"
COMMIT="48a229ceaefd4985c50990b14116b6d856af0985"
PATHS=["library/core/src/option.rs","library/alloc/src/boxed.rs","library/alloc/src/string.rs","library/alloc/src/sync.rs","library/core/src/mem/maybe_uninit.rs"]
def sha(data):return hashlib.sha256(data).hexdigest()
def plan():
 data=read(guarded(F/"inputs/native-typing-library-plan001.json"))
 if sha(data)!=EXPECTED_PLAN:raise ValueError("NativeLibraryPlanIdentity")
 value=json.loads(data)
 if value["native_reported_commit"]!=COMMIT or [r["repository_path"] for r in value["files"]]!=PATHS:raise ValueError("NativeLibraryPlanDomain")
 return value,data
def verify(root,manifest):
 if manifest.get("reported_commit")!=COMMIT or manifest.get("compiler_build_attested") is not False or manifest.get("native_adequacy_proved") is not False:raise ValueError("NativeLibraryClaimMismatch")
 for row in manifest["files"]:
  data=read(guarded(root/row["path"]))
  if len(data)!=row["bytes"] or sha(data)!=row["sha256"]:raise ValueError("NativeLibrarySourceMismatch")
def main():
 mode=sys.argv[1];root=guarded(P/"native-typing-library001");config,raw_plan=plan()
 if mode=="collect":
  root.mkdir(mode=0o700,exist_ok=False);guarded(root/"native").mkdir();guarded(root/"analysis").mkdir()
  guarded(root/"controller.py").write_bytes(read(Path(__file__)));guarded(root/"plan.json").write_bytes(raw_plan)
  tools=json.loads(read(F/"inputs/tools.json"));compiler=tools["native"]["rustc"]["path"];observations={}
  for label,args in [("version",["-vV"]),("default_cfg",["--print","cfg"]),("qa_cfg",["--print","cfg","-Copt-level=1","-Cdebug-assertions=true","-Coverflow-checks=true"]),("release_cfg",["--print","cfg","-Copt-level=3","-Cdebug-assertions=false","-Coverflow-checks=true","-Ctarget-cpu=x86-64"])]:
   result=subprocess.run([compiler,*args],capture_output=True,check=True,timeout=30);guarded(root/(label+".txt")).write_bytes(result.stdout);observations[label]={"argv":[compiler,*args],"stdout_sha256":sha(result.stdout),"stderr_sha256":sha(result.stderr)}
  if ("commit-hash: "+COMMIT) not in read(root/"version.txt").decode():raise ValueError("NativeLibraryCompilerCommit")
  rows=[];comparisons=[];total=0
  def retain(relative,data,origin):
   nonlocal total
   total+=len(data)
   if len(data)>config["max_file_bytes"] or total>config["max_total_bytes"]:raise ValueError("NativeLibrarySourceBound")
   target=guarded(root/relative);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data);rows.append({"path":relative,"bytes":len(data),"sha256":sha(data),"origin":origin})
  for remote in [*PATHS,*config["licenses"]]:
   url=config["source_origin"]+remote
   with urllib.request.urlopen(url,timeout=30) as response:
    if response.status!=200 or response.geturl()!=url:raise ValueError("NativeLibrarySourceRedirect")
    data=response.read(config["max_file_bytes"]+1)
   retain("native/"+remote,data,url)
  for item in config["files"]:
   original=item["analysis_source"];data=read(guarded(Path(original["path"])))
   if len(data)!=original["bytes"] or sha(data)!=original["sha256"]:raise ValueError("NativeLibraryAnalysisSourceChanged")
   relative=item["repository_path"];retain("analysis/"+relative,data,original["path"])
   native=read(root/"native"/relative);a=data.decode().splitlines();b=native.decode().splitlines();matcher=difflib.SequenceMatcher(a=a,b=b,autojunk=False)
   comparisons.append({"repository_path":relative,"analysis_sha256":sha(data),"native_reported_commit_sha256":sha(native),"whole_file_identical":native==data,"analysis_lines":len(a),"native_lines":len(b),"line_match_ratio_diagnostic":matcher.ratio(),"changed_ranges":[{"tag":tag,"analysis_lines":[i+1,j],"native_lines":[k+1,l]}for tag,i,j,k,l in matcher.get_opcodes() if tag!="equal"],"function_adequacy":"not_established_by_file_comparison"})
  manifest={"format":"core038.native-typing-library-intake.v1","reported_commit":COMMIT,"files":rows,"comparisons":comparisons,"compiler_observations":observations,"native_compiler":tools["native"]["rustc"],"controller_sha256":sha(read(Path(__file__))),"plan_sha256":sha(raw_plan),"compiler_build_attested":False,"native_adequacy_proved":False,"whole_product_complete":False,"scope":"Official source at the commit reported by pinned native compiler, with pinned analysis-source copies. No installed rust-src or source-to-binary attestation is inferred; functions/effects/native refinement remain required."}
  guarded(root/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
 else:manifest=json.loads(read(guarded(root/"manifest.json")))
 verify(root,manifest)
 if mode=="controls":
  with tempfile.TemporaryDirectory(prefix="native-library-control-",dir=guarded(P/"tmp")) as temp:
   temp=guarded(Path(temp));row=manifest["files"][0];target=guarded(temp/row["path"]);target.parent.mkdir(parents=True);target.write_bytes(read(root/row["path"])+b"\n// changed actual source\n")
   altered={**manifest,"files":[row]}
   try:verify(temp,altered)
   except ValueError as error:
    if str(error)!="NativeLibrarySourceMismatch":raise
   else:raise ValueError("NativeLibraryMutationEscaped")
  for change in [{"reported_commit":"0"*40},{"compiler_build_attested":True},{"native_adequacy_proved":True}]:
   try:verify(root,{**manifest,**change})
   except ValueError as error:
    if str(error)!="NativeLibraryClaimMismatch":raise
   else:raise ValueError("NativeLibraryOverclaimEscaped")
  guarded(root/"controls.json").write_text(json.dumps({"actual_source_mutation_rejected":True,"wrong_commit_rejected":True,"unsupported_build_attestation_rejected":True,"unsupported_native_adequacy_rejected":True,"whole_product_complete":False})+"\n")
 elif mode!="collect":raise ValueError("NativeLibraryMode")
 print(json.dumps({"mode":mode,"files":len(manifest["files"]),"whole_file_equal":[r["repository_path"] for r in manifest["comparisons"] if r["whole_file_identical"]],"native_adequacy_proved":False}))
if __name__=="__main__":main()
