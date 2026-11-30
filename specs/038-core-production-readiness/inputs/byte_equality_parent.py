"""Verify unchanged published source ancestry; new complete proofs are retained separately."""
import gzip,hashlib,io,json,stat,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/"specs/038-core-production-readiness";P=Path("/var/tmp/behavior-ir-core036-v2/w039")
sys.path.insert(0,str(R/"experiments/kernel037"))
from runner import read,guarded
CONFIG_SHA="ba88dde7c1b11b12b9749b3d375fd47534cf8b36bac4973f28e2232145470183"
def sha(data):return hashlib.sha256(data).hexdigest()
def validate_parent(index_bytes=None,manifest_bytes=None,archive_bytes=None):
    raw=read(guarded(F/"inputs/byte-proof-parent001.json"))
    if sha(raw)!=CONFIG_SHA:raise ValueError("ByteParentConfiguration")
    config=json.loads(raw)
    index_bytes=read(guarded(F/config["index"]["path"])) if index_bytes is None else index_bytes
    if sha(index_bytes)!=config["index"]["sha256"]:raise ValueError("ByteParentIndex")
    packed=read(guarded(F/config["manifest_gzip"]["path"]))
    if sha(packed)!=config["manifest_gzip"]["sha256"]:raise ValueError("ByteParentGzip")
    if manifest_bytes is None:
        with gzip.GzipFile(fileobj=io.BytesIO(packed)) as stream:manifest_bytes=stream.read(32*1024**2+1)
    if len(manifest_bytes)>32*1024**2 or sha(manifest_bytes)!=config["decoded_manifest_sha256"]:raise ValueError("ByteParentManifest")
    if read(guarded(Path(config["private_manifest"])))!=manifest_bytes:raise ValueError("ByteParentPrivateManifest")
    manifest=json.loads(manifest_bytes)
    archive_bytes=read(guarded(F/config["archive"]["path"])) if archive_bytes is None else archive_bytes
    if len(archive_bytes)!=config["archive"]["bytes"] or sha(archive_bytes)!=config["archive"]["sha256"]:raise ValueError("ByteParentArchive")
    with tarfile.open(fileobj=io.BytesIO(archive_bytes),mode="r:xz") as archive:
        if archive.getnames()!=[row["name"] for row in manifest["members"]]:raise ValueError("ByteParentMembers")
        for row in manifest["members"]:
            if row["bytes"]>32*1024**2:raise ValueError("ByteParentMemberBound")
            value=archive.extractfile(row["name"]).read(row["bytes"]+1)
            if len(value)!=row["bytes"] or sha(value)!=row["sha256"]:raise ValueError("ByteParentMemberBytes")
    for row in manifest["entries"]:
        relative=Path(row["private_path"])
        if relative.is_absolute() or ".." in relative.parts:raise ValueError("ByteParentPrivatePath")
        path=guarded(P/relative);data=read(path)
        if len(data)!=row["private_bytes"] or sha(data)!=row["private_sha256"] or stat.S_IMODE(path.stat().st_mode)!=row["private_mode"]:raise ValueError("ByteParentPrivateBytes")
    return {"configuration_sha256":CONFIG_SHA,"index_sha256":config["index"]["sha256"],"archive":config["archive"],"decoded_manifest_sha256":config["decoded_manifest_sha256"],"private_references":len(manifest["entries"]),"archive_members":len(manifest["members"]),"native_adequacy_proved":False}
def controls():
    result=validate_parent();config=json.loads(read(guarded(F/"inputs/byte-proof-parent001.json")))
    index=json.loads(read(guarded(F/config["index"]["path"])));index["native_adequacy_proved"]=True
    raw_manifest=read(guarded(Path(config["private_manifest"])));changed_manifest=json.loads(raw_manifest);changed_manifest["whole_product_complete"]=True
    archive=read(guarded(F/config["archive"]["path"]))
    cases=[("cochanged_index",{"index_bytes":json.dumps(index).encode(),"archive_bytes":archive+b"changed"},"ByteParentIndex"),
        ("changed_manifest",{"manifest_bytes":json.dumps(changed_manifest).encode()},"ByteParentManifest"),
        ("changed_archive",{"archive_bytes":archive+b"changed"},"ByteParentArchive")]
    for label,kwargs,reason in cases:
        try:validate_parent(**kwargs)
        except ValueError as error:
            if str(error)!=reason:raise
        else:raise ValueError("ByteParentSubstitutionEscaped")
        result[label+"_rejected"]=True
    result["unmodified_parent_accepted"]=True
    guarded(P/"byte-equality-parent-controls001.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))
if __name__=="__main__":controls()
