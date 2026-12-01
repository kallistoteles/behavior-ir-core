"""Closed native invocation pilot: complete non-timing artifact comparison."""
import copy,hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
R=Path(__file__).absolute().parents[3];F=R/"specs/038-core-production-readiness"
sys.path[:0]=[str(R/"experiments/kernel037"),str(F/"inputs")]
from runner import guarded,read
from endpoint_retain import closed,digest
from endpoint_hash_compare import compare
from endpoint_baseline import checked,executable_digest
P=Path("/var/tmp/behavior-ir-core036-v2/w039")
BASE_SHA='5a46425ebaeae99a327e10df3b17e610ec36ad2fd9855b9e4a9793bbb56532dd'
PLAN_SHA='3e69b1ccb450e3defeb7d8c4bff09d5bc87bd48d99ab153a325011ac5c5b28c5'

def validate_closed(value,after,run):
 required={"exit_code","stop_reason","tree_empty","group_empty","leftovers_killed"}
 if (not required<=value.keys() or value.get("format")!="core036.resource.v2"
     or type(value["exit_code"]) is not int or value["exit_code"]!=0
     or value["stop_reason"] is not None or value["tree_empty"] is not True
     or value["group_empty"] is not True or value["leftovers_killed"] is not False
     or after.get("format")!="core038.native-source-after.v1"
     or after.get("run")!=run or after.get("source_unchanged") is not True):
  raise ValueError("InvocationPilotUnclosedOrStopped")
def strict_closed(run):
 closed(run)
 validate_closed(json.loads(read(F/"evidence"/run/"receipt.json")),
     json.loads(read(F/"evidence"/(run+"-source-after.json"))),run)
def controls():
 run="endpoint-hash-cell-n256-h8-001"
 value=json.loads(read(F/"evidence"/run/"receipt.json"))
 after=json.loads(read(F/"evidence"/(run+"-source-after.json")))
 validate_closed(value,after,run)
 mutations=[("receipt","stop_reason","WallLimit"),("receipt","exit_code",False),
     ("receipt","tree_empty",False),("receipt","group_empty",False),
     ("receipt","leftovers_killed",True),("receipt","format","unknown"),
     ("after","source_unchanged",False),("after","run","other"),
     ("after","format","unknown"),("receipt","stop_reason","missing")]
 for target,key,changed in mutations:
  v=copy.deepcopy(value);a=copy.deepcopy(after);destination=v if target=="receipt" else a
  if changed=="missing":destination.pop(key)
  else:destination[key]=changed
  try:validate_closed(v,a,run)
  except ValueError:pass
  else:raise ValueError("InvocationPilotControlEscaped:"+target+":"+key)
 print(json.dumps({"positive":"pass","negative_rejections":len(mutations),"whole_product_complete":False}))

def main():
 plan=json.loads(read(F/"inputs/performance-invocation-pilot-001.json"))
 if plan["project"]!="endpoint030" or plan["baseline_project"]!="endpoint004" or plan["case"]!="n256-h8":raise ValueError("InvocationPilotIdentity")
 if hashlib.sha256(read(F/"evidence/history-hash-reuse-001.json")).hexdigest()!=BASE_SHA or hashlib.sha256(read(F/"inputs/performance-baseline-001.json")).hexdigest()!=PLAN_SHA:raise ValueError("InvocationPilotBaselineIdentity")
 for name in ["endpoint-hash-cell-n256-h8-001","endpoint-hash-restart-n256-h8-001","invocation-endpoint030-cell-n256-h8","invocation-endpoint030-restart-n256-h8"]:strict_closed(name)
 identities=[]
 for name in ["endpoint004","endpoint030"]:
  work,subject=checked(name);build=json.loads(read(work/"build-result.json"));identity=executable_digest(work/"endpoint.exe")
  if identity!=build["binary_sha256"]:raise ValueError("InvocationPilotBinaryIdentity")
  identities.append(identity)
 if identities[0]==identities[1]:raise ValueError("InvocationPilotIdenticalBinaries")
 left=guarded(P/"tmp/endpoint-endpoint004-n256-h8");right=guarded(P/"tmp/endpoint-endpoint030-n256-h8")
 rows=compare(left,right);before=json.loads(read(left/"result.json"));after=json.loads(read(right/"result.json"))
 for key in ["population","initial_history","sample_count","warmup","final_history"]:
  if before[key]!=after[key]:raise ValueError("InvocationPilotContract")
 if after["sample_count"]!=128:raise ValueError("InvocationPilotSampleCount")
 output=guarded(P/"invocation-endpoint030-comparison");output.mkdir(mode=0o700,exist_ok=False)
 guarded(output/"controller.py").write_bytes(read(Path(__file__)))
 value={"format":"core038.invocation-endpoint-comparison.v1","case":"n256-h8","binary_sha256":identities,"files":rows,"all_nontiming_files_identical":True,"baseline_p50_ns":before["p50_ns"],"baseline_p95_ns":before["p95_ns"],"candidate_p50_ns":after["p50_ns"],"candidate_p95_ns":after["p95_ns"],"baseline_index_sha256":BASE_SHA,"plan_sha256":PLAN_SHA,"comparison_dependency_sha256":hashlib.sha256(read(F/"inputs/endpoint_hash_compare.py")).hexdigest(),"controller_sha256":hashlib.sha256(read(Path(__file__))).hexdigest(),"whole_product_complete":False}
 guarded(output/"result.json").write_text(json.dumps(value,indent=2)+"\n")
 print(json.dumps({key:value[key] for key in ["case","all_nontiming_files_identical","baseline_p50_ns","baseline_p95_ns","candidate_p50_ns","candidate_p95_ns","whole_product_complete"]}|{"files":len(rows)}))
if __name__=="__main__":
 if sys.argv[1:]==["--controls"]:controls()
 else:main()
