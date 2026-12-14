"""Verify the joined expression child traversal and native observations."""

import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import tarfile

ROOT = Path(__file__).resolve().parent
TREE = "f991097c41674442399c5141b2b660d536ddb47b"
COMMIT = "99f2e724b1f12222a1bbc53a0d779a8625e4dcf5"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}



def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def read_archive():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.expression-children681.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage681.tar.xz.part{position:02d}"
        piece = (ROOT / row["name"]).read_bytes()
        assert 0 < len(piece) <= 90000 and binding(piece) == row["binding"]
        parts.append(piece)
    archive = b"".join(parts)
    assert binding(archive) == index["archive"] and len(archive) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:xz") as tar:
        for member in tar:
            path = PurePosixPath(member.name)
            assert not path.is_absolute() and ".." not in path.parts and not DENIED.intersection(path.parts)
            assert member.isfile() and member.name not in files and member.size <= 24 * 1024**2
            data = tar.extractfile(member).read()
            assert binding(data) == index["files"][member.name]
            files[member.name] = data
    assert files.keys() == index["files"].keys()
    return files


ORIGINAL = "efe2bfcd169ecfbd61d65ebecdc11b186ab39a23"
VECTOR = "cea6c3af4bcbb893702d74cea3d5ccd1b55fba3c"
TRIAL = "658ba73ee9baf1c8db787042f1f94d965dccd2c9"
OWNER = "crates/behavior-core/src/semantic/expr.rs"
BOUNDS = "crates/behavior-core/src/admit/bounds.rs"
PACKAGE = "DirectVerificationChildrenJoined681"


def verify_capture(files, load, role, raw, tree, code):
    root = f"capture/{role}/"
    subject = load(root + "subject.json")
    scope = load(root + "scope-with-format.json")
    result = load(root + "result-with-format.json")
    acquisition = load(root + raw + "-receipt.json")
    llbc = files[root + raw + ".llbc"]
    assert subject == scope["trial"] == result["trial"] and subject["tree"] == tree
    assert result["exit"] == code and acquisition["exit"] == 0 and acquisition["input_tree"] == tree
    assert acquisition["intermediate"] == result["ir"] == binding(llbc)
    ir = json.loads(llbc)
    options = ir["translated"]["options"]
    assert options["start_from"] == scope["start_from"] and options["opaque"] == scope["opaque"]
    assert not ir["has_errors"] and not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    for label, status in ((raw, 0), ("Direct" + raw, code)):
        receipt = load(root + label + "-receipt.json")
        assert receipt["exit"] == status and receipt["stop"] is None
        for stream in ("stdout", "stderr"):
            assert receipt[stream] == binding(files[f"{root}{label}.{stream}"])
    for name, digest in result["products"].items():
        assert binding(files[root + "generated/" + name]) == digest
    source_role = role if role in ("original", "vector") else "trial"
    for path, digest in scope["exact_sources"].items():
        source = files[f"source/{source_role}/{path}"]
        assert digest == {"blob": blob(source), "binding": binding(source)}
        if path == OWNER or (path == BOUNDS and role == "joined"):
            [entry] = [row for row in ir["translated"]["files"] if row and row["crate_name"] == "behavior_core"
                       and row["name"].get("Local") == path]
            assert entry["contents"].encode() == source
    if role == "original":
        assert b"ty_regions shouldn't be called on erased or body regions" in files[root + "Direct" + raw + ".stderr"]
    if role == "vector":
        assert b"could not find the information for item 'collect'" in files[root + "Direct" + raw + ".stdout"]
    return subject


def verify_proofs(files, load):
    mount = load("proof/joined-mount.json")
    standard = load("proof/mount.json")
    for name, record in standard["modules"].items():
        filename = name + ("_Template" if name.endswith("External") else "") + ".lean"
        origin = files[f"capture/joined/generated/{filename}"]
        actual = files[f"proof/project/{PACKAGE}/{name}.lean"]
        assert record["raw"] == binding(origin)
        if name == "Funs":
            before = b"public import Aeneas\n"
            assert origin.count(before) == 1
            assert mount["raw"] == binding(origin) and mount["mounted"] == binding(actual)
            assert actual == origin.replace(before, before + b"public import LoopMonotonicity\n")
        else:
            assert record["mounted"] == binding(actual)
    for name, record in mount["rebound"].items():
        previous = files[f"proof/original/{name}"]
        actual = files[f"proof/project/{name}"]
        old_import = record["package"].encode()
        assert record["before"] == binding(previous) and record["after"] == binding(actual)
        assert previous.count(old_import) == 1 and previous.replace(old_import, PACKAGE.encode()) == actual

    generated = files["capture/joined/generated/Funs.lean"]
    complete = generated.split(b"\ndef admit.bounds.complete_facts\n")[1]
    captured_prefix = complete.split(b"  := do\n", 1)[1].split(b"  let ek ", 1)[0]
    proof = files["proof/project/CompleteBoundsChildren.lean"]
    proof_prefix = proof.split(b" : Result Collected := do\n", 1)[1].split(b"\n\n", 1)[0]
    assert captured_prefix.replace(b"children e\n", b"children expr\n").replace(
        "  let (error1, children1) ←\n    ".encode(), b"  "
    ).rstrip() == proof_prefix

    per_root = load("proof/joined-child-proof-axioms.json")
    closure = set(load("proof/joined-child-kernel-axioms.json")["closure"])
    roots = set(re.findall(r"^#check (\S+)$", files["proof/project/JoinedChildrenChecks.lean"].decode(), re.M))
    expected = {
        "monotone_loop_body", "ExpressionChildrenProof.exactQueryBodies", "ExpressionChildrenProof.exactSliceChildren",
        "ExpressionChildrenProof.exactExpressionChildren", "VerificationBoundsTraversal.exactChildTraversal",
        "CompleteBoundsChildren.exactChildPrefix",
    }
    assert roots == expected == set(per_root)
    assert set().union(*(set(values) for values in per_root.values())) <= closure
    assert not ({"sorryAx", "behavior_core.semantic.expr.Expr.children", "behavior_core.semantic.expr.QueryNode.bodies",
                 "behavior_core.admit.bounds.complete_facts_loop"} & closure)
    for label, code, marker in (
        ("joined-child-fresh-kernel", 0, b"Fresh default kernel accepted 6 roots"),
        ("joined-child-wrong-proof", 1, b"declaration type mismatch, 'CompleteBoundsChildren.exactChildPrefix'"),
        ("joined-child-swapped-proof", 1, b"queryBodies base"),
    ):
        base = f"proof/logs/{label}"
        log = files[base + ".log"]
        receipt = load(base + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    model = files["proof/project/ExpressionChildrenModel.lean"]
    assert files["proof/project/SwappedPredicateModel.lean"] == model.replace(
        b"queryBodies base ++ [predicate]", b"[predicate] ++ queryBodies base"
    )
    proof = files["proof/project/ExpressionChildrenProof.lean"]
    assert files["proof/project/SwappedPredicateProof.lean"] == proof.replace(
        b"public import ExpressionChildrenModel", b"public import SwappedPredicateModel"
    )


def verify_native(files, load, subjects):
    outputs = {}
    for role, subject in subjects.items():
        directory = f"native/{role}/"
        proof = load(directory + "result.json")
        log = files[directory + "native.log"]
        observed = files[directory + "observed.jsonl"]
        patch = files[directory + "observation.patch"]
        assert proof["subject"] == subject and proof["run"]["exit"] == 0 and proof["run"]["log"] == binding(log)
        assert b"test result: ok. 1 passed; 0 failed" in log
        assert proof["observation"] == binding(observed) and proof["probe"] == binding(patch)
        assert not re.search(rb"^-(?!-- )", patch, re.M)
        assert b"\n".join(re.findall(rb"^\+(?!\+\+ )(.*)$", patch, re.M)) + b"\n" == files["scripts/observe_children.rs"]
        rows = list(map(json.loads, observed.splitlines()))
        assert rows == [json.loads(row.split(b" ", 1)[1]) for row in log.splitlines()
                        if row.startswith(b"CHILD_OBSERVATION ")]
        assert len({row["case"] for row in rows}) == len(rows) == proof["cases"] == 39
        matrix = {row["case"]: row["locations"] for row in rows}
        assert matrix["and"] == matrix["or"] == [12, 11, 12]
        assert all(matrix[case] == [] for case in ("and-empty", "or-empty", "count-empty", "select"))
        assert all(matrix[case] == [41, 42, 51, 52] for case in ("union", "intersection", "difference"))
        assert matrix["count"] == [41, 42, 51, 52, 61]
        assert all(matrix["fold-" + name] == [41, 42, 51, 52, 61, 71]
                   for name in ("any", "all", "sum", "min", "max", "unique"))
        outputs[role] = observed
    assert outputs["original"] == outputs["trial"] == outputs["direct"]
    tests = load("native/verification/result.json")
    log = files["native/verification/representation-suites.log"]
    assert tests["subject"] == subjects["direct"] and tests["run"]["exit"] == 0 and tests["run"]["log"] == binding(log)
    assert tests["suites"] == ["soundness_regressions", "closure", "command_safety"]
    counts = re.findall(rb"^test result: ok\. (\d+) passed; 0 failed; 0 ignored;", log, re.M)
    assert len(counts) == 3 and sum(map(int, counts)) == tests["passed"] == 24


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    original = verify_capture(files, load, "original", "VerificationChildren681", ORIGINAL, 2)
    vector = verify_capture(files, load, "vector", "VerificationChildrenPush681", VECTOR, 2)
    direct = verify_capture(files, load, "direct", "VerificationChildrenDirect681", TRIAL, 0)
    assert verify_capture(files, load, "joined", "VerificationChildrenJoined681", TRIAL, 0) == direct
    assert direct["baseline_tree"] == vector["baseline_tree"] == original["tree"]
    for role in ("vector", "trial"):
        diff = files[f"source/{role}/source.patch"]
        assert re.findall(rb"^diff --git a/(.+?) b/(.+?)$", diff, re.M) == [(OWNER.encode(), OWNER.encode())]
    verify_proofs(files, load)
    verify_native(files, load, {"original": original, "trial": vector, "direct": direct})
    print("Verified 6 fresh joined traversal roots, 39 exact native child cases and 24 verification tests.")
