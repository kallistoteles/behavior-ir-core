"""Verify the exact source-bound creation-field iteration proofs."""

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
    assert index["format"] == "core038.creation-field-step433.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage433.tar.xz.part{number:02}"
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


def check_translation(files, stage, label, roots, expected):
    def read(name):
        return json.loads(files[f"{stage}/{name}"])

    report = read("result.json")
    scope = read("scope.json")
    build = read("whole-acquisition-receipt.json")
    convert = read(label + "-receipt.json")
    source = read("source-before.json")
    assert source["parent_commit"] == report["source"]["parent_commit"]
    assert source["tree"] == build["input_tree"] == report["source"]["tree"]
    assert source["tree"] == read("composition.json")["tree"]
    assert scope["source"] == report["source"]
    assert read("source-after.json") == {**report["source"], "unchanged": True}
    assert build["exit"] == 0 and not build["stop"] and not convert["stop"]
    for stream in ("stdout", "stderr"):
        assert convert[stream] == binding(files[f"{stage}/{label}.{stream}"])
        assert build[stream] == binding(files[f"{stage}/whole-acquisition.{stream}"])
    ir_bytes = files[f"{stage}/{label}.llbc"]
    assert build["intermediate"] == report["input"] == binding(ir_bytes)
    assert all(flag in convert["argv"] for flag in ("-strict-joins", "-warnings-as-errors"))
    ir = json.loads(ir_bytes)
    assert ir["has_errors"] is False
    declarations = ir["translated"]
    options = declarations["options"]
    assert options["start_from"] == roots == scope["start_from"]
    assert options["opaque"] == scope["explicit_opaque_items"]
    assert options["include"] == options["exclude"] == []
    assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    actual = ["::".join(token["Ident"][0] for token in item["item_meta"]["name"] if "Ident" in token)
              for item in declarations["fun_decls"] if item and item["item_meta"]["started_from"]]
    assert sorted(actual) == sorted(name.replace("crate::", "behavior_core::", 1) for name in roots)
    relpath = "crates/behavior-core/src/admit/typecheck.rs"
    [admission] = [item for item in declarations["files"] if item and item["crate_name"] == "behavior_core"
                   and item["name"].get("Local") == relpath]
    assert binding(admission["contents"].encode()) == source["files"][relpath]
    assert report["exit"] == convert["exit"] == expected["exit"]
    if report["exit"] == 0:
        assert report["products"] and "Funs.lean" in report["products"]
        products = {name.split("/")[-1]: binding(data) for name, data in files.items()
                    if name.startswith(f"{stage}/generated/")}
        assert products == report["products"]
    else:
        assert report["products"] == {}
        errors = files[f"{stage}/{label}.stdout"]
        for marker in expected["markers"]:
            assert marker.encode() in errors
    return report["source"]["tree"]


def check_proof(files):
    directory = "lean/project/CreationChecks430/"
    extraction = "stage430/generated/"
    for name in ("Types", "FunsExternal", "Funs"):
        template = name + "_Template" if name.endswith("External") else name
        assert files[directory + name + ".lean"] == files[extraction + template + ".lean"]
    models = files[extraction + "TypesExternal_Template.lean"]
    for original, model in (
        ("axiom serde_json.map.Map (K : Type _) (V : Type _) : Type",
         "structure serde_json.map.Map (K : Type u) (V : Type v) where\n  entries : List (K × V)"),
        ("axiom alloc.collections.btree.map.BTreeMap (K : Type _) (V : Type _) (A :\n  Type _) : Type",
         "structure alloc.collections.btree.map.BTreeMap (K : Type u) (V : Type v) (A : Type w) where\n  entries : List (K × V)"),
    ):
        assert models.count(original.encode()) == 1
        models = models.replace(original.encode(), model.encode())
    assert files[directory + "TypesExternal.lean"] == models
    for label, module, code in (
        *(('CreationChecks430-' + name, 'CreationChecks430/' + name, 0)
          for name in ('TypesExternal', 'Types', 'FunsExternal', 'Funs')),
        ('CreationFieldStep', 'CreationFieldStep', 0), ('CreationFieldStepAxioms', 'CreationFieldStepAxioms', 0),
        ('WrongFieldRefusal', 'WrongFieldRefusal', 1), ('WrongFieldErrors', 'WrongFieldErrors', 1),
    ):
        stem = f"lean/logs/{label}"
        run = json.loads(files[stem + '.json'])
        assert run['exit'] == code and run['source'] == binding(files[f'lean/project/{module}.lean'])
        assert run['log'] == binding(files[stem + '.log'])
    for label, code, marker in (
        ('fields-fresh-kernel', 0, b'Fresh default kernel accepted 2 roots'),
        ('fields-substituted-proof', 1, b'(kernel) declaration type mismatch'),
    ):
        stem = f"lean/logs/{label}"
        run = json.loads(files[stem + '.json'])
        log = files[stem + '.log']
        assert run['exit'] == code and run['log'] == binding(log) and marker in log and b'sorryAx' not in log
    proof = files['lean/project/CreationFieldStep.lean']
    for name, clause, wrong in (
        ('WrongFieldRefusal', b'bad = (failed || decision.isNone)', b'bad = failed'),
        ('WrongFieldErrors', b'observedErrors = updatedErrors', b'observedErrors = errors'),
    ):
        assert proof.count(clause) == 1
        modified = proof.replace(clause, wrong).replace(b'namespace CreationFieldStep', f'namespace {name}'.encode())
        modified = modified.replace(b'end CreationFieldStep', f'end {name}'.encode())
        assert modified == files[f'lean/project/{name}.lean']
        assert b'unsolved goals' in files[f'lean/logs/{name}.log']
    replay = files['lean/project/ReplayCreationFieldStep.lean']
    assert b'[\x60CreationFieldStep.consumesField, \x60CreationFieldStep.finishesFields]' in replay
    audit = files['lean/logs/CreationFieldStepAxioms.log']
    assert b'sorryAx' not in audit
    expected_types = re.findall(rb"depends on axioms: \[(.*?)\]", audit, re.S)
    assert len(expected_types) == 2 and expected_types[0] == expected_types[1]
    names = {name.strip() for name in expected_types[0].split(b',')}
    actual = set(re.findall(rb'^Declared axiom in closure (\S+)$', files['lean/logs/fields-fresh-kernel.log'], re.M))
    assert len(names) == 57 and names == actual
    return {'roots': 2, 'negative_controls': 3, 'audited_axioms': len(names)}


def verify(root):
    files = unpack(root)
    roots = ['crate::admit::typecheck::creation_identity', 'crate::admit::typecheck::creation_values']
    scoped = check_translation(files, 'stage430', 'CreationChecks430', roots, {'exit': 0})
    opaque = json.loads(files['stage430/opaque-declarations.json'])
    ir = json.loads(files['stage430/CreationChecks430.llbc'])['translated']
    assert [row['path'] for row in opaque] == [
        ['behavior_core', 'admit', 'typecheck', 'expr'],
        ['behavior_core', 'semantic', 'types', 'fmt'],
        ['behavior_core', 'admit', 'hash', 'sha256_chunks'],
    ]
    for boundary in opaque:
        [actual] = [row for row in ir['fun_decls'] if row and
                    [part['Ident'][0] for part in row['item_meta']['name'] if 'Ident' in part] == boundary['path']]
        assert actual['body'] == actual['item_meta']['opacity'] == boundary['body'] == 'Opaque'
        assert actual['item_meta']['span'] == boundary['span']
    whole = check_translation(files, 'stage431', 'Lifecycle431', ['crate::admit::typecheck::lifecycle'],
        {'exit': 2, 'markers': ['lines 2330:4-2336:5', 'aeneas/interp/InterpReduceCollapse.ml, line 1151']})
    return {'creation_check_tree': scoped, 'outer_loop_tree': whole, 'lean': check_proof(files)}


if __name__ == '__main__':
    print(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent))
