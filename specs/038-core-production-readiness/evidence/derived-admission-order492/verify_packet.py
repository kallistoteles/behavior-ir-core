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
    assert index["format"] == "core038.derived-admission-order492.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage492.tar.xz.part{number:02}"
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

TRIAL = "6d2b4726b693d824ee032cc362ce580571e7ba05"


def verify(root):
    data = unpack(root)

    def json_of(name):
        return json.loads(data[name])

    def stage(name):
        return json_of("stage492/" + name)

    source_path = "crates/behavior-core/src/admit/typecheck.rs"
    source = data["stage492/source/" + source_path]
    composition = stage("composition.json")
    assert composition["paths"] == [source_path] and composition["tree"] == TRIAL
    result = stage("result.json")
    assert (result["source"]["tree"], result["exit"], result["products"]) == (TRIAL, 2, {})
    acquire = stage("whole-acquisition-receipt.json")
    assert (acquire["input_tree"], acquire["exit"], acquire["stop"]) == (TRIAL, 0, None)
    assert acquire["intermediate"] == result["input"]
    translation = stage("RecursiveExpression492-receipt.json")
    log = data["stage492/RecursiveExpression492.stdout"]
    assert translation["exit"] == 2 and translation["stop"] is None and translation["stdout"] == binding(log)
    assert translation["stderr"] == binding(data["stage492/RecursiveExpression492.stderr"])
    previous = json_of("prior491/recursive-translation-delta.json")
    delta = stage("recursive-translation-delta.json")
    assert delta["trial"]["tree"] == TRIAL and delta["input"] == result["input"]
    assert delta["source_file"] == binding(source)
    [old_failure] = previous["primary_diagnostics"]
    [failure] = delta["primary_diagnostics"]
    assert old_failure["owner"] == failure["owner"] == "non_operator"
    assert "args.iter().zip(&d.params)" in "\n".join(old_failure["source_lines"])
    assert "for v in values" in failure["source_lines"][0]
    start, _, stop, _ = failure["span"]
    assert failure["source_lines"] == source.decode().splitlines()[start - 1:stop]
    assert b"ValuesUtils.ml, line 43" in log
    scope = stage("scope.json")
    old_scope = json_of("prior491/scope.json")
    for key in ("start_from", "explicit_opaque_items", "translator"):
        assert scope[key] == old_scope[key]

    inventory = stage("recursive-call-inventory.json")
    assert inventory["source_tree"] == TRIAL and inventory["input"] == result["input"]
    assert inventory["rust"] == binding(source)
    roots = inventory["transparent_roots"]
    assert len(roots) == len(inventory["routes"]) == 14
    for route, nodes in inventory["routes"].items():
        origin, target = route.split("/")
        assert nodes[0]["id"] == roots[origin]["id"] and nodes[-1]["id"] == roots[target]["id"]
    ordered = inventory["routes"]["first_derived_argument_problem/derived_argument_problem"]
    assert len(ordered) == 2

    native = stage("native-check/recursive-native-admission.json")
    assert native["source"] == composition and native["tests"]["exit"] == native["build"]["exit"] == 0
    assert native["build"]["log"] == binding(data["stage492/native-check/native-build.log"])
    tests = data["stage492/native-check/recursive-existing-tests.log"]
    assert native["tests"]["log"] == binding(tests)
    old_native = json_of("prior491/recursive-native-admission.json")
    assert native["library"] != old_native["library"]
    assert {key: value["result"]["log"] for key, value in native["comparisons"].items()} == {
        key: value["result"]["log"] for key, value in old_native["comparisons"].items()}
    assert sum(value["cases"] for value in native["comparisons"].values()) == 356
    counts = re.findall(rb"^test result: ok\. (\d+) passed; 0 failed; 0 ignored;", tests, re.M)
    assert len(counts) == 8 and sum(map(int, counts)) == 39

    comparisons = (
        "fold-comparison.json", "derived-argument-comparison.json", "query-boundary-comparison.json",
    )
    cases = 0
    for name in comparisons:
        prior = json_of("prior491/" + name)
        current = stage("comparisons/" + name)
        assert current["candidate_binary"] != prior["candidate_binary"]
        for key in ("corpus", "outcomes", "cases"):
            assert current[key] == prior[key]
        cases += current["cases"]
    assert cases == 378
    profile = stage("membership/stage492-membership-comparison.json")
    expected = stage("membership/membership-expected.json")
    output = data["stage492/membership/release-membership.jsonl"]
    assert binding(output) == profile["outcomes"]
    assert profile["corpus"] == binding(data["stage492/membership/membership-corpus.json"])
    assert profile["expected"] == binding(data["stage492/membership/membership-expected.json"])
    assert profile["candidate_binary"] == stage("comparisons/fold-comparison.json")["candidate_binary"]
    observed = [json.loads(row) for row in output.splitlines()]
    assert len(observed) == len(expected) == profile["cases"] == 54
    assert {row["path"] for row in observed} == expected.keys()
    for row in observed:
        expectation = expected[row["path"]]
        for form in ("wire_admission", "text_admission"):
            observation = row[form]
            if form == "wire_admission" and expectation["code"] == "DECODE_ERROR":
                assert expectation["contains"] in observation["decode_error"]
                continue
            report = json.loads(observation["report"])
            errors = report["errors"]
            if expectation["code"]:
                assert len(errors) == 1 and errors[0]["code"] == expectation["code"]
                assert errors[0].get("loc") == expectation["loc"] and expectation["contains"] in errors[0]["message"]
            else:
                assert report["ok"] and not errors and report["items"]["derived:member"]
    return {"translation_exit": 2, "primary_diagnostics": 1, "transparent_call_routes": 14,
            "integrated_release_observations": cases + len(observed),
            "earlier_observations": 356, "rust_tests": 39}


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent
    print(json.dumps(verify(root), sort_keys=True))
