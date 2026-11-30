"""Share only byte/mode-identical files of individually closed owned heap proof jobs."""
import hashlib,json,os,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/"specs/038-core-production-readiness";E=F/"evidence";P=Path("/var/tmp/behavior-ir-core036-v2/w039")
sys.path[:0]=[str(R/"experiments/kernel037"),str(F/"inputs")]
from runner import read,guarded
from endpoint_baseline import executable_digest
def main():
 name,run,record=sys.argv[1:]
 if not name.isalnum() or not run.replace("-","").isalnum() or not record.isalnum():raise ValueError("HeapCleanupName")
 d=json.loads(read(guarded(E/run/"receipt.json")));a=json.loads(read(guarded(E/(run+"-source-after.json"))))
 if not d["tree_empty"] or not d["group_empty"] or not a["source_unchanged"] or name not in d["argv"]:raise ValueError("HeapCleanupUnclosed")
 if d["leftovers_killed"] and not (d["stop_reason"]=="CacheGrowthLimit" and d["exit_code"]==-9):raise ValueError("HeapCleanupUnexpectedTermination")
 work=guarded(P/"typing-proofs"/name);references=[guarded(P/"typing-proofs/heapeq001"),guarded(P/"typing-proofs/heapeq002"),guarded(P/"typing-proofs/heapeq003"),guarded(P/"typing-proofs/byteeq002")];rows=[]
 paths=[]
 for dr,ds,fs in os.walk(guarded(work/"compiled")):
  ds[:]=[n for n in ds if n not in ("parameters.bin","compression_prover_key.bin")]
  for n in fs:
   if n in ("parameters.bin","compression_prover_key.bin"):continue
   paths.append(guarded(Path(dr)/n))
 application=guarded(work/"imports/BehaviorCore")
 if application.exists():
  for dr,ds,fs in os.walk(application):
   ds[:]=[n for n in ds if n not in ("parameters.bin","compression_prover_key.bin")]
   for n in fs:
    if n not in ("parameters.bin","compression_prover_key.bin"):paths.append(guarded(Path(dr)/n))
 for rel in ["check/export-roots/stdout.txt","check/wrong-root-proof.jsonl"]:
  p=guarded(work/rel)
  if p.exists():paths.append(p)
 paths.append(guarded(E/run/"source-context/recorder.py"))
 for p in paths:
  size=p.stat().st_size;mode=stat.S_IMODE(p.stat().st_mode)
  if p.name=="kernel-literal-replay":candidates=[guarded(P/"typing-proofs/representation007/compiled/kernel-literal-replay")]
  elif p.name=="recorder.py":candidates=[guarded(E/"boundary-green/source-context/recorder.py")]
  else:candidates=[guarded(base/p.relative_to(work)) for base in references if base!=work]
  if size>32*1024**2 and p.name!="kernel-literal-replay":raise ValueError("HeapCleanupReadBound")
  digest=executable_digest(p) if p.name=="kernel-literal-replay" else hashlib.sha256(read(p)).hexdigest()
  for c in candidates:
   if not c.exists() or c.samefile(p) or c.stat().st_size!=size or stat.S_IMODE(c.stat().st_mode)!=mode:continue
   cd=executable_digest(c) if c.name=="kernel-literal-replay" else hashlib.sha256(read(c)).hexdigest()
   if cd==digest:
    rows.append({"path":str(p),"canonical":str(c),"bytes":size,"mode":mode,"sha256":digest});break
 manifest=guarded(E/("cleanup-heap"+record+"-manifest.json"))
 if manifest.exists():raise ValueError("HeapCleanupExistingRecord")
 manifest.write_text(json.dumps({"format":"core038.closed-owned-duplicate-cleanup.v1","entries":rows,"closed_run":run,"original_status":{key:d[key] for key in ["exit_code","stop_reason","tree_empty","group_empty","leftovers_killed"]},"scope":"Only byte/mode-identical immutable owned compiled or complete replay bytes; all paths, source, statuses and unique evidence retained."},indent=2)+"\n")
 for row in rows:
  p=guarded(Path(row["path"]));c=guarded(Path(row["canonical"]));tmp=guarded(p.with_name(p.name+".heap-cleanup-"+record));os.link(c,tmp);os.replace(tmp,p)
 print(json.dumps({"linked_files":len(rows),"path_bytes":sum(row["bytes"] for row in rows)}))
if __name__=="__main__":main()
