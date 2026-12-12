"""Verify the strict recursive translation and exact integrated admission comparisons."""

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
    assert index["format"] == "core038.recursive-release-comparison491.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage491.tar.xz.part{number:02}"
        part = (root / item["name"]).read_bytes()
        assert 0 < len(part) <= 45_000 and binding(part) == item["binding"]
        payload.extend(part)
    assert binding(payload) == index["archive"] and len(payload) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=BytesIO(payload), mode="r:xz") as archive:
        for member in archive:
            path = PurePosixPath(member.name)
            assert member.isfile() and member.size <= 32 * 1024**2
            assert not path.is_absolute() and ".." not in path.parts
            assert not {"parameters.bin", "compression_prover_key.bin", "core.mir",
                        "feature-before038.json", "protected-source"}.intersection(path.parts)
            assert member.name not in files and member.name in index["files"]
            files[member.name] = archive.extractfile(member).read()
            assert binding(files[member.name]) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files

RELEASE = "ae316a7ae4d1e1a6d19cdbce369498aabdff9095"
RELEASE_TREE = "6380aa7156439f62404ac45faeab2ddeb52e4929"
TRIAL = "b64afb88307c1bbc9a35719ffb1afb2cf88f4f0d"
SRC = "crates/behavior-core/src/admit/typecheck.rs"


def verify(root):
    data = unpack(root)

    def json_of(name):
        return json.loads(data[name])

    def stage(name):
        return json_of("stage491/" + name)

    candidate = stage("composition.json")
    assert candidate["tree"] == TRIAL and candidate["paths"] == [SRC]
    source = data["stage491/source/" + SRC]
    delta = stage("recursive-translation-delta.json")
    result = stage("result.json")
    before = stage("source-before.json")
    after = stage("source-after.json")
    assert after == {"tree": TRIAL, "parent_commit": result["source"]["parent_commit"], "unchanged": True}
    assert result["source"]["tree"] == before["tree"] == delta["trial"]["tree"] == TRIAL
    assert before["files"][SRC] == delta["source_file"] == binding(source)
    raw = stage("whole-acquisition-receipt.json")
    assert (raw["input_tree"], raw["exit"], raw["stop"]) == (TRIAL, 0, None)
    assert raw["intermediate"] == result["input"] == delta["input"]
    translation = stage("RecursiveExpression491-receipt.json")
    assert translation["exit"] == result["exit"] == delta["exit"] == 2 and translation["stop"] is None
    assert result["products"] == delta["products"] == {}
    log = data["stage491/RecursiveExpression491.stdout"]
    assert binding(log) == translation["stdout"]
    assert binding(data["stage491/RecursiveExpression491.stderr"]) == translation["stderr"]
    scope = stage("scope.json")
    previous = json_of("baseline488/scope.json")
    for key in ("start_from", "explicit_opaque_items", "translator"):
        assert scope[key] == previous[key]
    [failure] = delta["primary_diagnostics"]
    assert failure["owner"] == "non_operator" and failure["compiler"] == "llbc/ValuesUtils.ml:43"
    first, _, last, _ = failure["span"]
    assert failure["source_lines"] == source.decode().splitlines()[first - 1:last]
    assert "for (arg, expected) in args.iter().zip(&d.params)" in failure["source_lines"][0]
    assert b"ValuesUtils.ml, line 43" in log
    discarded = {"candidate_arguments_only", "fold", "walk"}
    assert set(delta["baseline_owners_absent_from_diagnostics"]) == discarded
    assert delta["additional_diagnostic_owners"] == []
    earlier = json_of("baseline489/recursive-translation-delta.json")
    assert earlier["exit"] == 2 and len(earlier["primary_diagnostics"]) == 4

    native = stage("native-check/recursive-native-admission.json")
    assert native["source"] == candidate and native["tests"]["exit"] == native["build"]["exit"] == 0
    assert native["build"]["log"] == binding(data["stage491/native-check/native-build.log"])
    tests = data["stage491/native-check/recursive-existing-tests.log"]
    assert binding(tests) == native["tests"]["log"]
    test_results = re.findall(rb"^test result: ok\. (\d+) passed; 0 failed; 0 ignored;", tests, re.M)
    assert len(test_results) == 8 and sum(map(int, test_results)) == 39
    assert len(stage("native-check/query-test-inputs.json")) == 55
    original = json_of("baseline486/archive-index.json")
    cases = native["comparisons"]
    for key in ("general", "lifecycle", "mixed"):
        assert cases[key]["result"]["exit"] == 0
        assert cases[key]["result"]["log"] == original["files"][f"stage486/reporter-{key}.jsonl"]
    assert sum(entry["cases"] for entry in cases.values()) == 356

    prefix = "release-comparison/"
    release = stage(prefix + "release-native-admission.json")
    assert (release["source"]["commit"], release["source"]["tree"]) == (RELEASE, RELEASE_TREE)
    assert release["source"]["result"]["exit"] == release["link"]["exit"] == 0
    assert release["source_file"] == binding(data["release/" + SRC])
    audit = stage(prefix + "stage491-fold-comparison.json")
    earlier_audit = stage(prefix + "stage489-fold-comparison.json")
    arguments = stage(prefix + "stage491-derived-argument-comparison.json")
    query_dir = prefix + "query-against-stage491/"
    queries = stage(query_dir + "query-boundary-comparison.json")
    for arm in (audit, earlier_audit, arguments):
        assert (arm["release"], arm["release_tree"]) == (RELEASE, RELEASE_TREE)
        assert arm["release_binary"] == release["binary"]
        assert arm["candidate_binary"] != release["binary"]
    assert earlier_audit["candidate_binary"] != audit["candidate_binary"]
    assert audit["candidate_binary"] == arguments["candidate_binary"] == queries["candidate_binary"]
    assert queries["baseline_binary"] == release["binary"]
    assert earlier_audit["outcomes"] == audit["outcomes"]

    rows = (
        (audit, "fold-corpus.json", "fold-expected.json", "release-folds.jsonl", 246, "fold"),
        (arguments, "derived-argument-corpus.json", "derived-argument-expected.json", "release-derived-arguments.jsonl", 78, "derived"),
        (queries, "query-against-stage491/query-boundary-corpus.json",
         "query-against-stage491/query-boundary-expected.json",
         "query-against-stage491/query-boundary-candidate.jsonl", 54, "query"),
    )
    for summary, fixture, expected, observation, count, kind in rows:
        wanted = stage(prefix + expected)
        corpus = data["stage491/" + prefix + fixture]
        assert summary["corpus"] == binding(corpus)
        assert {case["path"] for case in json.loads(corpus)} == wanted.keys() and len(wanted) == count
        if "expected" in summary:
            assert summary["expected"] == binding(data["stage491/" + prefix + expected])
        output = data["stage491/" + prefix + observation]
        assert summary["outcomes"] == binding(output) and summary["cases"] == count
        for line in output.splitlines():
            item = json.loads(line)
            case = item["path"]
            for form in ("text_admission", "wire_admission"):
                observed = item[form]
                if kind == "fold":
                    code, location = wanted[case]
                    if form == "wire_admission" and code == "UNSUPPORTED_IR_VERSION":
                        assert observed == {"decode_error": f'NeedsQueryVersion("{case.split("/")[1]}")'}
                        continue
                    report = json.loads(observed["report"])
                    assert [error["code"] for error in report["errors"]] == ([code] if code else [])
                    if code:
                        assert report["errors"][0].get("loc") == location
                elif kind == "derived":
                    report = json.loads(observed["report"])
                    assert report["errors"] == wanted[case]
                else:
                    report = json.loads(observed["report"])
                    assert [error["code"] for error in report["errors"]] == wanted[case]
                assert report["ok"] == (observed["module_debug"] is not None) == (not report["errors"])

    controls = stage(prefix + "changed-input-controls-receipt.json")
    changed = data["stage491/" + prefix + "changed-input-observations.jsonl"]
    assert binding(changed)["sha256"] == controls["observation_sha256"]
    assert controls["candidate_binary_sha256"] == audit["candidate_binary"]["sha256"]
    for line in changed.splitlines():
        case = json.loads(line)
        codes = controls["cases"][case["path"]]
        for form in ("text_admission", "wire_admission"):
            report = json.loads(case[form]["report"])
            assert [error["code"] for error in report["errors"]] == ([codes["changed_code"]] if codes["changed_code"] else [])
            assert codes["changed_code"] != codes["original_code"]
    assert len(controls["cases"]) == 2
    return {"translation_exit": 2, "primary_diagnostics": 1, "rust_tests": 39,
            "original_public_observations": 356, "integrated_release_observations": 378,
            "changed_input_controls": 2}


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent
    print(json.dumps(verify(root), sort_keys=True))
