"""Preserve complete common-nominal law inputs, including all literal replay bytes."""
import hashlib
import gzip
import stat
import io
import json
import os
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
sys.path.insert(0, str(F / "inputs"))
from typing_retain import scoped_environment

def sha(data): return hashlib.sha256(data).hexdigest()

def selected(path):
    raw = read(guarded(path))
    data = raw
    scoped = False
    if path.suffix == ".json":
        value, scoped = scoped_environment(json.loads(raw))
        if scoped: data = (json.dumps(value, sort_keys=True)+"\n").encode()
    return raw, data, scoped

def artifact_bytes():
    seen = set()
    size = 0
    for directory, dirs, files in os.walk(guarded(F)):
        dirs[:] = [name for name in dirs if name not in ("parameters.bin","compression_prover_key.bin")]
        for name in files:
            if name in ("parameters.bin","compression_prover_key.bin"): continue
            stat = guarded(Path(directory) / name).stat()
            key = (stat.st_dev, stat.st_ino)
            if key not in seen: size += stat.st_size; seen.add(key)
    return size

def main():
    stage = guarded(P / "typing-comparisons-retention001")
    if len(sys.argv)>1 and sys.argv[1] == "publish":
        run = "typing-comparisons-retain001"
        receipt = json.loads(read(guarded(E / run / "receipt.json")))
        after = json.loads(read(guarded(E / (run+"-source-after.json"))))
        if receipt["exit_code"] != 0 or not receipt["tree_empty"] or not receipt["group_empty"] or not after["source_unchanged"]:
            raise ValueError("ComparisonRetentionUnclosed")
        manifest = json.loads(read(guarded(stage / "manifest.json")))
        if sha(read(Path(__file__))) != manifest["controller_sha256"]:
            raise ValueError("ComparisonRetentionControllerChanged")
    else:
        # All source producers are closed. Failed development/control fixtures
        # remain failures rather than being reclassified as accepted controls.
        expected = {"typing-comparisons-proof001":0,"typing-comparisons-metadata001":0,
            "typing-comparisons-model001":1,"typing-comparisons-model002":0,
            "typing-comparisons-weak001":0,"typing-comparisons-axiom001":0,
            "typing-comparisons-benign001":0,"comparison-smoke001":1,
            "comparison-smoke002":1,"comparison-smoke003":1,"comparison-smoke004":1,
            "comparison-smoke005":0,"allocation-phase8-red":1,"allocation-phase8-green":0,
            "history-canonical-domain001":0}
        archived = json.loads(read(guarded(E/"cleanup-receipt-archive033-manifest.json")))
        for run, code in expected.items():
            path=guarded(E/run/"receipt.json")
            if path.exists(): raw=read(path)
            else:
                row=next(item for item in archived["entries"] if item["original_path"]==str(path.relative_to(F)))
                packed=read(guarded(F/row["gzip_path"]))
                if sha(packed)!=row["gzip_sha256"]:raise ValueError("ComparisonReceiptArchive")
                with gzip.GzipFile(fileobj=io.BytesIO(packed)) as source: raw=source.read(32*1024**2+1)
                if len(raw)!=row["original_bytes"] or sha(raw)!=row["original_sha256"]:raise ValueError("ComparisonReceiptRoundtrip")
            receipt=json.loads(raw);after=json.loads(read(guarded(E/(run+"-source-after.json"))))
            if receipt["exit_code"]!=code or not receipt["tree_empty"] or not receipt["group_empty"] or not after["source_unchanged"]:raise ValueError("ComparisonSourceUnclosed")
        stage.mkdir(mode=0o700, exist_ok=False)
        guarded(stage / "controller.py").write_bytes(read(Path(__file__)))
        rows = []
        seen = set()
        unique = {}
        def add(path):
            path = guarded(path)
            relative = str(path.relative_to(P))
            if relative in seen: return
            seen.add(relative)
            raw, data, scoped = selected(path)
            digest = sha(data)
            replay = path.name == "wrong-root-proof.jsonl" or (path.name == "stdout.txt" and path.parent.name == "export-roots")
            row = {"private_path":relative,"private_bytes":len(raw),"private_sha256":sha(raw),"private_mode":stat.S_IMODE(path.stat().st_mode),
                "decoded_bytes":len(data),"decoded_sha256":digest,"environment_scoped":scoped,
                "archive_member":digest+".payload","complete_replay":replay}
            rows.append(row)
            unique.setdefault(digest, row)
        def walk(directory):
            for child in sorted(guarded(directory).iterdir()):
                if child.name in ("parameters.bin","compression_prover_key.bin"): raise ValueError("ComparisonProtectedComponent")
                child = guarded(child)
                if child.is_dir():
                    if child.name not in {"imports","compiled","host-tools","target",".git"}: walk(child)
                elif child.suffix in {".json",".jsonl",".txt",".lean",".rs",".py",".llbc",".toml",".lock",".c"}: add(child)
        for path in sorted(guarded(P / "typing-proofs").iterdir()):
            if path.name.startswith("comparisons"): walk(path)
        for candidate in ["typingcandidate008","typingcandidate010","typingcandidate013"]:
            walk(P / "typing-extractions" / candidate)
            project = guarded(P / candidate)
            add(project / "candidate-subject.json")
            subject = json.loads(read(project / "candidate-subject.json"))
            for item in subject["files"]: add(project / item["path"])
        for name in ["model005","model011","model013"]: walk(P / "typing-models" / name)
        walk(P / "comparison-smokes")
        native=guarded(stage/"native-source");native.mkdir()
        for rel in ["crates/behavior-core/src/semantic/types.rs","crates/behavior-store/tests/history_identity_reuse.rs"]:
            data=read(guarded(R/rel));target=guarded(native/rel);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data);add(target)
        archive_path = guarded(stage / "inputs.tar.xz")
        members = []
        #32MiB dictionary retains sharing between complete23MiB good/bad terms.
        with tarfile.open(archive_path,"w:xz",preset=8) as archive:
            for digest, row in sorted(unique.items(), key=lambda pair:(pair[1]["complete_replay"],pair[1]["private_path"])):
                raw, data, scoped = selected(P / row["private_path"])
                if sha(raw) != row["private_sha256"] or sha(data) != digest or scoped != row["environment_scoped"]:
                    raise ValueError("ComparisonRetentionInputChanged")
                info = tarfile.TarInfo(row["archive_member"])
                info.size = len(data); info.mode = 0o600; info.mtime = 0
                archive.addfile(info,io.BytesIO(data))
                members.append({"name":info.name,"bytes":len(data),"sha256":digest})
        manifest = {"format":"core038.typing-comparisons-retention.v1","entries":rows,"members":members,
            "controller_sha256":sha(read(Path(__file__))),"archive_bytes":archive_path.stat().st_size,
            "archive_sha256":sha(read(archive_path)),"whole_product_complete":False,
            "scope":"Complete closed common-nominal law development/baseline/actual-metadata-omission/wrong-model/type/axiom/benign inputs, complete baseline/benign/metadata candidate source inventories and extraction/models, exact original native type owner and canonical-domain test, and ALL complete good/bad replay terms. Initial namespace/timeout/proof/deprecation smoke failures and first wrong-model fixture failure keep their actual statuses. Full ordering/public dispatch and native heap/library adequacy remain open. Only explicitly marked inherited environment fields are scoped; original private input hashes remain. Compiled/import caches are excluded, with complete bindings retained in subjects. Standard tar/xz, content-addressed duplicate members; no custom proof delta or assumed native/library correspondence."}
        guarded(stage / "manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    archive_path = guarded(stage / "inputs.tar.xz")
    if sha(read(archive_path)) != manifest["archive_sha256"]:
        raise ValueError("ComparisonRetentionArchiveHash")
    with tarfile.open(archive_path,"r:xz") as archive:
        if archive.getnames() != [row["name"] for row in manifest["members"]]:
            raise ValueError("ComparisonRetentionMemberInventory")
        for row in manifest["members"]:
            data = archive.extractfile(row["name"]).read()
            if len(data) != row["bytes"] or sha(data) != row["sha256"]:
                raise ValueError("ComparisonRetentionRoundtrip")
    for row in manifest["entries"]:
        raw, data, scoped = selected(P / row["private_path"])
        if sha(raw) != row["private_sha256"] or sha(data) != row["decoded_sha256"] or scoped != row["environment_scoped"] or stat.S_IMODE(guarded(P/row["private_path"]).stat().st_mode)!=row["private_mode"]:
            raise ValueError("ComparisonRetentionPrivateInputChanged")
    if len(sys.argv)>1 and sys.argv[1] == "publish":
        needed = manifest["archive_bytes"] + len(read(stage / "manifest.json")) + len(read(stage / "controller.py"))
        if artifact_bytes() + needed + 200000 > 67108864:
            raise ValueError("ComparisonRetentionNeedsArtifactHeadroom")
        output = guarded(E / "typing-comparisons-001"); output.mkdir(exist_ok=False)
        for name in ["inputs.tar.xz","manifest.json","controller.py"]:
            data = read(guarded(stage / name)); target = guarded(output / name)
            target.write_bytes(data)
            if read(target) != data: raise ValueError("ComparisonRetentionPublication")
    print(json.dumps({"files":len(manifest["entries"]),"unique_members":len(manifest["members"]),
        "replay_references":sum(row["complete_replay"] for row in manifest["entries"]),
        "archive_bytes":manifest["archive_bytes"],"published":len(sys.argv)>1 and sys.argv[1] == "publish"}))

if __name__ == "__main__": main()
