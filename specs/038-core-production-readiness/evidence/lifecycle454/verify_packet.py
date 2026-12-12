"""Verify the exact source-bound complete lifecycle Lean build and component proofs."""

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
    assert index["format"] == "core038.lifecycle454.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage454.tar.xz.part{number:02}"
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


def check_boundaries(files, stage, label, expected):
    frozen = files[f'stage{stage}/{label}.llbc']
    ir = json.loads(frozen)['translated']
    for path in expected:
        [actual] = [row for row in ir['fun_decls'] if row and
                    [part['Ident'][0] for part in row['item_meta']['name'] if 'Ident' in part] == path]
        assert actual['body'] == actual['item_meta']['opacity'] == 'Opaque'
    roots = [['behavior_core', 'admit', 'typecheck', name] for name in (
        'lifecycle', 'admit_lifecycle_entry', 'repeats_creation', 'repeats_removal', 'already_updated')]
    for path in roots:
        [actual] = [row for row in ir['fun_decls'] if row and
                    [part['Ident'][0] for part in row['item_meta']['name'] if 'Ident' in part] == path]
        assert actual['item_meta']['opacity'] == 'Transparent' and isinstance(actual['body'], dict)
    generated = files[f'stage{stage}/generated/Funs.lean']
    for definition in (b'def admit.typecheck.lifecycle', b'def admit.typecheck.lifecycle_loop.body',
                       b'def admit.typecheck.admit_lifecycle_entry', b'def admit.typecheck.repeats_creation',
                       b'def admit.typecheck.repeats_removal', b'def admit.typecheck.already_updated'):
        assert b'\n' + definition + b'\n' in generated


def check_lean(files, folder, module, final_exit):
    source = f'{folder}/project/{module}/'
    stage = int(module.removeprefix('Lifecycle'))
    generated = f'stage{stage}/generated/'
    for name in ('Types', 'FunsExternal', 'Funs'):
        template = name + '_Template' if name.endswith('External') else name
        assert files[source + name + '.lean'] == files[generated + template + '.lean']
    models = files[generated + 'TypesExternal_Template.lean']
    for original, model in (
        ('axiom serde_json.map.Map (K : Type _) (V : Type _) : Type',
         'structure serde_json.map.Map (K : Type u) (V : Type v) where\n  entries : List (K × V)'),
        ('axiom alloc.collections.btree.map.BTreeMap (K : Type _) (V : Type _) (A :\n  Type _) : Type',
         'structure alloc.collections.btree.map.BTreeMap (K : Type u) (V : Type v) (A : Type w) where\n  entries : List (K × V)'),
    ):
        assert models.count(original.encode()) == 1
        models = models.replace(original.encode(), model.encode())
    assert files[source + 'TypesExternal.lean'] == models
    for name, code in (('TypesExternal', 0), ('Types', 0), ('FunsExternal', 0), ('Funs', final_exit)):
        stem = f'{folder}/logs/{module}-{name}'
        run = json.loads(files[stem + '.json'])
        assert run['exit'] == code and run['source'] == binding(files[source + name + '.lean'])
        assert run['log'] == binding(files[stem + '.log'])
    return final_exit


def check_components(files):
    modules = ('CreationFieldStep', 'CreationFieldFold', 'AdmissionDiagnostic', 'LifecycleComponents453')
    for module in modules:
        stamp = json.loads(files[f'lean453/logs/{module}.json'])
        data = files[f'lean453/project/{module}.lean']
        assert stamp['exit'] == 0 and stamp['source'] == binding(data)
        assert stamp['log'] == binding(files[f'lean453/logs/{module}.log'])
        if module != 'LifecycleComponents453':
            previous = files[f'previous/{module}.lean']
            assert data == previous.replace(b'CreationChecks430.Funs', b'Lifecycle452.Funs')
    logs = files['lean453/logs/LifecycleComponents453.log']
    earlier = files['previous/CreationFieldFoldAxioms.log'] + files['previous/AdmissionDiagnosticAxioms.log']
    previous, actual = [], []
    for data, roots in ((earlier, previous), (logs, actual)):
        for name, axioms in re.findall(rb"'([^']+)' depends on axioms: \[(.*?)\]", data, re.S):
            roots.append((name, {axiom.strip() for axiom in axioms.split(b',')}))
    assert len(actual) == 4 and actual == previous
    assert [len(names) for _, names in actual] == [57, 57, 9, 57]
    assert all(b'sorryAx' not in names for _, names in actual)
    logs = files['lean453/logs/lifecycle-components-fresh-kernel.log']
    kernel_allow = set(re.findall(rb'^Declared axiom in closure (\S+)$', logs, re.M))
    assert kernel_allow == set.union(*(names for _, names in actual))
    for label, code, marker in (
        ('lifecycle-components-fresh-kernel', 0, b'Fresh default kernel accepted 4 roots'),
        ('lifecycle-components-substituted-proof', 1, b'(kernel) declaration type mismatch'),
    ):
        stem = f'lean453/logs/{label}'
        entry = json.loads(files[stem + '.json'])
        assert entry['exit'] == code and entry['log'] == binding(files[stem + '.log'])
        assert marker in files[stem + '.log'] and b'sorryAx' not in files[stem + '.log']
    fragments = re.findall(rb'^Selected closure contained (\d+) declarations$', logs, re.M)
    assert len(fragments) == 1
    return {'rechecked_roots': 4, 'negative_controls': 1, 'declared_axioms': len(kernel_allow),
            'closure_declarations': int(fragments[0])}


def verify(root):
    files = unpack(root)
    roots = ['crate::admit::typecheck::lifecycle']
    tree = check_translation(files, 'stage452', 'Lifecycle452', roots, {'exit': 0})
    expected = [['behavior_core', 'admit', 'typecheck', 'expr'], ['behavior_core', 'pretty', 'text'],
                ['behavior_core', 'semantic', 'types', 'fmt'], ['behavior_core', 'admit', 'hash', 'sha256_chunks'],
                ['behavior_core', 'semantic', 'expr', 'clone_expr']]
    check_boundaries(files, 452, 'Lifecycle452', expected)
    declared = json.loads(files['stage452/opaque-declarations.json'])
    assert [row['path'] for row in declared] == expected and all(row['body'] == 'Opaque' for row in declared)
    assert files['lean453/logs/Lifecycle452-Funs.log'] == b''
    lowered = json.loads(files['previous/lifecycle-native.json'])
    assert lowered['composition']['tree'] == tree and lowered['existing_tests']['exit'] == 0
    return {'actual_source_tree': tree, 'whole_lean_build': check_lean(files, 'lean453', 'Lifecycle452', 0),
            'leaf_boundaries': len(expected), 'components': check_components(files)}


if __name__ == '__main__':
    print(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent))
