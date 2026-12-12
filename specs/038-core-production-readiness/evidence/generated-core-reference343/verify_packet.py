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
    assert index["format"] == "core038.generated-core-reference343.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage343.tar.xz.part{number:02}"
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

    product=read("result.json")
    assert product["exit"]==0 and product["source"]["tree"]=="3a5713d429de2a52feacbe493f137715fce5d9ae"
    for name,pin in product["products"].items():
        assert pin==binding(files["generated/"+name])
    projection=read("projection-comparison.json")
    assert projection["after"]["input"]==product["input"]
    assert projection["after"]["tree"]==projection["before"]["tree"]==product["source"]["tree"]
    assert projection["before"]["input"]!=projection["after"]["input"]
    assert len(projection["before"]["block_size_parameters"])==2 and len(projection["after"]["block_size_parameters"])==1
    marker=b"def admit.typecheck.Ctx.finish_operator\n"
    old=files["prior-raw-Funs.lean"]
    new=files["generated/Funs.lean"]
    assert old[old.index(marker):]==new[new.index(marker):]
    assert files["project/Constructor324/Funs.lean"]==new
    assert files["project/Constructor324/Types.lean"]==files["generated/Types.lean"]
    for name in ("Constructor324-Funs","ConstructorSelection","OperandCollection","OperandAdmission","ReferenceConstruction","TypeClone"):
        result=read("logs/"+name+".json")
        loc="project/Constructor324/Funs.lean" if name=="Constructor324-Funs" else "project/"+name+".lean"
        assert result["exit"]==0 and result["source"]==binding(files[loc])
    renamed=read("axiom-origin-comparison.json")["replacements"]
    assert len(renamed)==3 and {row["before"].rsplit(".",1)[-1] for row in renamed}=={"TRUNC_SIDE","new","finalize_variable_core"}
    for row in renamed:
        assert row["before"]!=row["after"] and "sha2-0.10.9/src/core_api.rs" in row["origin"]
        assert ("`"+row["after"]).encode() in files["project/ReplayReferenceConstruction.lean"]
    for label,expected in (("constructor-fresh-kernel",0),("constructor-substituted-proof",1),("WrongReferenceConstruction",1)):
        receipt=read("logs/"+label+".json")
        assert receipt["exit"]==expected and receipt["log"]==binding(files["logs/"+label+".log"])
    assert b"Fresh default kernel accepted 3 roots" in files["logs/constructor-fresh-kernel.log"]
    assert b"Selected closure contained 6116 declarations" in files["logs/constructor-fresh-kernel.log"]
    assert b"(kernel) declaration type mismatch" in files["logs/constructor-substituted-proof.log"]
    failure=files["logs/WrongReferenceConstruction.log"]
    assert b"unsolved goals" in failure and b"semantic.types.TypeCode.TypeMismatch" in failure and b"semantic.types.TypeCode.OpNotAllowed" in failure
    assert b"sorryAx" not in files["logs/constructor-axioms.log"]
    whole=read("whole/result.json")
    prior=read("whole/prior-result.json")
    assert whole["source"]==prior["source"] and whole["input"]!=prior["input"]
    assert whole["exit"]==prior["exit"]==2 and not whole["products"] and not prior["products"]
    comparison=read("whole/diagnostic-comparison.json")
    assert comparison["previous_count"]==comparison["count"]==17
    assert not comparison["added"] and not comparison["removed"]
    assert read("whole/whole340-receipt.json")["stdout"]==binding(files["whole/whole340.stdout"])
    return {"direct_Lean_elaboration":True,"fresh_roots":3,"axiom_renamings":3,"kernel_declarations":6116,
            "wrong_diagnostic_rejected":True,"whole_admission_diagnostics":17}


if __name__=="__main__":
    print(verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).absolute().parent))
