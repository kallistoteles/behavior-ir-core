"""Verify the archive, generated-source correspondence and recorded outcomes."""

import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.derived-call-graph509.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_archive(directory):
    index = json.loads((directory / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage509.tar.xz.part{number:02d}"
        piece = (directory / item["name"]).read_bytes()
        assert 0 < len(piece) <= 45000 and binding(piece) == item["binding"]
        pieces.append(piece)
    payload = b"".join(pieces)
    assert binding(payload) == index["archive"] and len(payload) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=io.BytesIO(payload), mode="r:xz") as tar:
        for member in tar:
            name = Path(member.name)
            assert not name.is_absolute() and ".." not in name.parts and not DENIED.intersection(name.parts)
            assert member.isfile() and member.name not in files and member.size <= 16 * 1024**2
            data = tar.extractfile(member).read()
            assert binding(data) == index["files"][member.name]
            files[member.name] = data
    assert files.keys() == index["files"].keys()
    return files


def verify(directory):
    files = load_archive(directory)

    def json_file(path):
        return json.loads(files[path])

    stages = {"graph": ("GraphRegistry507", "graph-selection",
                         "NativeGraphRegistry.exactRegistryFromSelection", 5912),
              "calls": ("RecursiveExpression507", "derived-call",
                         "NativeDerivedRegistryCall.exactAcceptedFromRegistry", 7431)}
    for scope, (namespace, label, theorem, closure) in stages.items():
        modules = json_file(f"{scope}/complete-module-binding.json")
        for name, pair in modules.items():
            template = name + ("_Template" if name.endswith("External") else "")
            raw = files[f"{scope}/emitted/{template}.lean"]
            checked = files[f"{scope}/checked/{name}.lean"]
            assert binding(raw) == pair["emitted"] and binding(checked) == pair["checked"]
            if name == "Funs":
                expected = raw.replace(b"public import Aeneas\n", b"public import Aeneas\npublic import RecursiveLoopOrder\n")
                if scope == "graph":
                    assert expected.count(rb"\226\134\146") == 1
                    expected = expected.replace(rb"\226\134\146", "→".encode())
                assert expected == checked
            if name == "Types":
                assert raw == checked
            build = json_file(f"{scope}/logs/{namespace}-{name}.json")
            assert build["exit"] == 0 and build["source"] == binding(checked)
    for scope, label, theorem, roots, closure in (
        ("graph", "graph-selection", "NativeGraphRegistry.exactRegistryFromSelection", 3, 5912),
        ("graph", "graph-preparation", "NativeGraphPreparationRegistry.exactRegistryFromPreparation", 2, 5984),
        ("calls", "derived-call", "NativeDerivedRegistryCall.exactAcceptedFromRegistry", 3, 7431),
    ):
        for suffix, code in (("fresh-kernel", 0), ("substituted-proof", 1)):
            path = f"{scope}/logs/{label}-{suffix}"
            receipt = json_file(path + ".json")
            log = files[path + ".log"]
            assert receipt["exit"] == code and receipt["log"] == binding(log)
            if code:
                assert f"declaration type mismatch, '{theorem}'".encode() in log
            else:
                assert f"Fresh default kernel accepted {roots} roots".encode() in log
                assert f"Selected closure contained {closure} declarations".encode() in log

    ir_bytes = files["graph/GraphRegistry507.llbc"]
    graph = json_file("graph/result.json")
    assert graph["exit"] == 0 and graph["input"] == binding(ir_bytes)
    ir = json.loads(ir_bytes)["translated"]
    assert ir["options"]["opaque"] == ["crate::admit::typecheck::derived_item"]
    assert ir["options"]["start_from"] == [
        "crate::admit::graph::evaluation_order", "crate::admit::typecheck::ordered_derived_items",
        "crate::admit::typecheck::universe_use"]
    graph_source = "crates/behavior-core/src/admit/graph.rs"
    [actual] = [row for row in ir["files"] if row and row["crate_name"] == "behavior_core"
                and row["name"].get("Local") == graph_source]
    assert actual["contents"].encode() == files["graph/source/graph.rs"]
    beginning = b"    let mut order = Vec::new();"
    ending = b"    Ok(order)"
    def selection_loop(source):
        assert source.count(beginning) == source.count(ending) == 1
        return source.split(beginning, 1)[1].split(ending, 1)[0]
    assert selection_loop(files["graph/source/graph.rs"]) == selection_loop(files["graph/source/measured-release-graph.rs"])

    native = json_file("typed508/compare.json")
    assert native["release_binary"] != native["trial_binary"]
    expected = json_file("typed508/expected.json")
    release = files["typed508/release.jsonl"]
    assert native["outcomes"] == binding(release)
    seen = set()
    counts = Counter()
    for data in release.splitlines():
        case = json.loads(data)
        name = case["path"]
        assert name not in seen
        seen.add(name)
        wanted = expected[name]
        for form in ("text_admission", "wire_admission"):
            observation = case[form]
            report = json.loads(observation["report"])
            assert report["errors"] == wanted
            assert report["ok"] == (observation["module_debug"] is not None) == (not wanted)
        counts[wanted[0]["code"] if wanted else "accepted"] += 1
    assert seen == expected.keys() and len(seen) == native["cases"] == 384
    assert counts == native["counts"]
    suites = json_file("typed508/recursive-native-admission.json")
    assert suites["source"]["tree"] == native["trial_tree"]
    assert suites["tests"]["exit"] == 0
    assert sum(row["cases"] for row in suites["comparisons"].values()) == 356
    failed = json_file("typed508/translation/result.json")
    assert failed["exit"] == 2 and failed["source"]["tree"] == native["trial_tree"]
    assert failed["products"] == {}
    diagnostic = files["typed508/translation/OrderedTypedRegistry508.stdout"]
    assert b"resolve.rs', lines 613:8-618:9" in diagnostic
    assert b"typecheck.rs', lines 2737:26-2737:59" in diagnostic

    stage509 = json_file("typed509/result.json")
    assert stage509["source"]["tree"] == json_file("typed509/composition.json")["tree"]
    assert stage509["exit"] == 1 and stage509["products"] == {}
    setup = json_file("typed509/OrderedTypedRegistry509-receipt.json")
    setup_log = files["typed509/OrderedTypedRegistry509.stderr"]
    assert setup["stderr"] == binding(setup_log) and b"tmp: No such file or directory" in setup_log
    if "typed509/retry-result.json" in files:
        retry = json_file("typed509/retry-result.json")
        assert retry["source"] == stage509["source"] and retry["input"] == stage509["input"]
        assert retry["exit"] == 2 and retry["products"] == {}
        diagnostic = files["typed509/OrderedTypedRegistry509Retry.stdout"]
        assert b"resolve.rs', lines 714:12-719:13" in diagnostic
        assert b"translate the function 'behavior_core::admit::resolve::params" in diagnostic
        assert diagnostic.count(b"Could not translate the function") == 1
    if "typed509/compare.json" in files:
        new = json_file("typed509/compare.json")
        assert new["trial_tree"] == json_file("typed509/composition.json")["tree"]
        assert new["trial_binary"] not in (native["trial_binary"], native["release_binary"])
        assert new["outcomes"] == native["outcomes"] and new["counts"] == native["counts"]
    return len(files)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", nargs="?", type=Path, default=Path(__file__).absolute().parent)
    args = parser.parse_args()
    print(f"Verified {verify(args.directory)} archived files, eight theorem roots, three negative controls and 384 exact native outcomes.")
