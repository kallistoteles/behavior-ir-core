"""Verify the independently published source, proof receipts and comparisons."""

from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import re
import tarfile

FORMAT = "core038.cycle-diagnostics521.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage521.tar.xz.part{slot:02d}"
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




REPLACEMENTS = {
    b"admit.graph.evaluation_order_loop4.body": b"DirectCycleGenerated.reportBody",
    b"admit.graph.evaluation_order_loop4": b"DirectCycleGenerated.report",
    b"admit.graph.evaluation_order": b"DirectCycleGenerated.evaluationOrder",
}


def encoded(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def rederive(source):
    items = {d["name"]: d for d in source["derived"]}
    edges = {}
    for key, row in items.items():
        expression = row["body"]
        if expression["op"] == "lit":
            args = []
        elif expression["op"] == "and":
            args = expression["args"]
        else:
            args = [expression]
        edges[key] = {node["name"] for node in args}
    errors = []
    covered = set()
    for start in sorted(edges):
        if start in covered:
            continue
        pending = [(start,)]
        seen = set()
        found = None
        while pending:
            path = pending.pop()
            if start in edges[path[-1]]:
                found = path
                break
            next_names = edges[path[-1]] - seen - covered - set(path)
            seen |= next_names
            pending += [(*path, node) for node in sorted(next_names, reverse=True)]
        if found is not None:
            covered.update(found)
            locations = [items[node]["loc"] for node in found]
            errors.append({"code": "CYCLE", "loc": locations[0], "related_locs": locations,
                "message": "derived values form a cycle: " + " → ".join((*found, start))})
    errors.sort(key=lambda err: (err["loc"]["file"], err["loc"]["line"]))
    assert errors
    return encoded({"errors": errors, "evaluation_order": [], "items": {}, "ok": False})


def verify(folder):
    files = load_bytes(folder)

    def read(path):
        return json.loads(files[path])

    trial = read("source/trial.json")
    product = files["source/graph.rs"]
    original = files["source/prior-graph.rs"]
    old = (b"            let mut error = AdmissionError::new(\n"
           b"                \"CYCLE\",\n"
           + "                format!(\"derived values form a cycle: {}\", path.join(\" → \")),\n".encode()
           + b"                None,\n            );")
    new = (b'            let mut message = "derived values form a cycle: ".to_string();\n'
           + '            message.push_str(&path.join(" → "));\n'.encode()
           + b'            let mut error = AdmissionError::new("CYCLE", message, None);')
    assert original.count(old) == 1 and product == original.replace(old, new, 1)
    assert trial["graph"] == binding(product)
    assert trial["graph_blob"] == hashlib.sha1(f"blob {len(product)}\0".encode() + product).hexdigest()
    acquisition = read("source/CycleReporting521-receipt.json")
    translation = read("source/DirectCycle521-receipt.json")
    extracted = read("source/result.json")
    assert acquisition["exit"] == translation["exit"] == extracted["exit"] == 0
    assert acquisition["input_tree"] == trial["tree"] == extracted["trial"]["tree"]
    assert acquisition["intermediate"] == extracted["ir"]
    emitted = files["source/emitted/Funs.lean"]
    mounted = files["lean/project/DirectCycleGenerated.lean"]
    bound = read("lean/direct-binding.json")
    assert binding(emitted) == extracted["products"]["Funs.lean"] == bound["emitted"]
    assert binding(mounted) == bound["compiled_module"]
    renaming = re.compile(b"|".join(re.escape(key) + rb"(?![A-Za-z0-9._])" for key in REPLACEMENTS))
    for symbol in REPLACEMENTS:
        pattern = rb"^def " + re.escape(symbol) + rb"\n[\s\S]*?(?=\n\n(?:/--|end behavior_core))"
        raw, = re.findall(pattern, emitted, re.MULTILINE)
        checked = renaming.sub(lambda match: REPLACEMENTS[match[0]], raw).replace(rb"\226\134\146", "→".encode())
        assert mounted.count(checked) == 1 and binding(checked) == bound["functions"][symbol.decode()]

    modules = read("lean/module-receipts.json")
    for name, label in modules.items():
        receipt = read(f"lean/logs/{label}.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"lean/project/{name}.lean"])
        assert receipt["log"] == binding(files[f"lean/logs/{label}.log"])
    positive = files["lean/project/ReboundOriginalCycleReport.lean"]
    original = mounted.replace(b"DirectCycleGenerated.", b"ReboundCycleReport.")
    assert positive.startswith(original)
    controls = {
        "ReboundUnclosedCycleMessage": (b"let s1 := alloc.vec.Vec.deref path1",
            b"let s1 := alloc.vec.Vec.deref (if False then path1 else path)", b"if False then path1 else path"),
        "ReboundNoPrimaryLocation": (b"ok { error with loc := (some l) }",
            b"ok { error with loc := if False then some l else none }", b"if False then some l else none"),
    }
    ledger = read("lean/control-binding.json")["variants"]
    assert ledger.keys() == {"ReboundOriginalCycleReport", *controls}
    for name, item in ledger.items():
        label = f"lean/logs/direct-cycle-control-{name}"
        data = files[f"lean/project/{name}.lean"]
        receipt = read(label + ".json")
        log = files[label + ".log"]
        assert binding(data) == receipt["source"] == item["source"] and binding(log) == receipt["log"]
        assert receipt["exit"] == item["expected_exit"] == int(name in controls)
        if name in controls:
            before, after, required = controls[name]
            assert original.count(before) == 1 and data == positive.replace(original, original.replace(before, after))
            assert required in log and b"unknownIdentifier" not in log
    for suffix, code, message in (("fresh-kernel", 0, b"Fresh default kernel accepted 8 roots"),
            ("substituted-proof", 1, b"declaration type mismatch, 'NativeCyclicSourceReport.exactRefusal'")):
        label = f"lean/logs/cycle-report-replay-{suffix}"
        receipt = read(label + ".json")
        log = files[label + ".log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and message in log

    inputs = read("native/corpus.json")
    expected = read("native/expected.json")
    assert expected == {entry["path"]: rederive(json.loads(entry["text"])) for entry in inputs}
    baseline = read("native/comparison.json")
    qualified = read("native/candidate-qualification.json")
    assert qualified["source"] == trial
    assert baseline["release"] == "ae316a7ae4d1e1a6d19cdbce369498aabdff9095" and baseline["trial_tree"] == trial["base_tree"]
    assert len({baseline["release_binary"]["sha256"], baseline["trial_binary"]["sha256"], qualified["binary"]["sha256"]}) == 3
    records = files["native/release.jsonl"]
    assert baseline["outcomes"] == binding(records) == qualified["observations"]["cyclic"]["results"]["log"]
    assert qualified["observations"]["general"]["cases"] == 202
    assert qualified["observations"]["general"]["results"]["log"]["sha256"] == "32e9b7822ed2f3473c5eac97943572916ca1dc8372d3310c9b73ede7af4396d1"
    seen = set()
    multiple = 0
    for row in map(json.loads, records.splitlines()):
        label = row["path"]
        assert label not in seen
        seen.add(label)
        for form in ("text_admission", "wire_admission"):
            assert row[form]["report"] == expected[label] and row[form]["module_debug"] is None
        multiple += len(json.loads(expected[label])["errors"]) > 1
    assert seen == expected.keys() and len(seen) == len(inputs) == qualified["observations"]["cyclic"]["cases"] == 1118
    assert baseline["counts"] == {"cases": 1118, "multiple_diagnostics": multiple} and multiple == 640
    assert all(qualified[key]["exit"] == 0 for key in ("build", "link", "tests"))
    test_log = files["native/candidate-tests.log"]
    assert binding(test_log) == qualified["tests"]["log"]
    assert sorted(map(int, re.findall(rb"test result: ok\. (\d+) passed; 0 failed", test_log))) == [4, 5, 5, 9]
    return len(files)


if __name__ == "__main__":
    print(f"Verified {verify(Path(__file__).absolute().parent)} archive entries, eight proof roots and 1,118 public cycle reports.")
