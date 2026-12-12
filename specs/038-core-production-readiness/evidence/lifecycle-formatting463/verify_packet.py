"""Verify the exact source-bound lifecycle fold, entry checks and native crate tests."""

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
    assert index["format"] == "core038.lifecycle-formatting463.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage463.tar.xz.part{number:02}"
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
            assert member.name not in files and member.name in index["files"]
            files[member.name] = archive.extractfile(member).read()
            assert binding(files[member.name]) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files


def exact_rebinding(raw, refined, lineage):
    # Derive the permitted substitutions again from the archived pre-refinement artifact.
    original = raw.decode()
    target = refined.decode()
    roots = {
        "store_value": "storeValue", "creation_field": "creationField",
        "creation_identity": "creationIdentity", "creation_values_loop.body": "creationValuesBody",
        "creation_values_loop": "creationValuesLoop", "creation_values": "creationValues",
        "admit_lifecycle_entry": "admitEntry", "lifecycle_loop.body": "lifecycleBody",
        "lifecycle_loop": "lifecycleLoop", "lifecycle": "lifecycle",
    }
    assert set(lineage) == set(roots)
    actual_defs = re.split(r"(?m)^(?=def LifecycleFormatted\.)", target)[1:]
    assert len(actual_defs) == len(roots)
    instance_to_end = {
        "semantic.types.Type.Insts.CoreFmtDisplay": "LifecycleFormat.ty",
        "(Shared0T.Insts.CoreFmtDisplay semantic.types.Type.Insts.CoreFmtDisplay)": "LifecycleFormat.ty",
        "(Shared0T.Insts.CoreFmtDisplay Str.Insts.CoreFmtDisplay)": "LifecycleFormat.view",
        "alloc.string.String.Insts.CoreFmtDisplay": "LifecycleFormat.owned",
        "(Shared0T.Insts.CoreFmtDisplay alloc.string.String.Insts.CoreFmtDisplay)": "LifecycleFormat.owned",
    }

    def replace_arguments(match):
        instance = " ".join(match.group(1).split())
        return instance_to_end[instance]

    decoder = r"core\.fmt\.rt\.Argument\.new_display\s+(\(Shared0T\.Insts\.CoreFmtDisplay\s+\S+?\)|[\w.]+\.CoreFmtDisplay)"
    by_root = {}
    for (name, _), checked in zip(roots.items(), actual_defs, strict=True):
        [start] = [row.start() for row in re.finditer(rf"(?m)^def admit\.typecheck\.{re.escape(name)}(?=\s)", original)]
        body = re.split(r"(?m)^/--|^end behavior_core\b", original[start:], 1)[0].strip()
        record = lineage[name]
        assert binding(body.encode()) == record["original"]
        rebound, nargs = re.subn(decoder, replace_arguments, body)
        assert nargs == body.count("core.fmt.rt.Argument.new_display") == record["arguments"]
        for before, after in (("core.fmt.Arguments.new", "LifecycleFormat.arguments"),
                              ("alloc.fmt.format", "LifecycleFormat.render")):
            assert body.count(before) == record["recipes"]
            rebound = rebound.replace(before, after)
        rebound, inlines = re.subn(r"core\.hint\.must_use\s+(\w+)", r"ok \1", rebound)
        assert inlines == record["recipes"]
        for before, after in roots.items():
            token = rf"admit\.typecheck\.{re.escape(before)}(?![.\w])"
            rebound = re.sub(token, "LifecycleFormatted." + after, rebound)
        assert rebound == checked.strip()
        assert binding(rebound.encode()) == record["refinement"]
        by_root[name] = body
    return by_root


def layouts_from_raw(definitions):
    sites = {}
    for name, body in definitions.items():
        arguments = re.findall(r"Array.make (\d+)#usize\s*\[\s*((?:\d+#u8[,\s]*)+)\]"
                               r"\)\s*\(Array.make (\d+)#usize\s*\[", body, re.S)
        for size, data, arity in arguments:
            layout = tuple(map(int, re.findall(r"(\d+)#u8", data)))
            assert len(layout) == int(size)
            key = (name, int(arity), layout)
            sites[key] = sites.get(key, 0) + 1
    return sites


def verify(root):
    files = unpack(root)
    prefix = "stage463/"
    links = json.loads(files["source-binding.json"])
    assert links["actual_source_tree"] == "7b0c0c9079ecf6834dd0a349db79a69521990873"
    raw = files["generated/Funs.lean"]
    assert binding(raw) == links["stage457_members"]["stage452/generated/Funs.lean"]
    lineage = json.loads(files[prefix + "refinement.json"])
    refined = files[prefix + "project/LifecycleFormatted.lean"]
    assert lineage["original"] == binding(raw) and lineage["refinement"] == binding(refined)
    assert len(lineage["definitions"]) == 10
    assert sum(row["arguments"] for row in lineage["definitions"].values()) == 32
    assert sum(row["recipes"] for row in lineage["definitions"].values()) == 23
    assert refined.count(b"LifecycleFormat.arguments") == 23
    assert refined.count(b"LifecycleFormat.render") == 23
    assert not any(token in refined for token in (b"core.fmt.rt.Argument.new_display", b"alloc.fmt.format"))
    definitions = exact_rebinding(raw, refined, lineage["definitions"])
    layouts = json.loads(files[prefix + "format-layouts.json"])
    raw_sites = layouts_from_raw(definitions)
    specified = {(row["source"], row["arity"], tuple(row["bytes"])): row["positions"] for row in layouts}
    assert raw_sites == specified

    assert len(layouts) == 13 and sum(row["positions"] for row in layouts) == 23
    assert links["layouts"] == [{key: row[key] for key in ("name", "positions", "arity")} for row in layouts]

    def receipt(name, code, source=None):
        log = files[f"{prefix}logs/{name}.log"]
        actual = json.loads(files[f"{prefix}logs/{name}.json"])
        assert actual["exit"] == code and actual["log"] == binding(log)
        if source:
            assert actual["source"] == binding(files[f"{prefix}project/{source}.lean"])
        return log.decode()

    for name in ("LifecycleFormat", "LifecycleFormatted", "LifecycleLayouts", "LifecycleDisplayNames",
                 "RetainedStorageFormatting", "RetainedRemovalFormatting", "RetainedFieldFormatting"):
        receipt(name, 0, name)
    audit = receipt("LifecycleFormattingProofs", 0, "LifecycleFormattingProofs")
    axioms = re.findall(r"'([^']+)' (?:depends on axioms: \[(.*?)\]|does not depend on any axioms)", audit, re.S)
    roots = [root for row in layouts for root in ("LifecycleLayouts." + row["name"], "LifecycleLayouts." + row["name"] + "Rendered")]
    roots += ["LifecycleDisplayNames.exactTypeText", "LifecycleDisplayNames.exactStrText",
              "RetainedStorageFormatting.exactFormattedDecision", "RetainedStorageFormatting.exactRendered",
              "RetainedStorageFormatting.exactFormattedRefusal", "RetainedRemovalFormatting.exactRendered",
              "RetainedRemovalFormatting.exactRefusalPath", "RetainedRemovalFormatting.exactRefusalDiagnostic",
              "RetainedFieldFormatting.exactQualifiedLabel", "RetainedFieldFormatting.exactStoragePath"]
    assert [name for name, _ in axioms] == roots and len(roots) == 36
    declared = {name.strip() for _, axes in axioms for name in axes.split(",") if name.strip()}
    assert "sorryAx" not in declared
    replay = receipt("lifecycle-formatting-fresh-kernel", 0)
    leaves = set(re.findall(r"^Declared axiom in closure (\S+)$", replay, re.M))
    assert leaves == declared and "Fresh default kernel accepted 36 roots" in replay
    closure = int(re.search(r"Selected closure contained (\d+) declarations", replay).group(1))
    substitution = receipt("lifecycle-formatting-substituted-proof", 1)
    assert "(kernel) declaration type mismatch" in substitution
    for label in ("WrongLossyLiteral", "WrongRepeatedArgument", "WrongQualifiedSeparator"):
        failure = receipt(label, 1, label)
        assert "proved that the proposition" in failure and "is false" in failure
    receipt("WrongStorageArgument", 0, "WrongStorageArgument")
    assert "unsolved goals" in receipt("ProofAgainstWrongStorageArgument", 1, "ProofAgainstWrongStorageArgument")

    native = json.loads(files[prefix + "native-format-result.json"])
    assert native["source"] == binding(files[prefix + "format_oracle.rs"])
    assert native["layout_inputs"] == binding(files[prefix + "format-layouts.json"])
    interpreter = files["native/sdk-format-loop.txt"]
    assert all(needle in interpreter for needle in (b"let mut arg_index = 0", b"n == 0xC0", b"n & 8 != 0",
                                                      b"output.write_str(s)", b"arg_index += 1"))
    receipt("native-format-build", 0)
    observed = {}
    for line in receipt("native-format-output", 0).splitlines():
        name, index, value = line.split("\t")
        assert (name, int(index)) not in observed
        observed[name, int(index)] = value
    expected = {}
    for row in layouts:
        for index, values in enumerate(native["inputs"]):
            expected[row["name"], index] = "".join(values[piece] if isinstance(piece, int) else piece
                                                   for piece in row["pieces"]).encode().hex()
    assert observed == expected and len(observed) == native["cases"] == 65
    return {"roots": len(roots), "axioms": len(declared), "closure_declarations": closure,
            "negative_controls": 5, "distinct_layouts": len(layouts), "sites": 23, "native_cases": len(observed)}


if __name__ == "__main__":
    print(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent))
