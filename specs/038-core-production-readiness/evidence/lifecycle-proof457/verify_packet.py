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
    assert index["format"] == "core038.lifecycle-proof457.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage457.tar.xz.part{number:02}"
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



FOLD_ROOTS = ['LifecycleFold.' + name for name in ('consumesEntry', 'finishesEntries', 'exactLoop', 'exactLifecycle')]
DECISION_ROOTS = [
    'LifecycleParameter.exactNamedParamResult', 'LifecycleConflicts.exactRepeatedRemoval',
    'LifecycleConflicts.exactUpdatedParameter', 'LifecycleHashEquality.exactHashEquality',
    'LifecycleHashEquality.exactCreationConflict', 'LifecycleCreationIdentity.exactAcceptedIdentity',
    'CreationProductProof.creationProduct', 'LifecycleRemoval.exactAcceptedRemoval',
    'LifecycleCreation.exactAcceptedCreation',
]


def check_module(files, directory, source, code=0):
    label = f'{directory}/logs/{source}'
    receipt = json.loads(files[label + '.json'])
    assert receipt['exit'] == code and receipt['log'] == binding(files[label + '.log'])
    assert receipt['source'] == binding(files[f'{directory}/project/{source}.lean'])


def check_dependency(files):
    source = 'lean453/project/Lifecycle452/'
    archive = 'stage452/generated/'
    models = files[archive + 'TypesExternal_Template.lean']
    for old, new in (
        ('axiom serde_json.map.Map (K : Type _) (V : Type _) : Type',
         'structure serde_json.map.Map (K : Type u) (V : Type v) where\n  entries : List (K × V)'),
        ('axiom alloc.collections.btree.map.BTreeMap (K : Type _) (V : Type _) (A :\n  Type _) : Type',
         'structure alloc.collections.btree.map.BTreeMap (K : Type u) (V : Type v) (A : Type w) where\n  entries : List (K × V)'),
    ):
        assert models.count(old.encode()) == 1
        models = models.replace(old.encode(), new.encode())
    assert models == files[source + 'TypesExternal.lean']
    captured = json.loads(files['lean-compiler-products.json'])
    for module in ('TypesExternal', 'Types', 'FunsExternal', 'Funs'):
        leaf = module + '_Template' if module.endswith('External') else module
        receipt = json.loads(files[f'lean453/logs/Lifecycle452-{module}.json'])
        assert receipt['exit'] == 0 and receipt['source'] == binding(files[source + f'{module}.lean'])
        assert receipt['log'] == binding(files[f'lean453/logs/Lifecycle452-{module}.log'])
        assert receipt['product'] == captured['fold'][module] == captured['decisions'][module]
        if module != 'TypesExternal':
            assert files[source + f'{module}.lean'] == files[archive + leaf + '.lean']


def check_roots(files, directory, tag, artifact, replay_source, roots):
    audit = files[f'{directory}/logs/{artifact}.log']
    record = [(name.decode(), {entry.strip() for entry in axioms.split(b',')}) for name, axioms in
              re.findall(rb"'([^']+)' depends on axioms: \[(.*?)\]", audit, re.S)]
    assert [name for name, _ in record] == roots
    expected = set.union(*(names for _, names in record))
    assert b'sorryAx' not in expected
    external = set(re.findall(rb'^axiom\s+(\S+)', b'\n'.join(files[f'lean453/project/Lifecycle452/{name}.lean'] for name in
        ('TypesExternal', 'FunsExternal')), re.M))
    assert expected <= external | {b'propext', b'Classical.choice', b'Quot.sound'}
    replay = files[f'{directory}/project/{replay_source}.lean']
    assert ('[' + ', '.join('`' + name for name in roots) + ']').encode() in replay
    for label, code, marker in (
        ('fresh-kernel', 0, f'Fresh default kernel accepted {len(roots)} roots'.encode()),
        ('substituted-proof', 1, b'(kernel) declaration type mismatch'),
    ):
        stem = f'{directory}/logs/{tag}-{label}'
        data = files[stem + '.log']
        receipt = json.loads(files[stem + '.json'])
        assert receipt['exit'] == code and receipt['log'] == binding(data) and marker in data
        assert b'sorryAx' not in data
    log = files[f'{directory}/logs/{tag}-fresh-kernel.log']
    actual = set(re.findall(rb'^Declared axiom in closure (\S+)$', log, re.M))
    assert expected == actual
    [closure] = re.findall(rb'^Selected closure contained (\d+) declarations$', log, re.M)
    return {'roots': len(roots), 'axioms': len(actual), 'closure_declarations': int(closure)}


def check_mutation(files, directory, mutant, module, clause, wrong):
    source = files[f'{directory}/project/{module}.lean']
    assert source.count(clause) == 1
    modified = source.replace(clause, wrong).replace(f'namespace {module}'.encode(), f'namespace {mutant}'.encode())
    modified = modified.replace(f'end {module}'.encode(), f'end {mutant}'.encode())
    assert modified == files[f'{directory}/project/{mutant}.lean']
    check_module(files, directory, mutant, 1)
    error = files[f'{directory}/logs/{mutant}.log'].lower()
    assert any(reason in error for reason in (b'type mismatch', b'unsolved goals', b'rewrite failed'))


def check_native_full(files, tree):
    final = json.loads(files['native/all-core-tests.json'])
    failed = json.loads(files['native/all-core-attempt1/all-core-tests.json'])
    for subject, prefix, exit_code, suites in (
        (final, 'native/', 0, 81), (failed, 'native/all-core-attempt1/', 1, 80),
    ):
        receipt = subject['receipt']
        log = files[prefix + 'all-core-tests.log']
        assert receipt['log'] == binding(log) and receipt['exit'] == exit_code
        assert receipt['argv'][1:] == ['test', '--release', '--offline', '--locked', '--jobs', '2', '-p', 'behavior-core']
        assert subject['tree'] == tree and subject['suites'] == suites
        totals = [tuple(map(int, row)) for row in re.findall(rb'^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored', log, re.M)]
        assert len(totals) == suites and tuple(map(sum, zip(*totals))) == (568, 0, 2)
        assert (subject['passed'], subject['failed'], subject['ignored']) == (568, 0, 2)
        assert b'Doc-tests behavior_core' in log
    assert b'failed to create temporary directory' in files['native/all-core-attempt1/all-core-tests.log']
    return {'suites': 81, 'passed': 568, 'failed': 0, 'ignored': 2}


def verify(root):
    files = unpack(root)
    tree = check_translation(files, 'stage452', 'Lifecycle452', ['crate::admit::typecheck::lifecycle'], {'exit': 0})
    assert tree == '7b0c0c9079ecf6834dd0a349db79a69521990873'
    expected = [['behavior_core', 'admit', 'typecheck', 'expr'], ['behavior_core', 'pretty', 'text'],
                ['behavior_core', 'semantic', 'types', 'fmt'], ['behavior_core', 'admit', 'hash', 'sha256_chunks'],
                ['behavior_core', 'semantic', 'expr', 'clone_expr']]
    check_boundaries(files, 452, 'Lifecycle452', expected)
    check_dependency(files)
    for module in ('LifecycleFold', 'LifecycleFoldAxioms'):
        check_module(files, 'lean455', module)
    for module in ('LifecycleConflicts', 'LifecycleHashEquality', 'LifecycleParameter', 'LifecycleCreationIdentity',
                   'EncodingPrimitives', 'LifecycleIdentityEncoding', 'LifecycleDigestComposition', 'LifecycleProjection',
                   'LifecycleFieldSelection', 'LifecycleCreationOrder', 'CreationProductProof', 'CreationFieldStep',
                   'CreationFieldFold', 'LifecycleCreation', 'LifecycleRemoval', 'LifecycleDecisions'):
        check_module(files, 'lean456', module)
    fold = check_roots(files, 'lean455', 'lifecycle-fold', 'LifecycleFoldAxioms', 'ReplayLifecycleFold', FOLD_ROOTS)
    decisions = check_roots(files, 'lean456', 'lifecycle-decisions', 'LifecycleDecisions', 'ReplayLifecycleDecisions', DECISION_ROOTS)
    for name, clause, wrong in (
        ('WrongLifecycleCreationOrder', b'creates := state.creates ++ [effect]', b'creates := [effect] ++ state.creates'),
        ('WrongLifecycleRemovalOrder', b'removes := state.removes ++ [effect]', b'removes := [effect] ++ state.removes'),
        ('WrongLifecycleRefusal', b'none => { state with accepted := false, errors }', b'none => { state with errors }'),
        ('WrongLifecycleDiagnostics', b'final = { ctx with errs := expected.errors }', b'final = ctx'),
    ):
        check_mutation(files, 'lean455', name, 'LifecycleFold', clause, wrong)
    for name, module, clause, wrong in (
        ('WrongParameterDirection', 'LifecycleParameter', b'scope.find? (fun p => decide (p.name = label))',
         b'scope.reverse.find? (fun p => decide (p.name = label))'),
        ('WrongConflictDisjunction', 'LifecycleHashEquality', b'decide (item.entity = entity) &&',
         b'decide (item.entity = entity) ||'),
        ('WrongRemovalDomain', 'LifecycleRemoval', b'toStr "behavior.effect.remove.v1"',
         b'toStr "behavior.effect.create.v1"'),
        ('WrongCreationSeparator', 'LifecycleCreation', b')).val ++ [0#u8] ++', b')).val ++ [] ++'),
    ):
        check_mutation(files, 'lean456', name, module, clause, wrong)
    return {'actual_source_tree': tree, 'fold': fold, 'decisions': decisions, 'negative_controls': 10,
            'native_core_suite': check_native_full(files, tree)}


if __name__ == '__main__':
    print(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent))
