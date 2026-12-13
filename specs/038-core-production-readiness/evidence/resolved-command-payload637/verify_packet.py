"""Verify exact native observations, shared Rust extraction and proof receipts."""

import hashlib
import io
import json
from pathlib import Path
import re
import tarfile


ROOT = Path(__file__).resolve().parent
TREE = "6acee12e6bdc9115a70a65e3e7b45128ff8a47ba"
SCOPES = (
    ("", "JoinedPayload637", 0, None),
    ("-with-clone", "AssemblyPayload637", 2, b"trim_end_matches"),
    ("-with-format", "AssemblyPayloadFormat637", 2, b"Can't end abstraction"),
)


def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def git_blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def bodies(raw):
    text = raw.decode().replace("_root_.Bool", "Bool")
    return {name: body.encode() for name, body in re.findall(
        r"^(?:def|theorem) ([\w.]+)\n([\s\S]*?)(?=\n\n(?:/--|end behavior_core|@\[))", text, re.M)}


def members():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.resolved-command-payload637.v1"
    parts = []
    for row in index["parts"]:
        assert re.fullmatch(r"stage637\.tar\.xz\.part\d\d", row["name"])
        part = (ROOT / row["name"]).read_bytes()
        assert binding(part) == row["binding"]
        parts.append(part)
    compressed = b"".join(parts)
    assert binding(compressed) == index["archive"]
    files = {}
    with tarfile.open(fileobj=io.BytesIO(compressed), mode="r:xz") as tar:
        for member in tar:
            path = Path(member.name)
            assert member.isfile() and not path.is_absolute() and ".." not in path.parts
            assert member.name not in files and member.name in index["files"] and member.size <= 24 * 1024**2
            raw = tar.extractfile(member).read()
            assert binding(raw) == index["files"][member.name]
            files[member.name] = raw
    assert files.keys() == index["files"].keys()
    return files


def verify_sources(files, load):
    assert load("previous-report/remote-readback.json")["commit"] == "da23b1bf5b73cd8fd4dc6270e964b84bfd7fb1a1"
    assert load("previous-joined/remote-readback.json")["commit"] == "586d842d15625030a3d29565bd028350b2cc4f75"
    assert git_blob(files["previous-joined/archive-index.json"]) == "5591efacc5e46dd2f1d3841bc6ad4c6fa8c7fa3b"
    assert load("previous-payload/remote-object-check.json")["commit"] == "017fb845d998942fae305a28049a641e5def92f2"
    assert git_blob(files["previous-payload/archive-index.json"]) == "8d55d737c5df549b949968902462fb13ac88fe13"
    assert git_blob(files["previous-payload/source.patch"]) == "233c4bbcd976bfc6cbb4f6b107ff189e7a85ba99"
    previous_payload = load("previous-payload/archive-index.json")["files"]
    assert binding(files["previous-payload/Funs.lean"]) == previous_payload["scoped/generated/Funs.lean"]
    previous_joined = load("previous-joined/archive-index.json")["files"]
    assert binding(files["previous-joined/Funs.lean"]) == previous_joined["subject/generated/Funs.lean"]
    subject = load("subject/subject.json")
    source_binding = load("subject/binding.json")
    assert subject["tree"] == TREE and source_binding["result"] == subject
    assert source_binding["parent"] == load("previous-assembly/observations.json")["subject"]
    path = source_binding["path"]
    raw_source = files["subject/source/" + path]
    assert binding(raw_source) == source_binding["source"]
    assert raw_source.count(b"fn command_payload_has_declared_fields(") == 1
    for suffix, label, status, diagnostic in SCOPES:
        scope = load(f"subject/scope{suffix}.json")
        translation = load(f"subject/result{suffix}.json")
        acquisition = load(f"subject/{label}-receipt.json")
        assert scope["trial"] == translation["trial"] == subject and acquisition["input_tree"] == TREE
        assert scope["exact_sources"][path] == {"blob": git_blob(raw_source), "binding": binding(raw_source)}
        assert acquisition["exit"] == 0 and acquisition["intermediate"] == translation["ir"]
        assert translation["exit"] == status
        assert "crate::admit::typecheck::command_payload_has_declared_fields" in scope["start_from"]
        if diagnostic is not None:
            assert not translation["products"]
            assert diagnostic in files[f"subject/Direct{label}.stdout"]
    revised = files["subject/generated/Funs.lean"]
    assert binding(revised) == load("subject/result.json")["products"]["Funs.lean"]
    previous, payload, current = [bodies(raw) for raw in
                                  (files["previous-joined/Funs.lean"], files["previous-payload/Funs.lean"], revised)]
    correspondence = load("subject/proof-source-binding.json")
    assert correspondence["subject"] == subject
    for record, original, total in (("payload_bodies", payload, 3), ("reused_bodies", previous, 115)):
        assert len(correspondence[record]) == total
        for key, digest in correspondence[record].items():
            assert original[key] == current[key] and binding(current[key]) == digest


def verify_native(files, load):
    native = load("native/results.json")
    ancestor = load("previous-assembly/observations.json")
    assert native["subject"] == load("subject/subject.json") and native["predecessor"] == ancestor["subject"]
    assert native["build"]["exit"] == native["clippy"]["exit"] == 0
    assert native["clippy"]["log"] == binding(files["native/locked-clippy.log"])
    assert native["graphs"]["exit"] == 0 and native["graphs"]["log"] == ancestor["graph_run"]["log"]
    assert native["payload"]["current"]["executable"] != native["payload"]["candidate"]["executable"]
    for key, row in native["cases"].items():
        old = ancestor["matrices"].get(key) if key != "assembled" else load("previous-assembly/typed-products.json")
        assert row["run"]["exit"] == 0 and row["run"]["log"] == old["run"]["log"] and row["cases"] == old["cases"]
    assert sum(row["cases"] for row in native["cases"].values()) == 1787
    reference = files["native/current-payload.jsonl"]
    actual = files["native/candidate-payload.jsonl"]
    assert actual == reference
    for key, raw in (("current", reference), ("candidate", actual)):
        row = native["payload"][key]
        assert row["run"]["exit"] == 0 and row["run"]["log"] == binding(raw) and row["accepted"] == 32
    *cases, duplicate = map(json.loads, actual.splitlines())
    assert len(cases) == 512
    observed = {}
    accepted = 0
    for case in cases:
        d, p, reverse, guard = (case[k] for k in ("declaration", "payload", "reverse", "guard"))
        key = (d, p, reverse, guard)
        assert key not in observed
        output = case["result"]
        if d == p:
            accepted += 1
            assert json.loads(output["report"])["ok"] and output["observed"]["result"] == "ALLOW"
            assert len(output["observed"]["commands"]["intents"]) == int(guard)
        else:
            report = json.loads(output["refused"])
            assert not report["ok"] and report["errors"][0]["code"] == "COMMAND_PAYLOAD_FIELDS"
        observed[key] = True
    assert set(observed) == {(d, p, r, g) for d in range(8) for p in range(16) for r in (False, True) for g in (False, True)}
    assert accepted == 32 and json.loads(duplicate["refused"])["errors"][0]["code"] == "DUPLICATE_NAME"


def verify_proofs(files, load):
    mounted = load("proof/mount.json")
    for label, recorded in mounted.items():
        suffix = "_Template" if label.endswith("External") else ""
        assert recorded["original"] == binding(files[f"subject/generated/{label}{suffix}.lean"])
        assert recorded["mounted"] == binding(files[f"proof/project/DirectJoinedPayload637/{label}.lean"])
    proofs = load("proof/proof-mount.json")["modules"]
    assert len(proofs) == 17
    for module, transform in proofs.items():
        receipt = load(f"proof/logs/{module}.json")
        assert receipt["exit"] == 0 and receipt["source"] == transform["mounted"] == binding(files[f"proof/project/{module}.lean"])
    for module in ("ResolvedCommandChecks", "CommandFieldUniqueness", "ResolvedCommandPayload"):
        receipt = load(f"proof/logs/{module}.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"proof/project/{module}.lean"])
    roots = load("proof/axioms.json")
    assert len(roots) == 10 and "ResolvedCommandPayload.exactFromResolvedFields" in roots
    events = load("proof/kernel-axioms.json")
    assert set(events["closure"]) - set().union(*map(set, roots.values())) == set(events["outside_printed_roots"])
    assert "sorryAx" not in events["closure"]
    for label, (status, marker) in {
        "payload-kernel": (0, b"Fresh default kernel accepted 10 roots"),
        "payload-invalid-proof": (1, b"declaration type mismatch, 'ResolvedCommandPayload.exactFromResolvedFields'"),
    }.items():
        checked = load(f"proof/logs/{label}.json")
        log = files[f"proof/logs/{label}.log"]
        assert checked["exit"] == status and checked["log"] == binding(log) and marker in log


def main():
    files = members()
    def load(name):
        return json.loads(files[name])
    verify_sources(files, load)
    verify_native(files, load)
    verify_proofs(files, load)
    print("Verified 10 fresh proof roots, 118 matching generated definitions, and 513 complete payload observations.")


if __name__ == "__main__":
    main()
