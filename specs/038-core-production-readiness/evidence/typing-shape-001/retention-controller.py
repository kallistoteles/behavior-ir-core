"""Retain closed shape-law subjects, controls and exact standalone replay data."""
import hashlib
import io
import json
import lzma
from pathlib import Path
import sys
import tarfile

sys.dont_write_bytecode = True
R = Path(__file__).absolute().parents[3]
sys.path.insert(0, str(R / "experiments/kernel037"))
from runner import guarded, read
F = R / "specs/038-core-production-readiness"
E = F / "evidence"
P = Path("/var/tmp/behavior-ir-core036-v2/w039")
sys.path.insert(0,str(F / "inputs"))
from typing_retain import scoped_environment

def sha(data): return hashlib.sha256(data).hexdigest()

def main():
    out = guarded(E / "typing-shape-001"); out.mkdir(exist_ok=False)
    stage = guarded(P / "typing-shape-retention002"); stage.mkdir(mode=0o700,exist_ok=False)
    blobs = guarded(stage / "blobs"); blobs.mkdir()
    guarded(stage / "controller.py").write_bytes(read(Path(__file__)))
    rows = []; large = []; seen = set()
    def add(path):
        path = guarded(path)
        if not path.is_file(): return
        relative = str(path.relative_to(P))
        if relative in seen: return
        seen.add(relative); raw = read(path); data = raw; scoped = False
        if path.suffix == ".json":
            value,scoped = scoped_environment(json.loads(raw))
            if scoped: data = (json.dumps(value,sort_keys=True)+"\n").encode()
        # Every complete replay input is retained in a shared solid archive.
        if path.name == "wrong-root-proof.jsonl" or (path.name=="stdout.txt" and path.parent.name=="export-roots"):
            large.append({"private_path":relative,"bytes":len(raw),"sha256":sha(raw)})
            return
        packed = lzma.compress(data,preset=6)
        encoded = len(data)>1024 and len(packed)+64<len(data)
        retained = packed if encoded else data
        target = guarded(blobs / (sha(data)+(".xz" if encoded else ".raw")))
        if target.exists():
            if read(target)!=retained: raise ValueError("TypingShapeBlobIdentity")
        else: target.write_bytes(retained)
        if (lzma.decompress(read(target)) if encoded else read(target)) != data:
            raise ValueError("TypingShapeArchiveRoundtrip")
        rows.append({"private_path":relative,"private_bytes":len(raw),"private_sha256":sha(raw),
            "staged_blob":str(target),"retained_bytes":len(retained),"retained_sha256":sha(retained),
            "decoded_bytes":len(data),"decoded_sha256":sha(data),"codec":"xz" if encoded else "identity","environment_scoped":scoped})
    def walk(directory):
        directory = guarded(directory)
        if not directory.is_dir(): return
        for path in sorted(directory.iterdir()):
            path = guarded(path)
            if path.is_dir():
                if path.name not in {"imports","compiled","host-tools","target",".git"}: walk(path)
            elif path.suffix in {".json",".jsonl",".txt",".lean",".rs",".py",".llbc",".toml",".lock",".c"}: add(path)
    walk(P / "typing-proofs")
    for candidate,model,comparison in [("typingcandidate009","model010","nestedcontrol001"),("typingcandidate010","model011",None)]:
        walk(P / "typing-extractions" / candidate)
        walk(P / "typing-models" / model)
        if comparison: walk(P / "typing-comparisons" / comparison)
        project = guarded(P / candidate); add(project / "candidate-subject.json")
        subject = json.loads(read(project / "candidate-subject.json"))
        for item in subject["files"]:
            if item["changed"] or item["path"]=="Cargo.lock": add(project / item["path"])
    unique = {}
    for row in rows:
        unique.setdefault(row["decoded_sha256"],{"private_path":row["private_path"],"sha256":row["decoded_sha256"],
            "bytes":row["decoded_bytes"],"staged_blob":row["staged_blob"],"codec":row["codec"],"replay":False})
    for item in large: unique.setdefault(item["sha256"],{**item,"replay":True})
    archive_path = guarded(stage / "inputs.tar.xz")
    members = []
    # A16MiB dictionary shares the two10MiB replay inputs that differ only in
    # the deliberately invalid proof. Standard tar/xz; no custom delta codec.
    with tarfile.open(archive_path,"w:xz",preset=7) as archive:
        ordered=sorted(unique.items(),key=lambda pair:(2 if pair[1]["replay"] else (0 if Path(pair[1]["private_path"]).name=="subject.json" else 1),pair[1]["private_path"]))
        for digest,item in ordered:
            if "staged_blob" in item:
                packed=read(guarded(Path(item["staged_blob"])));raw=lzma.decompress(packed)if item["codec"]=="xz"else packed
            else:raw = read(guarded(P / item["private_path"]))
            if sha(raw)!=digest: raise ValueError("TypingReplaySourceChanged")
            name = digest+".payload"; info = tarfile.TarInfo(name); info.size=len(raw); info.mode=0o600; info.mtime=0
            archive.addfile(info,io.BytesIO(raw)); members.append({"name":name,"bytes":len(raw),"sha256":digest})
    with tarfile.open(archive_path,"r:xz") as archive:
        if archive.getnames()!=[item["name"]for item in members]: raise ValueError("TypingReplayMemberInventory")
        for item in members:
            raw = archive.extractfile(item["name"]).read()
            if len(raw)!=item["bytes"]or sha(raw)!=item["sha256"]: raise ValueError("TypingReplayMemberIdentity")
    closed = []
    prefixes = ("typing-shape-","typing-candidate-control-","typing-model-control","typing-native-nested-","phase3-allocation-")
    for directory in sorted(guarded(E).iterdir()):
        directory = guarded(directory)
        if not directory.is_dir()or not directory.name.startswith(prefixes)or directory==out: continue
        receipt = guarded(directory / "receipt.json")
        if not receipt.exists(): continue
        raw = read(receipt); item = json.loads(raw)
        if not item["tree_empty"]or not item["group_empty"]: raise ValueError("UnclosedTypingShapeRun")
        after = json.loads(read(guarded(E / (directory.name+"-source-after.json"))))
        if not after["source_unchanged"]: raise ValueError("TypingShapeNativeSourceAfter")
        closed.append({"run":directory.name,"receipt":str(receipt.relative_to(F)),"receipt_sha256":sha(raw),
            "exit_code":item["exit_code"],"stop_reason":item["stop_reason"],"tree_empty":True,"group_empty":True,"native_source_unchanged":True})
    published=guarded(out / "inputs.tar.xz")
    for row in rows:
        row.pop("staged_blob");row.pop("retained_bytes");row.pop("retained_sha256")
        row["retained_path"]=str(published.relative_to(F));row["archive_member"]=row["decoded_sha256"]+".payload";row["codec"]="tar.xz"
    manifest = {"format":"core038.typing-shape-retention.v2","entries":rows,"replay_references":large,
        "evidence_archive":{"path":str(published.relative_to(F)),"bytes":archive_path.stat().st_size,"sha256":sha(read(archive_path)),"members":members},
        "closed_runs":closed,"scope":"Exact selected closed sources, subjects, diagnostics and all complete good/bad replay inputs in one standard solid tar/xz archive. Compiled import caches remain private and byte-bound in subjects; they never replace fresh selected-root checking. Duplicate members share exact bytes. Archive is staged and checked before publication.","whole_product_complete":False}
    guarded(stage / "manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    published.write_bytes(read(archive_path))
    if read(published)!=read(archive_path):raise ValueError("TypingPublishedArchiveIdentity")
    guarded(out / "manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(json.dumps({"files":len(rows),"closed_runs":len(closed),"replay_references":len(large),"unique_replay_inputs":len(unique),"replay_archive_bytes":archive_path.stat().st_size}))

if __name__=="__main__": main()
