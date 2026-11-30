"""Compare every non-timing native journal/support/response artifact across binaries."""
import hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
R=Path(__file__).absolute().parents[3]
sys.path.insert(0,str(R/"experiments/kernel037"))
from runner import guarded,read
F=R/"specs/038-core-production-readiness";P=Path("/var/tmp/behavior-ir-core036-v2/w039")
sys.path.insert(0,str(F/"inputs"))
from endpoint_retain import closed,digest,walk
CASES=["n2-h8","n256-h8","n2-h128","n256-h128"]
def compare(left,right):
 def inventory(root):
  return {str(p.relative_to(root)):p for p in walk(root) if p.name not in ["result.json","restart-result.json"]}
 a=inventory(left);b=inventory(right)
 if a.keys()!=b.keys():raise ValueError("EndpointComparisonInventory")
 rows=[]
 for name in sorted(a):
  size,sha=digest(a[name])
  if digest(b[name])!=(size,sha):raise ValueError("EndpointComparisonBytes:"+name)
  rows.append({"path":name,"bytes":size,"sha256":sha})
 return rows
def main():
 case=sys.argv[1]
 if case not in CASES:raise ValueError("EndpointComparisonCase")
 for run in ["endpoint-cell-"+case+"-001","endpoint-restart-"+case+"-001","endpoint-hash-cell-"+case+"-001","endpoint-hash-restart-"+case+"-001"]:closed(run)
 left=guarded(P/"tmp"/("endpoint-endpoint002-"+case));right=guarded(P/"tmp"/("endpoint-endpoint004-"+case))
 rows=compare(left,right)
 before=json.loads(read(guarded(left/"result.json")));after=json.loads(read(guarded(right/"result.json")))
 for key in ["population","initial_history","sample_count","warmup","final_history"]:
  if before[key]!=after[key]:raise ValueError("EndpointComparisonContract")
 output=guarded(P/"endpoint-hash-comparisons");output.mkdir(mode=0o700,exist_ok=True)
 target=guarded(output/(case+".json"))
 if target.exists():raise ValueError("EndpointComparisonReuse")
 controller=read(Path(__file__));dependency=read(F/"inputs/endpoint_retain.py")
 guarded(output/(case+"-controller.py")).write_bytes(controller)
 target.write_text(json.dumps({"format":"core038.endpoint-native-comparison.v1","case":case,"files":rows,"baseline_p50_ns":before["p50_ns"],"baseline_p95_ns":before["p95_ns"],"candidate_p50_ns":after["p50_ns"],"candidate_p95_ns":after["p95_ns"],"controller_sha256":hashlib.sha256(controller).hexdigest(),"dependency_sha256":hashlib.sha256(dependency).hexdigest(),"all_nontiming_files_identical":True,"whole_product_complete":False},indent=2)+"\n")
 print(json.dumps({"case":case,"files":len(rows),"all_nontiming_files_identical":True,"baseline_p50_ms":before["p50_ns"]/1e6,"candidate_p50_ms":after["p50_ns"]/1e6,"whole_product_complete":False}))
if __name__=="__main__":main()
