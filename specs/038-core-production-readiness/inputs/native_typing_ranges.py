"""Bind exact selected library ranges without pretending source equality proves adequacy."""
import hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
R=Path(__file__).absolute().parents[3]
sys.path.insert(0,str(R/"experiments/kernel037"))
from runner import guarded,read
F=R/"specs/038-core-production-readiness";P=Path("/var/tmp/behavior-ir-core036-v2/w039")
sys.path.insert(0,str(F/"inputs"))
from native_typing_library import verify
PLAN="a48b715d714c6dbe6bc10f98a370fe1e9f01d4d1c82d09970c91ddcf99725d6f"
def sha(data):return hashlib.sha256(data).hexdigest()
def part(path,span):
 data=read(guarded(path));lines=data.splitlines(keepends=True);a,b=span
 if not 1<=a<=b<=len(lines):raise ValueError("NativeRangeBounds")
 snippet=b"".join(lines[a-1:b])
 return {"file_sha256":sha(data),"file_bytes":len(data),"lines":span,"range_sha256":sha(snippet),"range_bytes":len(snippet),"text":snippet.decode()}
def main():
 raw=read(guarded(F/"inputs/native-typing-ranges001.json"))
 if sha(raw)!=PLAN:raise ValueError("NativeRangesPlan")
 plan=json.loads(raw);base=guarded(P/"native-typing-library001");parent=read(base/"manifest.json")
 if sha(parent)!=plan["parent_manifest_sha256"]:raise ValueError("NativeRangesParent")
 verify(base,json.loads(parent))
 depbase=guarded(P/"native-typing-dependencies001");dependencies=json.loads(read(depbase/"result.json"))
 for row in dependencies["files"]:
  data=read(guarded(depbase/row["path"]))
  if sha(data)!=row["sha256"] or len(data)!=row["bytes"]:raise ValueError("NativeRangeDependency")
 work=guarded(P/"native-typing-ranges001");work.mkdir(mode=0o700,exist_ok=False)
 guarded(work/"controller.py").write_bytes(read(Path(__file__)));guarded(work/"plan.json").write_bytes(raw)
 rows=[]
 for item in plan["pairs"]:
  native=part(base/"native"/item["library_path"],item["native_lines"]);analysis=part(base/"analysis"/item["library_path"],item["analysis_lines"])
  rows.append({**item,"native":native,"analysis":analysis,"range_bytes_identical":native["text"]==analysis["text"],"native_adequacy_proved":False})
 selected=[]
 for item in plan["dependency_ranges"]:
  root=base/"native" if item["name"]=="box_clone" else depbase
  selected.append({**item,"source":part(root/item["path"],item["lines"])})
 result={"format":"core038.native-typing-range-result.v1","plan_sha256":sha(raw),"pairs":rows,"dependencies":selected,"native_adequacy_proved":False,"whole_product_complete":False}
 guarded(work/"result.json").write_text(json.dumps(result,indent=2)+"\n")
 print(json.dumps({"pairs":len(rows),"range_bytes_identical":[r["name"] for r in rows if r["range_bytes_identical"]],"different":[r["name"] for r in rows if not r["range_bytes_identical"]],"native_adequacy_proved":False}))
if __name__=="__main__":main()
