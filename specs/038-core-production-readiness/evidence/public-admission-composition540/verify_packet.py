"""Verify the independently published source, proof receipts and comparisons."""

import hashlib
import io
import json
import lzma
from pathlib import Path
import re
import tarfile

FORMAT = "core038.public-admission-composition540.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage540.tar.xz.part{slot:02d}"
        piece = (folder / item["name"]).read_bytes()
        assert 0 < len(piece) <= 45000 and binding(piece) == item["binding"]
        pieces.append(piece)
    archive = b"".join(pieces)
    assert binding(archive) == index["archive"] and len(archive) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:xz") as tar:
        for member in tar:
            path = Path(member.name)
            assert not path.is_absolute() and ".." not in path.parts and not DENIED.intersection(path.parts)
            assert member.isfile() and member.name not in files and member.size <= 16 * 1024**2
            files[member.name] = data = tar.extractfile(member).read()
            assert binding(data) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files


ADMISSION = "crates/behavior-core/src/admit/mod.rs"
ROOT_NAME = "DirectPublicAdmissionPrologue537"
LIMITS = {"crate::admit::validate_wire_profile", "crate::admit::graph::evaluation_order",
          "crate::admit::typecheck::build_module", "crate::admit::resolve::declarations"}


def git_blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def verify(folder):
    files = load_bytes(folder)

    def read(name):
        return json.loads(files[name])

    subject = read("source/subject.json")
    diagnosis = read("source/boundary-diagnosis.json")
    previous = files["source/release-admit.rs"]
    current = files["source/admit.rs"]
    assert diagnosis["trial"] == subject and diagnosis["exact_source_move"]
    assert diagnosis["subject"]["tree"] == subject["base_tree"] == "4e4d08f01c3e906771434fac7e30c6c6325212ba"
    assert subject["tree"] == "05b394543acd43600c03d8294fff6e3478fe70e5"
    assert subject["source"] == {"path": ADMISSION, "blob": git_blob(current), "binding": binding(current)}
    assert (folder / "wire-profile.patch").read_bytes() == files["source/wire-profile.patch"]
    assert re.findall(rb"^diff --git a/(\S+) b/(\S+)$", files["source/wire-profile.patch"], re.M) == [
        (ADMISSION.encode(), ADMISSION.encode())]
    comment = (b"/// The single entry point into the semantic IR, shared by JSON decoding and the builder\n"
               b"/// (research R17).\n")
    header = b"pub fn admit_wire(w: &wire::WModule) -> Result<Module, AdmissionResult> {\n"
    prefix, trailing = previous.split(comment + header)
    profile, delimiter, suffix = trailing.partition(b"    let mut errors = Vec::new();\n    let decls = resolve::declarations")
    assert delimiter and binding(profile) == diagnosis["profile_body"]
    assert binding(delimiter+suffix) == diagnosis["unchanged_public_suffix"]
    helper = b"fn validate_wire_profile(w: &wire::WModule) -> Result<(), AdmissionResult> {\n"
    assert current == (prefix+helper+profile+b"    Ok(())\n}\n\n"+comment+header+b"    validate_wire_profile(w)?;\n"+delimiter+suffix)
    for index, attempt in enumerate(diagnosis["attempts"], 1):
        assert attempt["capture"]["exit"] == 0 and attempt["capture"]["input_tree"] == subject["base_tree"]
        assert attempt["translation"]["exit"] != 0
        assert attempt["diagnostic_log"] == binding(files[f"source/failed-extraction-{index}.stdout"])
        assert attempt["diagnostic"].encode() in files[f"source/failed-extraction-{index}.stdout"]

    strict = read("source/result.json")
    capture = read("source/PublicAdmissionPrologue537-receipt.json")
    mir = files["source/DirectPublicAdmissionPrologue537.llbc"]
    assert capture["exit"] == strict["exit"] == 0 and strict["trial"] == subject
    assert capture["input_tree"] == subject["tree"] and binding(mir) == capture["intermediate"] == strict["ir"]
    llbc = json.loads(mir)
    options = llbc["translated"]["options"]
    assert options["start_from"] == ["crate::admit::admit_wire"] and set(options["opaque"]) == LIMITS
    assert not llbc["has_errors"] and not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    [rust] = [row for row in llbc["translated"]["files"] if row and row["crate_name"] == "behavior_core"
              and row["name"].get("Local") == ADMISSION]
    assert rust["contents"].encode() == current

    mount = read("lean/mount.json")
    assert set(mount) == {"TypesExternal", "Types", "FunsExternal", "Funs"}
    for unit, names in mount.items():
        template = unit + ("_Template" if unit.endswith("External") else "") + ".lean"
        raw = files[f"source/emitted/{template}"]
        mounted = files[f"lean/project/{ROOT_NAME}/{unit}.lean"]
        assert strict["products"][template] == names["original"] == binding(raw)
        assert names["mounted"] == binding(mounted)
        if unit == "Funs":
            actual, changed = re.subn(rb"(?<![.\w])ok(?=\s)(?![ \t]*:=)", b"Aeneas.Std.Result.ok", raw)
            assert changed == 10 and actual == mounted
        elif unit == "TypesExternal":
            reference = files["lean/reference/TypesExternal.lean"]
            for symbol in (b"alloc.collections.btree.map.BTreeMap", b"serde_json.map.Map"):
                escaped = re.escape(symbol)
                [representation] = re.findall(rb"^structure " + escaped + rb" .*\n  entries : [^\n]+", reference, re.M)
                raw, changed = re.subn(rb"^axiom " + escaped + rb" [\s\S]*?(?=\n\n)",
                                       lambda _: representation, raw, count=1, flags=re.M)
                assert changed == 1
            assert raw == mounted
        else:
            assert raw == mounted

    for source_name, receipt_name in read("lean/modules.json").items():
        receipt = read(f"lean/logs/{receipt_name}.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"lean/project/{source_name}.lean"])
        assert receipt["log"] == binding(files[f"lean/logs/{receipt_name}.log"])
    control = read("lean/case-control.json")
    assert control["source"] == mount["Funs"]["mounted"]
    assert control["mutant"] == binding(files["lean/project/ReboundPublicAdmission.lean"])
    assert control["rebound_proof"] == binding(files["lean/project/ReboundPublicAdmissionProof.lean"])
    assert b"if !b1" in files["lean/project/ReboundPublicAdmission.lean"]
    assert read("lean/logs/ReboundPublicAdmissionProof.json")["exit"] == 1
    assert "↑diagnostics = []" in files["lean/logs/ReboundPublicAdmissionProof.log"].decode()
    for name, result, marker in (
        ("public-fresh-replay", 0, b"Fresh default kernel accepted 2 roots"),
        ("public-rejected-replay", 1, b"declaration type mismatch, 'PublicAdmissionComposition.exact'"),
    ):
        receipt = read(f"lean/logs/{name}.json")
        log = files[f"lean/logs/{name}.log"]
        assert receipt["exit"] == result and receipt["log"] == binding(log) and marker in log

    observations = read("native/native-result.json")
    baseline = read("native/reference-result.json")
    assert observations["subject"] == subject and baseline["subject"]["tree"] == subject["base_tree"]
    assert observations["build"]["exit"] == observations["graph_run"]["exit"] == 0
    assert observations["graphs"] == baseline["graphs"] == 65536
    decoder = lzma.LZMADecompressor(memlimit=32 * 1024**2)
    reports = decoder.decompress(files["native/graph-reports.jsonl.xz"], max_length=32 * 1024**2)
    assert decoder.eof and not decoder.unused_data
    product = binding(reports)
    assert product == observations["graph_run"]["log"] == baseline["graph_run"]["log"]
    assert reports.count(b"\n") == 65536
    counts = 0
    for name, row in observations["matrices"].items():
        previous = baseline["matrices"][name]
        observed = files[f"native/{name}.jsonl"]
        assert row["run"]["exit"] == 0 and row["cases"] == previous["cases"] == observed.count(b"\n")
        assert row["run"]["log"] == binding(observed) == previous["baseline"]
        counts += row["cases"]
    assert counts == 1752 and len(observations["matrices"]) == 14
    return len(files)


if __name__ == "__main__":
    import sys
    print(f"Verified {verify(Path(sys.argv[1]))} evidence records for the public admission caller.")
