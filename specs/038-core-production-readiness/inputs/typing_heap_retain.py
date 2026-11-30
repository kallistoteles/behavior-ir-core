"""Preserve the complete closed heap-view proofs and selected source intake."""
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
    stage = guarded(P / "heap-equality-retention001")
    if len(sys.argv)>1 and sys.argv[1] == "publish":
        run = "heap-equality-retain001"
        receipt = json.loads(read(guarded(E / run / "receipt.json")))
        after = json.loads(read(guarded(E / (run+"-source-after.json"))))
        if receipt["exit_code"] != 0 or not receipt["tree_empty"] or not receipt["group_empty"] or not after["source_unchanged"]:
            raise ValueError("HeapEqualityRetentionUnclosed")
        manifest = json.loads(read(guarded(stage / "manifest.json")))
        if sha(read(Path(__file__))) != manifest["controller_sha256"]:
            raise ValueError("HeapEqualityRetentionControllerChanged")
    else:
        # All source producers are closed. Failed development/control fixtures
        # remain failures rather than being reclassified as accepted controls.
        expected = {"native-equality-source001":0,"native-equality-source-controls001":0,
            "native-equality-binding-controls001":0,"heap-equality-proof001":1,
            "heap-equality-proof002":-9,"heap-equality-proof003":0,
            "heap-equality-weak001":0,"heap-equality-axiom001":0,
            "heap-equality-model001":0,"heap-equality-benign001":-9,
            "heap-equality-benign002":-9,"heap-equality-benign003":0,
            "heap-equality-chain001":0}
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
                if child.name in ("parameters.bin","compression_prover_key.bin"): raise ValueError("HeapEqualityProtectedComponent")
                child = guarded(child)
                if child.is_dir():
                    if child.name not in {"imports","compiled","host-tools","target",".git"}: walk(child)
                elif child.suffix in {".json",".jsonl",".txt",".lean",".rs",".py",".llbc",".toml",".lock",".c"}: add(child)
        for path in sorted(guarded(P / "typing-proofs").iterdir()):
            if path.name.startswith("heapeq"): walk(path)
        for candidate in ["typingcandidate008","typingcandidate010"]:
            walk(P / "typing-extractions" / candidate)
            project = guarded(P / candidate)
            add(project / "candidate-subject.json")
            subject = json.loads(read(project / "candidate-subject.json"))
            for item in subject["files"]: add(project / item["path"])
        for name in ["model005","model011"]: walk(P / "typing-models" / name)
        for group in ["native-equality-sources001","native-typing-library001"]:walk(P/group)
        for name in ["LICENSE-MIT","LICENSE-APACHE"]:add(P/"native-typing-library001/native"/name)
        snapshots=guarded(stage/"bound-inputs");snapshots.mkdir()
        selected_inputs=[F/"inputs"/name for name in ["native-equality-source-plan001.json","native-equality-binding001.json","native_equality_sources.py","heap-equality-roots.json","typing_proof.py","typing_heap_cleanup.py","model_gate.py","typing_chain_test.py","run.py"]]
        selected_inputs.append(F/"model/TypingPrimitives/HeapEquality.lean")
        binding=json.loads(read(F/"inputs/native-equality-binding001.json"))
        selected_inputs.extend(Path(row["path"]) for row in binding["files"] if Path(row["path"]).is_relative_to(F))
        for path in dict.fromkeys(selected_inputs):
            target=guarded(snapshots/path.relative_to(F));target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(read(guarded(path)));add(target)
        add(P/"native-equality-binding-controls001.json")
        native=guarded(stage/"native-source");native.mkdir()
        for rel in ["crates/behavior-core/src/semantic/types.rs"]:
            data=read(guarded(R/rel));target=guarded(native/rel);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data);add(target)
        archive_path = guarded(stage / "inputs.tar.xz")
        members = []
        #32MiB dictionary retains sharing between complete23MiB good/bad terms.
        with tarfile.open(archive_path,"w:xz",preset=8) as archive:
            for digest, row in sorted(unique.items(), key=lambda pair:(pair[1]["complete_replay"],pair[1]["private_path"])):
                raw, data, scoped = selected(P / row["private_path"])
                if sha(raw) != row["private_sha256"] or sha(data) != digest or scoped != row["environment_scoped"]:
                    raise ValueError("HeapEqualityRetentionInputChanged")
                info = tarfile.TarInfo(row["archive_member"])
                info.size = len(data); info.mode = 0o600; info.mtime = 0
                archive.addfile(info,io.BytesIO(data))
                members.append({"name":info.name,"bytes":len(data),"sha256":digest})
        manifest = {"format":"core038.heap-equality-retention.v1","entries":rows,"members":members,
            "controller_sha256":sha(read(Path(__file__))),"archive_bytes":archive_path.stat().st_size,
            "archive_sha256":sha(read(archive_path)),"whole_product_complete":False,
            "scope":"Complete closed typed immutable heap/source-algorithm abstraction, two positive6-root fresh checks, wrong model/type/axiom controls, selected equality source intake and frozen36-file binding controls. The initial expected-root namespace failure and three cache-stopped positive attempts retain failure status. Complete baseline/benign candidate source inventories/extractions/models, original production type owner and ALL complete good/bad literal proof inputs are retained. The12 newly collected source files and earlier source parent, including Rust MIT/Apache licenses, are retained. This is not a full native transitive library/memory/intrinsic/UTF-8 adequacy proof. Full Core P1-P8 remain open. Only explicitly marked inherited environment fields are scoped; original private bytes/modes/hashes remain bound. Compiled/import caches are excluded with bindings. Standard tar/xz and gzip manifest; no custom proof codec or assumed application correctness."}
        guarded(stage / "manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    archive_path = guarded(stage / "inputs.tar.xz")
    if sha(read(archive_path)) != manifest["archive_sha256"]:
        raise ValueError("HeapEqualityRetentionArchiveHash")
    with tarfile.open(archive_path,"r:xz") as archive:
        if archive.getnames() != [row["name"] for row in manifest["members"]]:
            raise ValueError("HeapEqualityRetentionMemberInventory")
        for row in manifest["members"]:
            data = archive.extractfile(row["name"]).read()
            if len(data) != row["bytes"] or sha(data) != row["sha256"]:
                raise ValueError("HeapEqualityRetentionRoundtrip")
    for row in manifest["entries"]:
        raw, data, scoped = selected(P / row["private_path"])
        if sha(raw) != row["private_sha256"] or sha(data) != row["decoded_sha256"] or scoped != row["environment_scoped"] or stat.S_IMODE(guarded(P/row["private_path"]).stat().st_mode)!=row["private_mode"]:
            raise ValueError("HeapEqualityRetentionPrivateInputChanged")
    if len(sys.argv)>1 and sys.argv[1] == "publish":
        payloads={"inputs.tar.xz":read(archive_path),"manifest.json.gz":gzip.compress(read(stage/"manifest.json"),mtime=0),"controller.py":read(stage/"controller.py")}
        if artifact_bytes()+sum(map(len,payloads.values()))+200000>67108864:raise ValueError("HeapRetentionNeedsArtifactHeadroom")
        output=guarded(E/"heap-equality-001");output.mkdir(exist_ok=False)
        for name,data in payloads.items():
            target=guarded(output/name);target.write_bytes(data)
            if read(target)!=data:raise ValueError("HeapRetentionPublication")
        with gzip.GzipFile(fileobj=io.BytesIO(read(output/"manifest.json.gz"))) as stream:decoded=stream.read(32*1024**2+1)
        if decoded!=read(stage/"manifest.json"):raise ValueError("HeapManifestRoundtrip")
    print(json.dumps({"files":len(manifest["entries"]),"unique_members":len(manifest["members"]),
        "replay_references":sum(row["complete_replay"] for row in manifest["entries"]),
        "archive_bytes":manifest["archive_bytes"],"published":len(sys.argv)>1 and sys.argv[1] == "publish"}))

if __name__ == "__main__": main()
