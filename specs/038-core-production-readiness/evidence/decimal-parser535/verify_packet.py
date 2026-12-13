"""Verify the independently published source, proof receipts and comparisons."""

import hashlib
import io
import json
from collections import Counter
from collections import Counter
from pathlib import Path
import re
import tarfile

FORMAT = "core038.decimal-parser535.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage535.tar.xz.part{slot:02d}"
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


def verify(folder):
    files = load_bytes(folder)

    def read(name):
        return json.loads(files[name])

    receipt = read("lean/decimal-source-binding.json")
    trial = read("source/stage534-trial.json")
    assert receipt["tree"] == trial["tree"] == "c2a81437f625787a1a4020986b07919d5efe6ead"
    source = files["source/decimal.rs"]
    assert binding(source) == receipt["source"]["binding"]
    assert hashlib.sha1(f"blob {len(source)}\0".encode() + source).hexdigest() == receipt["source"]["blob"]
    setup = read("source/CandidateLiteral534-receipt.json")
    translation = read("source/result.json")
    assert setup["input_tree"] == trial["tree"] and translation["trial"] == trial
    assert setup["exit"] == translation["exit"] == 0
    assert setup["intermediate"] == receipt["intermediate"] == binding(files["source/DirectCandidateLiteral534.llbc"])
    emitted = files["source/Funs.lean"]
    assert binding(emitted) == receipt["emitted"] == translation["products"]["Funs.lean"]
    assert len(receipt["definitions"]) == 23
    assert {"decimal.Dec.parse_str", "decimal.Dec.from_json", "decimal.MAX_DIGITS"} <= receipt["definitions"].keys()

    for name, label in read("lean/module-receipts.json").items():
        entry = read(f"lean/logs/{label}.json")
        assert entry["exit"] == 0 and entry["source"] == binding(files[f"lean/project/{name}.lean"])
        assert entry["log"] == binding(files[f"lean/logs/{label}.log"])
    controls = read("lean/decimal-controls.json")
    mutations = {
        "DecimalUsesComma": (b"i1 = 44#u8", b"Type mismatch"),
        "DecimalSkipsFractionLimit": ("let b2 ← ok false".encode(), b"spec_bind (exactFractionLength"),
    }
    assert set(controls) == set(mutations)
    for stem, (changed, marker) in mutations.items():
        control = controls[stem]
        assert control["from"].encode() in emitted and control["to"].encode() == changed
        assert control["source"] == binding(emitted)
        mutant = files[f"lean/project/{stem}.lean"]
        assert changed in mutant and control["mutant"] == binding(mutant)
        rejection = read(f"lean/logs/{stem}Proof.json")
        log = files[f"lean/logs/{stem}Proof.log"]
        assert rejection["exit"] == 1 and rejection["log"] == binding(log) and marker in log
        assert rejection["source"] == binding(files[f"lean/project/{stem}Proof.lean"])
    for label, status, marker in (
        ("decimal-fresh-replay", 0, b"Fresh default kernel accepted 10 roots"),
        ("decimal-rejected-replay", 1, b"declaration type mismatch, 'DecimalParserComposition.exactJson'"),
    ):
        replay = read(f"lean/logs/{label}.json")
        output = files[f"lean/logs/{label}.log"]
        assert replay["exit"] == status and replay["log"] == binding(output) and marker in output

    native = read("native/decimal-parser-comparison.json")
    assert native["trial"] == trial and native["release_tree"] == "6380aa7156439f62404ac45faeab2ddeb52e4929"
    assert native["harness"] == binding(files["native/decimal_observations.rs"])
    assert native["inputs"] == binding(files["native/decimal-parser-corpus.json"])
    a, b = native["arms"]["release"], native["arms"]["candidate"]
    assert a["executable"] != b["executable"]
    output = files["native/decimal-parser-observations.jsonl"]
    assert a["run"]["exit"] == b["run"]["exit"] == 0
    assert a["run"]["log"] == b["run"]["log"] == binding(output)
    inputs = read("native/decimal-parser-corpus.json")
    assert len(set(inputs)) == len(inputs) == len(output.splitlines()) == native["cases"] == 12538
    accepted = 0
    pattern = re.compile(r"(-?)([0-9]+)(?:\.([0-9]+))?\Z")
    for text, row in zip(inputs, map(json.loads, output.splitlines()), strict=True):
        match = pattern.fullmatch(text)
        if match:
            negative, whole, fraction = match.groups()
            fraction = fraction or ""
            digits = (whole + fraction).lstrip("0")
            if len(digits) <= 28 and len(fraction) <= 28:
                accepted += 1
                magnitude = int(digits or "0")
                sign = "-" if negative and magnitude else ""
                trimmed = fraction.rstrip("0")
                rendered = sign + (whole.lstrip("0") or "0") + ("." + trimmed if trimmed else "")
                assert row == {"mantissa": sign + str(magnitude), "scale": len(fraction), "normalized": rendered}
                continue
        assert row == {"refused": "Invalid"}
    assert accepted == native["accepted"] == 573
    assert native["cases"] - accepted == native["refused"] == 11965
    return len(files)


if __name__ == "__main__":
    import sys
    print(f"Verified {verify(Path(sys.argv[1]))} archive members")
