"""Pin the remaining read-only equality source closure; no native adequacy overclaim."""
import difflib,hashlib,json,sys,tempfile,urllib.request
from pathlib import Path
sys.dont_write_bytecode=True
R=Path(__file__).absolute().parents[3]
sys.path.insert(0,str(R/"experiments/kernel037"))
from runner import guarded,read
F=R/"specs/038-core-production-readiness";P=Path("/var/tmp/behavior-ir-core036-v2/w039")
PLAN="efb9beaf640a0dce9eddb06182e23a1debf6ed24d1dc5e12ace056d563d04d54"
def sha(data):return hashlib.sha256(data).hexdigest()
def validate(root,manifest,plan):
 expected=sorted(prefix+item["repository_path"] for prefix in ["native/","analysis/"] for item in plan["files"])
 if sorted(item["path"] for item in manifest["files"])!=expected:raise ValueError("EqualitySourceInventory")
 if any(manifest.get(key) is not False for key in ["native_adequacy_proved","compiler_build_attested","whole_product_complete"]):raise ValueError("EqualitySourceOverclaim")
 for row in manifest["files"]:
  data=read(guarded(root/row["path"]))
  if len(data)!=row["bytes"] or sha(data)!=row["sha256"]:raise ValueError("EqualitySourceBytes")
BINDING_SHA = "04f0dce0ad0ccbf3fa65f85a68e01aa013dd2c906e2671449c783865afe757c2"
def validate_binding(manifest_bytes=None, source_root=None):
 raw=read(guarded(F/"inputs/native-equality-binding001.json"))
 if sha(raw)!=BINDING_SHA:raise ValueError("EqualityBindingConfiguration")
 binding=json.loads(raw);native_root=P/"native-equality-sources001"
 for row in binding["files"]:
  path=Path(row["path"])
  if manifest_bytes is not None and path==native_root/"manifest.json":data=manifest_bytes
  elif source_root is not None and path.is_relative_to(native_root) and path!=native_root/"manifest.json":data=read(guarded(source_root/path.relative_to(native_root)))
  else:data=read(guarded(path))
  if len(data)!=row["bytes"] or sha(data)!=row["sha256"]:raise ValueError("EqualityFrozenSnapshot")
 return {"binding_sha256":BINDING_SHA,"frozen_files":len(binding["files"])}
def binding_controls():
 result=validate_binding();root=guarded(P/"native-equality-sources001");original=read(guarded(root/"manifest.json"));manifest=json.loads(original)
 with tempfile.TemporaryDirectory(prefix="equality-frozen-control-",dir=guarded(P/"tmp")) as name:
  tmp=guarded(Path(name))
  for row in manifest["files"]:
   target=guarded(tmp/row["path"]);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(read(guarded(root/row["path"])))
  for name in ["plan.json","controller.py","controls.json"]:guarded(tmp/name).write_bytes(read(guarded(root/name)))
  first=manifest["files"][0];target=guarded(tmp/first["path"]);changed=read(target)+b"\n// changed source and manifest together\n";target.write_bytes(changed)
  first.update(bytes=len(changed),sha256=sha(changed))
  plan=json.loads(read(guarded(root/"plan.json")))
  validate(tmp,manifest,plan) # Demonstrate the old self-consistency check alone accepts it.
  for supplied,expected in [(json.dumps(manifest).encode(),"cochanged_source_and_manifest"),(original,"changed_source_with_frozen_manifest")]:
   try:validate_binding(supplied,tmp)
   except ValueError as error:
    if str(error)!="EqualityFrozenSnapshot":raise
   else:raise ValueError("EqualityFrozenSubstitutionEscaped")
   result[expected+"_rejected"]=True
 result["unmodified_snapshot_accepted"]=True
 guarded(P/"native-equality-binding-controls001.json").write_text(json.dumps(result,indent=2)+"\n")
 print(json.dumps(result))
def main():
 mode=sys.argv[1]
 if mode=="binding-controls":binding_controls();return
 raw=read(guarded(F/"inputs/native-equality-source-plan001.json"))
 if sha(raw)!=PLAN:raise ValueError("EqualitySourcePlan")
 plan=json.loads(raw);parent=read(guarded(P/"native-typing-library001/manifest.json"))
 if sha(parent)!=plan["parent_source_manifest_sha256"]:raise ValueError("EqualitySourceParent")
 root=guarded(P/"native-equality-sources001")
 if mode=="collect":
  root.mkdir(mode=0o700,exist_ok=False);guarded(root/"plan.json").write_bytes(raw);guarded(root/"controller.py").write_bytes(read(Path(__file__)));files=[];comparisons=[];total=0
  for item in plan["files"]:
   relative=item["repository_path"];url=plan["source_origin"]+relative
   with urllib.request.urlopen(url,timeout=30) as response:
    if response.status!=200 or response.geturl()!=url:raise ValueError("EqualitySourceRedirect")
    native=response.read(plan["max_file_bytes"]+1)
   analysis=read(guarded(Path(item["analysis_source"]["path"])))
   if len(analysis)!=item["analysis_source"]["bytes"] or sha(analysis)!=item["analysis_source"]["sha256"]:raise ValueError("EqualitySourceAnalysisChanged")
   for prefix,data,origin in [("native/",native,url),("analysis/",analysis,item["analysis_source"]["path"])]:
    total+=len(data)
    if len(data)>plan["max_file_bytes"] or total>plan["max_total_bytes"]:raise ValueError("EqualitySourceBound")
    target=guarded(root/(prefix+relative));target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data);files.append({"path":prefix+relative,"bytes":len(data),"sha256":sha(data),"origin":origin})
   comparisons.append({"repository_path":relative,"whole_file_identical":native==analysis,"native_sha256":sha(native),"analysis_sha256":sha(analysis),"semantic_equivalence_inferred":False})
  manifest={"format":"core038.native-equality-source-intake.v1","files":files,"comparisons":comparisons,"controller_sha256":sha(read(Path(__file__))),"plan_sha256":sha(raw),"reported_commit":plan["reported_commit"],"parent_source_manifest_sha256":sha(parent),"license_source":"native-typing-library001/native/LICENSE-MIT and LICENSE-APACHE, retained in published native-typing-001 archive","compiler_build_attested":False,"native_adequacy_proved":False,"whole_product_complete":False}
  guarded(root/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
 else:manifest=json.loads(read(guarded(root/"manifest.json")))
 validate(root,manifest,plan)
 if mode=="controls":
  changed={**manifest,"files":manifest["files"][:-1]}
  try:validate(root,changed,plan)
  except ValueError as e:
   if str(e)!="EqualitySourceInventory":raise
  else:raise ValueError("MissingEqualitySourceEscaped")
  for key in ["native_adequacy_proved","compiler_build_attested","whole_product_complete"]:
   try:validate(root,{**manifest,key:True},plan)
   except ValueError as e:
    if str(e)!="EqualitySourceOverclaim":raise
   else:raise ValueError("EqualityOverclaimEscaped")
  with tempfile.TemporaryDirectory(prefix="equality-source-control-",dir=guarded(P/"tmp")) as tmp:
   tmp=guarded(Path(tmp))
   for row in manifest["files"]:
    path=guarded(tmp/row["path"]);path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(read(root/row["path"]))
   first=guarded(tmp/manifest["files"][0]["path"]);first.write_bytes(read(first)+b"\n// changed actual source\n")
   try:validate(tmp,manifest,plan)
   except ValueError as e:
    if str(e)!="EqualitySourceBytes":raise
   else:raise ValueError("ChangedEqualitySourceEscaped")
  guarded(root/"controls.json").write_text(json.dumps({"missing_source_rejected":True,"changed_actual_source_rejected":True,"unsupported_native_proof_rejected":True,"unsupported_compiler_attestation_rejected":True,"unsupported_product_completion_rejected":True})+"\n")
 elif mode!="collect":raise ValueError("EqualitySourceMode")
 print(json.dumps({"mode":mode,"files":len(manifest["files"]),"native_adequacy_proved":False}))
if __name__=="__main__":main()
