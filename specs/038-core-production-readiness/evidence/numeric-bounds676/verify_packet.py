"""Verify the exact measured and trial numeric bound proofs and native comparisons."""

import hashlib
import io
import json
from pathlib import Path, PurePosixPath
from decimal import Decimal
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
    assert index["format"] == "core038.numeric-bounds676.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage676.tar.xz.part{position:02d}"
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


TRIAL = "c0f7f4f1df994122b3b09e463765cd0f71f7cca4"
BOUNDS = "crates/behavior-core/src/admit/bounds.rs"


def verify_capture(files, load, role, package, tree):
    base = role + "/capture/"
    subject = load(base + "subject.json")
    assert subject["tree"] == tree
    if role == "measured":
        assert subject["commit"] == COMMIT
    else:
        assert subject["baseline_tree"] == TREE and subject["baseline_commit"] == COMMIT
        patch = files[base + "source.patch"]
        assert re.findall(rb"^diff --git a/(.+?) b/(.+?)$", patch, re.M) == [(BOUNDS.encode(), BOUNDS.encode())]
    scope = load(base + "scope-with-format.json")
    result = load(base + "result-with-format.json")
    assert subject == scope["trial"] == result["trial"] and result["exit"] == 0
    rawname = package.removeprefix("Direct")
    raw = files[base + rawname + ".llbc"]
    capture = load(base + rawname + "-receipt.json")
    assert capture["exit"] == 0 and capture["input_tree"] == tree
    assert result["ir"] == capture["intermediate"] == binding(raw)
    for name in (rawname, package):
        receipt = load(base + name + "-receipt.json")
        assert receipt["exit"] == 0 and receipt["stop"] is None
        for stream in ("stdout", "stderr"):
            assert receipt[stream] == binding(files[base + name + "." + stream])
    ir = json.loads(raw)
    options = ir["translated"]["options"]
    assert options["start_from"] == scope["start_from"] and options["opaque"] == scope["opaque"]
    assert not ir["has_errors"] and not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    for name, receipt in scope["exact_sources"].items():
        source = files[f"{role}/source/{name}"]
        assert receipt == {"blob": blob(source), "binding": binding(source)}
        if name == BOUNDS:
            [entry] = [row for row in ir["translated"]["files"] if row and row["crate_name"] == "behavior_core"
                       and row["name"].get("Local") == name]
            assert entry["contents"].encode() == source
    for name, digest in result["products"].items():
        assert binding(files[f"{role}/generated/{name}"]) == digest
    return subject


def verify_original_failure(files, load, measured):
    base = "original-emission/"
    name = "NumericBoundAlgebra676"
    raw = files[base + name + ".llbc"]
    capture = load(base + name + "-receipt.json")
    emission = load(base + "result-with-format.json")
    assert capture["exit"] == 0 and capture["input_tree"] == TREE
    assert capture["intermediate"] == emission["ir"] == binding(raw)
    assert emission["trial"] == measured and emission["exit"] == 2 and emission["products"] == {}
    trace = files[base + "Direct" + name + ".stdout"]
    assert b"RegionsHierarchy.ml" in trace and b"literal_parts" in trace
    receipt = load(base + "Direct" + name + "-receipt.json")
    assert receipt["exit"] == 2 and receipt["stdout"] == binding(trace)


def verify_proofs(files, load, role, package, count, control):
    base = role + "/proof/"
    mount = load(base + "mount.json")["modules"]
    assert set(mount).issuperset(("Types", "FunsExternal", "Funs"))
    for name, recorded in mount.items():
        upstream = name + ("_Template" if name.endswith("External") else "") + ".lean"
        assert recorded["raw"] == binding(files[f"{role}/generated/{upstream}"])
        assert recorded["mounted"] == binding(files[base + f"project/{package}/{name}.lean"])
    emitted = files[base + f"project/{package}/Funs.lean"]
    required = ("join", "two_five_power") if role == "measured" else ("join", "two_five_power", "combine")
    for name in required:
        assert re.search(rb"^def admit\.bounds\." + name.encode() + rb"(?:\s|\n)", emitted, re.M)
    per_root = load(base + "numeric-proof-axioms.json")
    closure = set(load(base + "numeric-kernel-axioms.json")["closure"])
    roles = re.findall(rb"^#check (\S+)$", files[base + "project/NumericBoundChecks.lean"], re.M)
    assert len(roles) == count and {name.decode() for name in roles} == set(per_root)
    assert set().union(*(set(values) for values in per_root.values())) <= closure
    assert not any(name.split(".")[-1] in (*required, "sorryAx") for name in closure)
    for label, code, marker in (
        ("numeric-bound-kernel", 0, f"Fresh default kernel accepted {count} roots".encode()),
        ("numeric-bound-wrong-proof", 1, f"declaration type mismatch, '{control}'".encode()),
    ):
        location = base + f"logs/{label}"
        log = files[location + ".log"]
        receipt = load(location + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log


def power_of_reciprocal(mantissa):
    if mantissa == 0:
        return None
    remainder = abs(mantissa)
    powers = []
    for prime in (2, 5):
        count = 0
        while remainder % prime == 0:
            remainder //= prime
            count += 1
        powers.append(count)
    return max(powers) if remainder == 1 else None


def decimal_coordinate(label):
    _, digits, exponent = Decimal(label).as_tuple()
    coefficient = int("".join(str(digit) for digit in digits))
    while exponent < 0 and coefficient % 10 == 0:
        coefficient //= 10
        exponent += 1
    return coefficient, -exponent


def recompute(row):
    x, y = row["left"], row["right"]
    operation = row["operation"]
    cap = lambda value: min(2**32-1, value)
    pair = lambda key: (x[key], y[key])
    with_both = lambda f, values: None if None in values else f(*values)
    if operation == "join":
        return {key: with_both(max, pair(key)) for key in ("nb", "db", "scale", "cd")}
    if operation == "mul":
        return {key: with_both(lambda a, b: cap(a + b), pair(key)) for key in ("nb", "db", "scale", "cd")}
    if operation in ("add", "sub"):
        scale = with_both(max, pair("scale"))
        digits = None if scale is None or None in pair("cd") else cap(
            1 + max(x["cd"] + scale - x["scale"], y["cd"] + scale - y["scale"]))
        return {"nb": cap(1 + max(x["nb"] + y["db"], y["nb"] + x["db"])),
                "db": cap(x["db"] + y["db"]), "scale": scale, "cd": digits}
    assert operation == "div"
    label = row["divisor"]
    power = None
    if label not in ("absent", "nonliteral"):
        mantissa, input_scale = decimal_coordinate(label)
        power = power_of_reciprocal(mantissa)
    scale = None if power is None or x["scale"] is None else cap(x["scale"] + power)
    digits = None if power is None or x["cd"] is None else cap(x["cd"] + power + input_scale)
    return {"nb": cap(x["nb"] + y["db"]), "db": cap(x["db"] + y["nb"]), "scale": scale, "cd": digits}


def verify_native(files, load, measured, trial):
    for role, subject in (("original", measured), ("direct", trial)):
        base = f"native/{role}/"
        receipt = load(base + "result.json")
        assert receipt["subject"] == subject and receipt["run"]["exit"] == 0
        log = files[base + "native-final.log"]
        assert receipt["run"]["log"] == binding(log)
        assert b"test result: ok. 1 passed; 0 failed" in log
        assert b"exact decimal fixture: Invalid" in files[base + "native.log"]
        patch = files[base + "observation-final.patch"]
        assert receipt["probe"] == binding(patch) and not re.search(rb"^-(?!-- )", patch, re.M)
        additions = re.findall(rb"^\+(?!\+\+ )(.*)$", patch, re.M)
        assert b"\n".join(additions) + b"\n" == files["native/observe.rs"]
        archive = load(base + "observed.json")
        assert receipt["observed"] == binding(files[base + "observed.json"])
        for section, label, size in (("operations", b"BOUND_ALGEBRA ", 931), ("factors", b"BOUND_FACTOR ", 18)):
            from_log = [json.loads(row[len(label):]) for row in log.splitlines() if row.startswith(label)]
            assert archive[section] == from_log and len(from_log) == receipt[section] == size
    assert files["native/original/observed.json"] == files["native/direct/observed.json"]
    observed = load("native/original/observed.json")
    assert len({(row["left_id"], row["right_id"], row["operation"], row["divisor"])
                for row in observed["operations"]}) == 931
    assert len({row["mantissa"] for row in observed["factors"]}) == 18
    for row in observed["operations"]:
        assert row["result"] == recompute(row)
    for row in observed["factors"]:
        assert row["power"] == power_of_reciprocal(int(row["mantissa"]))


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    measured = verify_capture(files, load, "measured", "DirectNumericBoundComponents676", TREE)
    trial = verify_capture(files, load, "trial", "DirectNumericBoundDirect676", TRIAL)
    verify_original_failure(files, load, measured)
    verify_proofs(files, load, "measured", "DirectNumericBoundComponents676", 7, "FiniteDivisor.exactTwoFivePower")
    verify_proofs(files, load, "trial", "DirectNumericBoundDirect676", 13, "BoundDivision.exactWithLiteral")
    verify_native(files, load, measured, trial)
    print("Verified both numeric kernel replays and all 949 byte-equal native outcomes.")
