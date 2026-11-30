"""Preserve complete new byte-view proofs using immutable published source ancestry."""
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
from byte_equality_parent import validate_parent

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
    parent_source_evidence=validate_parent()
    stage = guarded(P / "byte-equality-retention001")
    if len(sys.argv)>1 and sys.argv[1] == "publish":
        run = "byte-equality-retain001"
        receipt = json.loads(read(guarded(E / run / "receipt.json")))
        after = json.loads(read(guarded(E / (run+"-source-after.json"))))
        if receipt["exit_code"] != 0 or not receipt["tree_empty"] or not receipt["group_empty"] or not after["source_unchanged"]:
            raise ValueError("ByteEqualityRetentionUnclosed")
        manifest = json.loads(read(guarded(stage / "manifest.json")))
        if sha(read(Path(__file__))) != manifest["controller_sha256"]:
            raise ValueError("ByteEqualityRetentionControllerChanged")
    else:
        # All source producers are closed. Failed development/control fixtures
        # remain failures rather than being reclassified as accepted controls.
        expected = {"byte-equality-smoke001":0,"byte-equality-smoke002":1,"byte-equality-smoke003":0,
            "byte-equality-proof001":-9,"byte-equality-proof002":0,"byte-equality-model001":0,
            "byte-equality-scalar001":0,"byte-equality-weak001":0,"byte-equality-axiom001":0,
            "byte-equality-benign001":0,"byte-equality-chain001":0,"byte-equality-parent001":0}
        for run, code in expected.items():
            receipt=json.loads(read(guarded(E/run/"receipt.json")))
            after=json.loads(read(guarded(E/(run+"-source-after.json"))))
            if receipt["exit_code"]!=code or not receipt["tree_empty"] or not receipt["group_empty"] or not after["source_unchanged"]:raise ValueError("HeapSourceUnclosed")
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
                if child.name in ("parameters.bin","compression_prover_key.bin"): raise ValueError("ByteEqualityProtectedComponent")
                child = guarded(child)
                if child.is_dir():
                    if child.name not in {"imports","compiled","host-tools","target",".git"}: walk(child)
                elif child.suffix in {".json",".jsonl",".txt",".lean",".rs",".py",".llbc",".toml",".lock",".c"}: add(child)
        for path in sorted(guarded(P / "typing-proofs").iterdir()):
            if path.name.startswith("byteeq"): walk(path)
        walk(P/"byte-equality-smokes")
        snapshots=guarded(stage/"bound-inputs");snapshots.mkdir()
        selected_inputs=[F/"inputs"/name for name in ["byte-equality-roots.json","byte-proof-parent001.json","byte_equality_parent.py","byte_equality_smoke.py","typing_proof.py","typing_heap_cleanup.py","model_gate.py","typing_chain_test.py","run.py"]]
        selected_inputs.append(F/"model/TypingPrimitives/ByteEquality.lean")
        for path in selected_inputs:
            target=guarded(snapshots/path.relative_to(F));target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(read(guarded(path)));add(target)
        add(P/"byte-equality-parent-controls001.json")
        archive_path = guarded(stage / "inputs.tar.xz")
        members = []
        #32MiB dictionary retains sharing between complete23MiB good/bad terms.
        with tarfile.open(archive_path,"w:xz",preset=8) as archive:
            for digest, row in sorted(unique.items(), key=lambda pair:(pair[1]["complete_replay"],pair[1]["private_path"])):
                raw, data, scoped = selected(P / row["private_path"])
                if sha(raw) != row["private_sha256"] or sha(data) != digest or scoped != row["environment_scoped"]:
                    raise ValueError("ByteEqualityRetentionInputChanged")
                info = tarfile.TarInfo(row["archive_member"])
                info.size = len(data); info.mode = 0o600; info.mtime = 0
                archive.addfile(info,io.BytesIO(data))
                members.append({"name":info.name,"bytes":len(data),"sha256":digest})
        manifest = {"format":"core038.byte-equality-retention.v1","entries":rows,"members":members,
            "controller_sha256":sha(read(Path(__file__))),"parent_source_evidence":parent_source_evidence,"archive_bytes":archive_path.stat().st_size,
            "archive_sha256":sha(read(archive_path)),"whole_product_complete":False,
            "scope":"Complete new20-root byte/text/scalar/metadata-view/pointer-composition baseline/benign/negative/development inputs and ALL complete good/bad literal proofs, standard tar/xz with a standard gzip manifest. The exact already published heap-equality-001 source/extraction/native-intake archive is an independently verified immutable prerequisite: its index, manifest, every archive member and all430 original private source references/modes recheck unchanged. New proof terms are complete, never deltas. The initial cache-stopped run and unnecessary-simpa warning fixture retain failure status. Compiled/import caches are excluded with bindings. Explicitly marked inherited environment fields retain the earlier scoped treatment. Concrete native field/span/provenance/intrinsic/UTF-8/compiler adequacy and whole P1-P8 remain open."}

        guarded(stage / "manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    archive_path = guarded(stage / "inputs.tar.xz")
    if sha(read(archive_path)) != manifest["archive_sha256"]:
        raise ValueError("ByteEqualityRetentionArchiveHash")
    with tarfile.open(archive_path,"r:xz") as archive:
        if archive.getnames() != [row["name"] for row in manifest["members"]]:
            raise ValueError("ByteEqualityRetentionMemberInventory")
        for row in manifest["members"]:
            data = archive.extractfile(row["name"]).read()
            if len(data) != row["bytes"] or sha(data) != row["sha256"]:
                raise ValueError("ByteEqualityRetentionRoundtrip")
    for row in manifest["entries"]:
        raw, data, scoped = selected(P / row["private_path"])
        if sha(raw) != row["private_sha256"] or sha(data) != row["decoded_sha256"] or scoped != row["environment_scoped"] or stat.S_IMODE(guarded(P/row["private_path"]).stat().st_mode)!=row["private_mode"]:
            raise ValueError("ByteEqualityRetentionPrivateInputChanged")
    if len(sys.argv)>1 and sys.argv[1] == "publish":
        payloads={"inputs.tar.xz":read(archive_path),"manifest.json.gz":gzip.compress(read(stage/"manifest.json"),mtime=0),"controller.py":read(stage/"controller.py")}
        if artifact_bytes()+sum(map(len,payloads.values()))+200000>67108864:raise ValueError("HeapRetentionNeedsArtifactHeadroom")
        output=guarded(E/"byte-equality-001");output.mkdir(exist_ok=False)
        for name,data in payloads.items():
            target=guarded(output/name);target.write_bytes(data)
            if read(target)!=data:raise ValueError("HeapRetentionPublication")
        with gzip.GzipFile(fileobj=io.BytesIO(read(output/"manifest.json.gz"))) as stream:decoded=stream.read(32*1024**2+1)
        if decoded!=read(stage/"manifest.json"):raise ValueError("HeapManifestRoundtrip")
    print(json.dumps({"files":len(manifest["entries"]),"unique_members":len(manifest["members"]),
        "replay_references":sum(row["complete_replay"] for row in manifest["entries"]),
        "archive_bytes":manifest["archive_bytes"],"published":len(sys.argv)>1 and sys.argv[1] == "publish"}))

if __name__ == "__main__": main()
