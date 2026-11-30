"""Preserve complete operands-law inputs, including all literal replay bytes."""
import hashlib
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
    for directory, _, files in os.walk(guarded(E)):
        for name in files:
            stat = guarded(Path(directory) / name).stat()
            key = (stat.st_dev, stat.st_ino)
            if key not in seen: size += stat.st_size; seen.add(key)
    return size

def main():
    stage = guarded(P / "typing-operands-retention001")
    if len(sys.argv)>1 and sys.argv[1] == "publish":
        run = "typing-operands-retain001"
        receipt = json.loads(read(guarded(E / run / "receipt.json")))
        after = json.loads(read(guarded(E / (run+"-source-after.json"))))
        if receipt["exit_code"] != 0 or not receipt["tree_empty"] or not receipt["group_empty"] or not after["source_unchanged"]:
            raise ValueError("OperandsRetentionUnclosed")
        manifest = json.loads(read(guarded(stage / "manifest.json")))
        if sha(read(Path(__file__))) != manifest["controller_sha256"]:
            raise ValueError("OperandsRetentionControllerChanged")
    else:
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
            row = {"private_path":relative,"private_bytes":len(raw),"private_sha256":sha(raw),
                "decoded_bytes":len(data),"decoded_sha256":digest,"environment_scoped":scoped,
                "archive_member":digest+".payload","complete_replay":replay}
            rows.append(row)
            unique.setdefault(digest, row)
        def walk(directory):
            for child in sorted(guarded(directory).iterdir()):
                child = guarded(child)
                if child.is_dir():
                    if child.name not in {"imports","compiled","host-tools","target",".git"}: walk(child)
                elif child.suffix in {".json",".jsonl",".txt",".lean",".rs",".py",".llbc",".toml",".lock",".c"}: add(child)
        for path in sorted(guarded(P / "typing-proofs").iterdir()):
            if path.name.startswith("operands"): walk(path)
        for candidate in ["typingcandidate016"]:
            walk(P / "typing-extractions" / candidate)
            project = guarded(P / candidate)
            add(project / "candidate-subject.json")
            subject = json.loads(read(project / "candidate-subject.json"))
            for item in subject["files"]:
                if item["changed"] or item["path"] == "Cargo.lock": add(project / item["path"])
        for name in ["model016"]: walk(P / "typing-models" / name)
        for name in ["aritycontrol001","aritycontrol002"]: walk(P / "typing-comparisons" / name)
        for name in ["typing-axiom-diagnostic001","typing-axiom-diagnostic002"]: walk(P / name)
        archive_path = guarded(stage / "inputs.tar.xz")
        members = []
        #32MiB dictionary retains sharing between complete28MiB good/bad terms.
        with tarfile.open(archive_path,"w:xz",preset=8) as archive:
            for digest, row in sorted(unique.items(), key=lambda pair:(pair[1]["complete_replay"],pair[1]["private_path"])):
                raw, data, scoped = selected(P / row["private_path"])
                if sha(raw) != row["private_sha256"] or sha(data) != digest or scoped != row["environment_scoped"]:
                    raise ValueError("OperandsRetentionInputChanged")
                info = tarfile.TarInfo(row["archive_member"])
                info.size = len(data); info.mode = 0o600; info.mtime = 0
                archive.addfile(info,io.BytesIO(data))
                members.append({"name":info.name,"bytes":len(data),"sha256":digest})
        manifest = {"format":"core038.typing-operands-retention.v1","entries":rows,"members":members,
            "controller_sha256":sha(read(Path(__file__))),"archive_bytes":archive_path.stat().st_size,
            "archive_sha256":sha(read(archive_path)),"whole_product_complete":False,
            "scope":"Exact selected closed source/model/proof/control inputs and ALL complete good/bad replay terms. Only explicitly marked inherited environment fields are scoped; original private input hashes remain. Compiled/import caches are excluded, with complete bindings retained in subjects. Standard tar/xz, content-addressed duplicate members; no custom proof delta or assumed native/library correspondence."}
        guarded(stage / "manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    archive_path = guarded(stage / "inputs.tar.xz")
    if sha(read(archive_path)) != manifest["archive_sha256"]:
        raise ValueError("OperandsRetentionArchiveHash")
    with tarfile.open(archive_path,"r:xz") as archive:
        if archive.getnames() != [row["name"] for row in manifest["members"]]:
            raise ValueError("OperandsRetentionMemberInventory")
        for row in manifest["members"]:
            data = archive.extractfile(row["name"]).read()
            if len(data) != row["bytes"] or sha(data) != row["sha256"]:
                raise ValueError("OperandsRetentionRoundtrip")
    for row in manifest["entries"]:
        raw, data, scoped = selected(P / row["private_path"])
        if sha(raw) != row["private_sha256"] or sha(data) != row["decoded_sha256"] or scoped != row["environment_scoped"]:
            raise ValueError("OperandsRetentionPrivateInputChanged")
    if len(sys.argv)>1 and sys.argv[1] == "publish":
        needed = manifest["archive_bytes"] + len(read(stage / "manifest.json")) + len(read(stage / "controller.py"))
        if artifact_bytes() + needed + 200000 > 67108864:
            raise ValueError("OperandsRetentionNeedsArtifactHeadroom")
        output = guarded(E / "typing-operands-001"); output.mkdir(exist_ok=False)
        for name in ["inputs.tar.xz","manifest.json","controller.py"]:
            data = read(guarded(stage / name)); target = guarded(output / name)
            target.write_bytes(data)
            if read(target) != data: raise ValueError("OperandsRetentionPublication")
    print(json.dumps({"files":len(manifest["entries"]),"unique_members":len(manifest["members"]),
        "replay_references":sum(row["complete_replay"] for row in manifest["entries"]),
        "archive_bytes":manifest["archive_bytes"],"published":len(sys.argv)>1 and sys.argv[1] == "publish"}))

if __name__ == "__main__": main()
