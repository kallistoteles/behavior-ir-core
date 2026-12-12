"""Verify the frozen Rust inputs, native comparisons, translator trials and Lean diagnostics."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile


def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def unpack(root):
    index = json.loads((root / "archive-index.json").read_bytes())
    assert index["format"] == "core038.associated-projection339.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage339.tar.xz.part{number:02}"
        part = (root / item["name"]).read_bytes()
        assert 0 < len(part) <= 45_000 and binding(part) == item["binding"]
        payload.extend(part)
    assert binding(payload) == index["archive"] and len(payload) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=BytesIO(payload), mode="r:xz") as archive:
        for member in archive:
            path = PurePosixPath(member.name)
            assert member.isfile() and member.size <= 16 * 1024**2
            assert not path.is_absolute() and ".." not in path.parts
            assert member.name not in files and member.name in index["files"]
            files[member.name] = archive.extractfile(member).read()
            assert binding(files[member.name]) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files


def verify(root):
    files=unpack(root)

    def read(name):
        return json.loads(files[name])

    old=read("reproducer/baseline-result.json")
    assert old["acquisition"]["exit"]==old["translation_exit"]==0
    assert b"Allowed Clause0_Clause0_Clause0_Block" in files["reproducer/baseline-lean.log"]
    assert b"Allowed Clause0_Clause1_Clause0_Block" in files["reproducer/baseline-lean.log"]
    assert old["acquisition"]["source"]["src/lib.rs"]==binding(files["reproducer/lib.rs"])
    old_ir=json.loads(files["reproducer/baseline-diamond.llbc"])
    assert old["acquisition"]["llbc"]==binding(files["reproducer/baseline-diamond.llbc"])

    def counts(ir):
        result={}
        for decl in ir["translated"]["trait_decls"]:
            if not decl:
                continue
            path="::".join(part["Ident"][0] for part in decl["item_meta"]["name"] if "Ident" in part)
            if path in ("associated_size_control::Encodes","associated_size_control::Separate"):
                result[path.rsplit("::",1)[1]]=len(decl["generics"]["types"])
        return result

    assert counts(old_ir)=={"Encodes":3,"Separate":3}
    older=read("compiler/first-build.json")
    assert older["exit"]!=0
    assert b"cannot find -lLLVM-23-rust-1.100.0-nightly" in files["compiler/first-build.log"]
    assert read("compiler/sdk-result.json")["compiler"].startswith("rustc 1.100.0-nightly (923c95cdf")
    build=read("compiler/build.json")
    assert build["log"]==binding(files["compiler/build.log"])
    candidate={"build_exit":build["exit"],"fixture":None}
    if "compiler/compiler-result.json" in files:
        compiler=read("compiler/compiler-result.json")
        assert build["exit"]==0 and build["stop"] is None
        assert compiler["patch"]==binding(files["compiler/charon.patch"])
        assert compiler["base"]=="454586e9b770231e66d2062993e632dfc06463e2"
    if "reproducer/trial-result.json" in files:
        new=read("reproducer/trial-result.json")
        assert new["acquisition"]["source"]==old["acquisition"]["source"]
        assert new["acquisition"]["compiler"]==compiler["binaries"]
        assert new["acquisition"]["exit"]==new["translation_exit"]==0
        new_ir=json.loads(files["reproducer/trial-diamond.llbc"])
        assert new["acquisition"]["llbc"]==binding(files["reproducer/trial-diamond.llbc"])
        actual=counts(new_ir)
        fixture_proof=None
        if "reproducer/ProjectionFixture.json" in files:
            trial=read("reproducer/ProjectionFixture.json")
            fixture_proof=trial["exit"]
            assert trial["source"]==binding(files["reproducer/ProjectionFixture.lean"])
        candidate["fixture"]={"before":counts(old_ir),"after":actual,"proof_exit":fixture_proof}

    for unit in ("OperandCollection","OperandAdmission","ReferenceConstruction"):
        rec=read("proof/"+unit+".json")
        assert rec["exit"]==0 and rec["source"]==binding(files["proof/"+unit+".lean"])
    ok=read("proof/fresh-kernel.json")
    no=read("proof/substituted-proof.json")
    assert ok["exit"]==0 and no["exit"]!=0
    assert b"Fresh default kernel accepted 3 roots" in files["proof/fresh-kernel.log"]
    assert b"Selected closure contained 6116 declarations" in files["proof/fresh-kernel.log"]
    assert b"type mismatch" in files["proof/substituted-proof.log"]
    for name in ("fresh-kernel","substituted-proof","axioms"):
        assert read(f"proof/{name}.json")["log"]==binding(files[f"proof/{name}.log"])
    assert b"sorryAx" not in files["proof/axioms.log"]
    return {"proof_roots":3,"kernel_declarations":6116,"compiler_trial":candidate}


if __name__=="__main__":
    print(verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).absolute().parent))
