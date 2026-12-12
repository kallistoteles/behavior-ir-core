"""Verify the recursive admission trial and exact query comparisons."""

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
    assert index["format"] == "core038.recursive-admission-boundaries489.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage489.tar.xz.part{number:02}"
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

TRIAL = "f66060d88f25f4473a037ed49a89557fdefd626f"
ORIGINAL = "80dd1745e50372983e899ccd5f9d15474888846f"


def verify(root):
    data = unpack(root)

    def json_of(name):
        return json.loads(data[name])

    def stage(name):
        return json_of("stage489/" + name)

    candidate = stage("composition.json")
    assert candidate["tree"] == TRIAL and candidate["previous_trial"] == ORIGINAL
    assert candidate["paths"] == ["crates/behavior-core/src/admit/typecheck.rs"]
    source = data["stage489/source/" + candidate["paths"][0]]
    outcome = stage("result.json")
    delta = stage("recursive-translation-delta.json")
    old = json_of("baseline488/recursive-acquisition-audit.json")
    assert delta["baseline"] == old["source"]["tree"] == ORIGINAL
    before, after = (stage("source-" + boundary + ".json") for boundary in ("before", "after"))
    assert before["tree"] == after["tree"] == delta["trial"]["tree"] == outcome["source"]["tree"] == TRIAL
    assert after["unchanged"] is True and before["files"][candidate["paths"][0]] == delta["source_file"] == binding(source)
    receipt = stage("whole-acquisition-receipt.json")
    assert receipt["input_tree"] == TRIAL and receipt["exit"] == 0 and receipt["intermediate"] == outcome["input"] == delta["input"]
    translation = stage("RecursiveExpression489-receipt.json")
    assert translation["exit"] == outcome["exit"] == delta["exit"] == 2 and translation["stop"] is None
    assert outcome["products"] == delta["products"] == {}
    log = data["stage489/RecursiveExpression489.stdout"]
    assert binding(log) == translation["stdout"]
    assert binding(data["stage489/RecursiveExpression489.stderr"]) == translation["stderr"]
    scope = stage("scope.json")
    old_scope = json_of("baseline488/scope.json")
    for key in ("start_from", "explicit_opaque_items", "translator"):
        assert scope[key] == old_scope[key]
    diagnostics = delta["primary_diagnostics"]
    assert len(diagnostics) == len(old["primary_diagnostics"]) == 4
    assert [row["owner"] for row in diagnostics] == [row["owner"] for row in old["primary_diagnostics"]]
    for item in diagnostics:
        first, _, last, _ = item["span"]
        assert item["source_lines"] == source.decode().splitlines()[first - 1:last]
        assert item["message"].encode() in log and item["owner"].encode() in log
    assert "matches!(p.ty" in diagnostics[2]["source_lines"][0]
    assert "let numeric = match &e" in diagnostics[3]["source_lines"][0]

    native = stage("recursive-native-admission.json")
    tests = data["stage489/recursive-existing-tests.log"]
    assert native["source"] == candidate and native["tests"]["exit"] == native["build"]["exit"] == 0
    assert binding(tests) == native["tests"]["log"]
    assert binding(data["stage489/native-build.log"]) == native["build"]["log"]
    test_results = re.findall(rb"^test result: ok\. (\d+) passed; 0 failed; 0 ignored;", tests, re.M)
    assert len(test_results) == 8 and sum(map(int, test_results)) == 39
    assert b"No such file or directory" in data["stage489/native-fixture-attempt1/recursive-existing-tests.log"]
    assert len(stage("query-test-inputs.json")) == 55
    original = json_of("baseline486/archive-index.json")
    inherited = native["comparisons"]
    for name in ("general", "lifecycle", "mixed"):
        assert inherited[name]["result"]["exit"] == 0
        assert inherited[name]["result"]["log"] == original["files"][f"stage486/reporter-{name}.jsonl"]
    assert sum(entry["cases"] for entry in inherited.values()) == 356

    query = stage("query-boundary-comparison.json")
    baseline = data["stage489/query-boundary-baseline.jsonl"]
    observed = data["stage489/query-boundary-candidate.jsonl"]
    assert baseline == observed and binding(observed) == query["outcomes"]
    assert binding(data["stage489/query-boundary-corpus.json"]) == query["corpus"]
    assert query["baseline_binary"] != query["candidate_binary"]
    rows = [json.loads(row) for row in observed.splitlines()]
    expected = stage("query-boundary-expected.json")
    assert {row["path"] for row in rows} == expected.keys() and len(rows) == len(expected) == query["cases"] == 54
    accepted = 0
    for row in rows:
        wanted = expected[row["path"]]
        for form in ("text_admission", "wire_admission"):
            report = json.loads(row[form]["report"])
            assert [error["code"] for error in report["errors"]] == wanted
            assert report["ok"] == (row[form]["module_debug"] is not None) == (not wanted)
        accepted += not wanted
    assert accepted == query["accepted"] == 12 and len(rows) - accepted == query["refused"] == 42
    return {"translation_exit": 2, "primary_diagnostics": 4,
            "exact_admission_cases": 356, "exact_query_cases": 54, "rust_tests": 39}


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent
    print(json.dumps(verify(root), sort_keys=True))
