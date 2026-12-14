"""Verify the bound parent defect, repair trial and archived replay comparison."""

import hashlib
import io
import json
import re
from pathlib import Path, PurePosixPath
import tarfile

ROOT = Path(__file__).resolve().parent
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}



def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def read_archive():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.bound-parent693.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage693.tar.xz.part{position:02d}"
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



def verify_source(files, load):
    catalog = {
        "measured": ("f991097c41674442399c5141b2b660d536ddb47b", "8c6490d4e1ca510457fd1df0ca4f104541e15842"),
        "fallback": ("10f37e12d8138a59176ce9c96cd47c72f520ca3f", "7e395e5b88fc8a024fcc548efea796d9a20ed025"),
        "route": ("acd5ad08255d36f38ebb6425a3ba5e1c89f77c34", "c294d8902aedc0072c49dd901cc18c1c4dc84160"),
        "parent": ("5ec471c2b3a57b8ed8bba28ab2b9befe9e33ca38", "a7d35b958c877dd027f6bbc4fde3ceaccdbb0e1a"),
    }
    subjects = {}
    for role, (tree, source) in catalog.items():
        subjects[role] = load(f"source/{role}/subject.json")
        assert subjects[role]["tree"] == tree and blob(files[f"source/{role}/eval.rs"]) == source
    assert subjects["measured"]["commit"] == "99f2e724b1f12222a1bbc53a0d779a8625e4dcf5"
    assert subjects["parent"]["baseline_commit"] == subjects["measured"]["commit"]
    assert subjects["route"]["baseline_commit"] == subjects["fallback"]["commit"]
    measured = files["source/measured/eval.rs"]
    assert b"self.eval(&body, &inner, phase, &mut None)" in measured
    assert b"let mut inner = Vals::new();" in measured
    assert b"if let Some(param) = self.world.bound.get(&k).cloned()" in measured
    adjusted = files["source/parent/eval.rs"]
    assert b"self.parent_bindings.unwrap_or(vals)" in adjusted
    assert b"ev.parent_bindings = Some(&vals)" in adjusted
    assert b"if let Some(frame) = self.frames.first_mut()" in adjusted

    attempt = load("full-capture/result-with-format.json")
    assert attempt["trial"] == subjects["fallback"] and attempt["exit"] == 2
    assert b"Dynamic trait types are not supported yet" in files["full-capture/DirectConcreteCandidateScalar693.stdout"]
    assert load("full-capture/DirectConcreteCandidateScalar693-receipt.json")["exit"] == 2
    scope = load("isolated-capture/scope-with-format.json")
    receipt = load("isolated-capture/result-with-format.json")
    compiler = load("isolated-capture/CandidateFieldRouteClone693-receipt.json")
    emitter = load("isolated-capture/DirectCandidateFieldRouteClone693-receipt.json")
    assert scope["trial"] == receipt["trial"] == subjects["route"]
    assert receipt["exit"] == compiler["exit"] == emitter["exit"] == 0
    assert compiler["input_tree"] == subjects["route"]["tree"] and compiler["intermediate"] == receipt["ir"]
    source = files["source/route/eval.rs"]
    assert scope["exact_sources"]["crates/behavior-core/src/eval.rs"] == {"blob": blob(source), "binding": binding(source)}
    assert {"crate::eval::select_candidate_field", "crate::eval::decode_candidate_field_fact"} <= set(scope["start_from"])
    assert "crate::semantic::value::_::clone" in scope["opaque"]
    generated = files["isolated-capture/generated-with-format/Funs.lean"]
    assert binding(generated) == receipt["products"]["Funs.lean"]
    assert b"def eval.select_candidate_field" in generated and b"def eval.decode_candidate_field_fact" in generated
    return subjects


def verify_native(files, load, subjects):
    fixture = files["native/fixtures.json"]
    cases = load("native/fixtures.json")["cases"]
    assert len(cases) == 16
    assert {(c["profile"], c["no_whole"], c["request"]["input"]["after"], c["route"]) for c in cases} == {
        (profile, no_whole, total, route) for profile in ("0.7", "0.8")
        for no_whole in (False, True) for total in (18, 19) for route in ("inline", "derived")
    }
    raw = {}
    for role in (*subjects, "measure-replay"):
        owner = "measured" if role == "measure-replay" else role
        report, build = load(f"native/{role}.json"), load(f"native/{owner}/build.json")
        raw[role] = files[f"native/{role}.jsonl"]
        assert report["subject"] == build["subject"] == subjects[owner]
        assert report["library"] == build["library"] and report["fixtures"] == binding(fixture)
        assert build["build"]["exit"] == report["run"]["exit"] == report["link"]["exit"] == 0
        assert report["run"]["log"] == binding(raw[role]) and report["cases"] == len(cases)
    assert raw["fallback"] == raw["route"] == raw["measured"]
    trio = [list(map(json.loads, raw[role].splitlines())) for role in ("measured", "measure-replay", "parent")]
    for case, before, replay, patched in zip(cases, *trio, strict=True):
        assert case["name"] == before["case"] == replay["case"] == patched["case"]
        assert replay.pop("archive_replay") == {"matches": True} and before == replay
        assert all(row["id"] != "new" for row in patched["record"]["facts"].get("fields", []))
        assert not any(row[0] in {"entity", "field"} and row[2] == "new" for row in patched["calls"])
        assert ["target", "x"] in patched["reads"]
        wanted = "ALLOW" if case["request"]["input"]["after"] == 18 else "DENY"
        assert patched["record"]["result"] == wanted
        if case["route"] == "inline":
            assert patched.pop("archive_replay") == {"matches": True} and patched == before
        else:
            assert before["record"]["result"] == "ERROR" and before["reads"] == []
            assert before["record"]["derived"] == [] and before["record"]["trace"][-1]["phase"] == "precondition"
            assert [(d["phase_state"], d["value"]) for d in patched["record"]["derived"]] == [("S", 14), ("S'", 18)]
            refusal = patched["archive_replay"]
            assert refusal["matches"] is False and refusal["diff"].startswith("INVALID_DECISION_RECORD: derived[0]:")


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    assert load("previous/remote-readback.json")["commit"] == "147f61d6a55e5a53fe0d3ec5c50fb42d0a309a2e"
    subjects = verify_source(files, load)
    verify_native(files, load, subjects)
    tests = load("tests/result.json")
    test_log = files["tests/tests.log"]
    assert tests["subject"] == subjects["parent"] and tests["run"]["exit"] == 0
    assert tests["run"]["log"] == binding(test_log)
    counts = re.findall(rb"test result: ok\. (\d+) passed; 0 failed", test_log)
    assert len(counts) == 8 and sum(map(int, counts)) == 76
    print("Verified 16 exact measured cases, eight corrected derived decisions and eight old replay mismatches.")
