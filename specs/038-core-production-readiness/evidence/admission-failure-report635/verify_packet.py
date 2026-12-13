"""Verify the archive receipts, source binding, and complete diagnostic reports."""

import hashlib
import io
import json
from pathlib import Path
import re
import tarfile


ROOT = Path(__file__).resolve().parent
SOURCE_TREE = "b5aad2564a6825696806a0593fcfb8cc2a488465"


def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def git_blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def definitions(raw):
    return {name: body.encode() for name, body in re.findall(
        r"^(?:def|theorem) ([\w.]+)\n([\s\S]*?)(?=\n\n(?:/--|end behavior_core|@\[))", raw.decode(), re.M)}


def load_archive():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.admission-failure-report635.v1"
    parts = [(ROOT / row["name"]).read_bytes() for row in index["parts"]
             if re.fullmatch(r"stage635\.tar\.xz\.part\d\d", row["name"])]
    assert list(map(binding, parts)) == [row["binding"] for row in index["parts"]]
    archive = b"".join(parts)
    assert binding(archive) == index["archive"]
    files = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:xz") as tar:
        for member in tar:
            path = Path(member.name)
            assert member.isfile() and not path.is_absolute() and ".." not in path.parts
            assert member.name not in files and member.name in index["files"]
            assert member.size <= 24 * 1024**2
            raw = tar.extractfile(member).read()
            assert binding(raw) == index["files"][member.name]
            files[member.name] = raw
    assert files.keys() == index["files"].keys()
    return files


def expected(errors, control):
    def order(row):
        index, item = row
        location = item.get("loc")
        # A missing location precedes a real file, including the empty file name.
        primary = () if location is None else (location["file"].encode("utf-8"), location["line"])
        message = (item["message"].encode("utf-8"),) if control else ()
        return (primary, item["code"].encode("utf-8"), *message, index)
    report = {"ok": False, "errors": [item for _, item in sorted(enumerate(errors), key=order)],
              "items": {}, "evaluation_order": []}
    return json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def main():
    files = load_archive()
    def load(name):
        return json.loads(files[name])

    anchors = (
        ("joined", "586d842d15625030a3d29565bd028350b2cc4f75", "5591efacc5e46dd2f1d3841bc6ad4c6fa8c7fa3b"),
        ("previous-profile", "ca7d22c8be8423207c734624a95b1a08c6ce0af0", "a96703f98ca010b7fba270701591c2c476eed647"),
    )
    for folder, commit, blob in anchors:
        assert load(f"{folder}/remote-readback.json")["commit"] == commit
        assert git_blob(files[f"{folder}/publication/archive-index.json"]) == blob
    joined = load("joined/publication/archive-index.json")["files"]
    assert binding(files["joined/Funs.lean"]) == joined["subject/generated/Funs.lean"]
    assert binding(files["joined/receipt.json"]) == joined["subject/result.json"]
    assert binding(files["joined/mounted/Funs.lean"]) == joined["proof/project/DirectJoinedGraph634/Funs.lean"]
    assert binding(files["subject/admit.rs"]) == joined["subject/source/crates/behavior-core/src/admit/mod.rs"]
    profile = load("previous-profile/publication/archive-index.json")["files"]
    assert binding(files["previous-profile/Funs.lean"]) == profile["generated/Funs.lean"]
    for name in ("ProfileScan", "ProfileGate", "PublicWireTraversal"):
        assert binding(files[f"previous-profile/{name}.lean"]) == profile[f"lean/project/{name}.lean"]
    trial = load("native/trial.json")
    receipt = load("joined/receipt.json")
    assert receipt["exit"] == 0 and receipt["trial"]["tree"] == trial["tree"] == SOURCE_TREE
    source = trial["exact_sources"]["crates/behavior-core/src/admit/mod.rs"]
    assert binding(files["subject/admit.rs"]) == source["binding"] and git_blob(files["subject/admit.rs"]) == source["blob"]
    bound = load("proof/profile-binding.json")
    early, late = (definitions(files[f"{folder}/Funs.lean"]) for folder in ("previous-profile", "joined"))
    assert len(bound["bodies"]) == 7
    for symbol, digest in bound["bodies"].items():
        assert early[symbol] == late[symbol] and binding(late[symbol]) == digest

    inspected = load("native/native-result.json")
    assert inspected["subject"] == trial and inspected["cases"] == binding(files["native/report-cases.json"])
    assert inspected["probe"] == binding(files["report_probe.rs"])
    corpus = load("native/report-cases.json")
    assert len(corpus) == 734 and sum(map(len, corpus)) == 5056
    reference = [expected(errors, False) for errors in corpus]
    for role, control in (("original", False), ("tie-control", True)):
        run = inspected["runs"][role]
        log = files[f"native/{role}-reports.log"]
        compile_log = files[f"native/{role}-build.log"]
        assert run["run"]["exit"] == run["build"]["exit"] == 0
        assert binding(log) == run["run"]["log"] and binding(compile_log) == run["build"]["log"]
        output = [row.split(b" ", 2)[1:] for row in log.splitlines() if row.startswith(b"core635 ")]
        assert [int(index) for index, _ in output] == list(range(len(corpus)))
        observed = [payload for _, payload in output]
        assert observed == [expected(errors, control) for errors in corpus]
        changed = sum(a != b for a, b in zip(observed, reference, strict=True))
        assert changed == run["changed"] == (363 if control else 0)
        original = files["subject/admit.rs"]
        if control:
            original = original.replace(b"key(a).cmp(&key(b))",
                                        b"key(a).cmp(&key(b)).then_with(|| a.message.cmp(&b.message))")
        assert run["instrumented_source"] == binding(original + b"\n" + files["report_probe.rs"])
    assert inspected["runs"]["original"]["executable"] != inspected["runs"]["tie-control"]["executable"]

    compiled = {"report-correspondence": "AdmissionFailureReport", "legacy-report-correspondence": "LegacyAdmissionReport",
                "ProfileScan635": "ProfileScan635", "ProfileGate635": "ProfileGate635",
                "AdmissionReportChecks": "AdmissionReportChecks"}
    for label, module in compiled.items():
        checked = load(f"proof/logs/{label}.json")
        assert checked["exit"] == 0 and checked["log"] == binding(files[f"proof/logs/{label}.log"])
        assert checked["source"] == binding(files[f"proof/project/{module}.lean"])
    roots = load("proof/axioms.json")
    assert len(roots) == 17 and "AdmissionFailureReport.exactJoined" in roots and "LegacyAdmissionReport.exactLater" in roots
    for label, (status, marker) in {
        "report-kernel": (0, b"Fresh default kernel accepted 17 roots"),
        "report-invalid-proof": (1, b"declaration type mismatch, 'AdmissionFailureReport.exactJoined'"),
    }.items():
        checked = load(f"proof/logs/{label}.json")
        log = files[f"proof/logs/{label}.log"]
        assert checked["exit"] == status and checked["log"] == binding(log) and marker in log
    print("Verified 17 fresh proof roots, seven rebound profile functions, and 734 exact native report bytes.")


if __name__ == "__main__":
    main()
