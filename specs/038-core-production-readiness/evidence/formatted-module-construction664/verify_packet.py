"""Verify exact formatted Rust extraction and module construction proof receipts."""

import hashlib
import io
import json
from pathlib import Path
import re
import tarfile


ROOT = Path(__file__).resolve().parent
PRIOR = 'f646996202fba15a451e0096356b3363f5747e93'
CURRENT = 'f991097c41674442399c5141b2b660d536ddb47b'
OLD_DIRECT = 'DirectAssemblyReferenceMembership662'
DIRECT = 'DirectAssemblyFormattedAdmission664'
PROOFS = ('JoinedDeclarationLocations', 'JoinedReferenceMembership', 'JoinedCanonicalCommandKeys',
          'PublicAdmissionComposition', 'ModuleIdentityTable', 'ModuleConstruction', 'ConstructionAdmission',
          'FormattedAdmissionChecks')

def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def members():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.formatted-module-construction664.v1"
    parts = []
    for row in index["parts"]:
        assert re.fullmatch(r"stage664\.tar\.xz\.part\d\d", row["name"])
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


def model_types(raw, serde_map=False):
    models = (
        (b'axiom alloc.collections.btree.map.BTreeMap (K : Type _) (V : Type _) (A :\n  Type _) : Type',
         b'structure alloc.collections.btree.map.BTreeMap (K : Type u) (V : Type v) (A : Type w) where\n'
         b'  entries : List (K \xc3\x97 V)'),
        (b'axiom serde_json.map.Map (K : Type _) (V : Type _) : Type',
         b'structure serde_json.map.Map (K : Type u) (V : Type v) where\n'
         b'  entries : List (K \xc3\x97 V)'),
    )
    for abstract, concrete in (models if serde_map else models[:1]):
        assert raw.count(abstract) == 1
        raw = raw.replace(abstract, concrete)
    return raw


def native(raw, subject, predecessor):
    results = json.loads(raw('native/results.json'))
    assert results['subject'] == subject and results['predecessor'] == predecessor['subject']
    assert results['build']['exit'] == results['clippy']['exit'] == results['command_tests']['exit'] == 0
    assert results['clippy']['log'] == binding(raw('native/locked-clippy.log'))
    log = raw('native/command-contract-tests.log')
    assert results['command_tests']['log'] == binding(log)
    assert results['command_passed'] == sum(map(int, re.findall(rb'test result: ok\. (\d+) passed; 0 failed; 0 ignored;', log))) == 41
    for group in ('records', 'cases'):
        assert results[group].keys() == predecessor[group].keys()
        for label, row in results[group].items():
            previous = predecessor[group][label]
            assert row['run']['exit'] == 0 and row['run']['log'] == previous['run']['log']
            if group == 'records':
                assert row['executable'] != previous['executable']
            else:
                assert row['inputs'] == previous['inputs'] and row['cases'] == previous['cases']
    assert sum(row['cases'] for row in results['cases'].values()) == 1787


def products(raw, tree, typed, reports, prior_inputs, prior_action):
    now = json.loads(raw('directed-typed-module/result.json'))
    assert now['original'] == typed['original'] and now['modules'] == typed['modules'] == 35
    assert now['items'] == typed['items'] == 474 and now['item_kinds'] == typed['item_kinds']
    assert now['projection'] == binding(reports) and raw('directed-typed-module/reports.json') == reports
    assert now['runs']['after']['tree'] == tree
    assert all(row['output'] == typed['original']['output'] for row in now['runs'].values())
    assert now['runs']['before']['executable'] != now['runs']['after']['executable']
    folder = 'directed-action-identity/'
    observation = json.loads(raw(folder + 'result.json'))
    assert observation['inputs'] == binding(prior_inputs) and raw(folder + 'inputs.json') == prior_inputs
    assert observation['cases'] == len(prior_action.splitlines()) == 18
    assert observation['runs']['after']['tree'] == tree
    for label, row in observation['runs'].items():
        assert raw(folder + label + '.jsonl') == prior_action and row['output'] == binding(prior_action)
    assert observation['runs']['before']['executable'] != observation['runs']['after']['executable']


def check_wide(raw, asm, subject, name, result_exit, previous_gap=None):
    result = json.loads(raw('result-with-format.json'))
    scope = json.loads(raw('scope-with-format.json'))
    acquire = json.loads(raw(f'{name}-receipt.json'))
    emit = json.loads(raw(f'Direct{name}-receipt.json'))
    assert scope['trial'] == result['trial'] == subject
    assert acquire['input_tree'] == subject['tree'] and acquire['exit'] == 0
    assert acquire['intermediate'] == result['ir'] and result['exit'] == emit['exit'] == result_exit
    for stream in ('stdout', 'stderr'):
        assert emit[stream] == binding(raw(f'Direct{name}.{stream}'))
    assert {'crate::admit::admit_wire', 'crate::admit::typecheck::build_module'} <= set(scope['start_from'])
    assert {'crate::admit::typecheck::check_representability', 'crate::admit::typecheck::declared_reads'} <= set(scope['opaque'])
    assert result['products'] or previous_gap
    if previous_gap:
        assert previous_gap in raw(f'Direct{name}.stdout') and not result['products']
        return
    ir = raw(name + '.llbc')
    assert result['ir'] == binding(ir)
    translated = json.loads(ir)
    assert not translated['has_errors']
    options = translated['translated']['options']
    assert options['start_from'] == scope['start_from'] and options['opaque'] == scope['opaque']
    assert not any(options[name] for name in ('no_typecheck', 'no_normalize', 'skip_borrowck'))
    for path, receipt in scope['exact_sources'].items():
        source = asm('source/' + path)
        assert receipt == {'blob': blob(source), 'binding': binding(source)}
        [entry] = [row for row in translated['translated']['files'] if row and row['crate_name'] == 'behavior_core'
                   and row['name'].get('Local') == path]
        assert entry['contents'].encode() == source
    for path, expected in result['products'].items():
        assert expected == binding(asm('generated-with-format/' + path))


def mounted_assembly(asm):
    direct = DIRECT
    mount = json.loads(asm('lean/assembly-mount.json'))
    for name in ('TypesExternal', 'Types', 'FunsExternal', 'Funs'):
        artifact = name + ('_Template' if name.endswith('External') else '') + '.lean'
        raw = asm('generated-with-format/' + artifact)
        mounted = asm(f'lean/project/{direct}/{name}.lean')
        assert mount[name] == {'original': binding(raw), 'mounted': binding(mounted)}
        label = 'assembly-mounted-' + name + '-final'
        receipt = json.loads(asm(f'lean/logs/{label}.json'))
        assert receipt['exit'] == 0 and receipt['source'] == binding(mounted)
        assert receipt['log'] == binding(asm(f'lean/logs/{label}.log'))
        if name == 'TypesExternal':
            assert mounted == model_types(raw, serde_map=True)
        elif name == 'Funs':
            text = mounted.decode()
            assert text.count('public import WireLoopMonotonicity\n') == 1
            assert text.count('← behavior_core.commands.canonical_emissions commands') == 1
            assert text.count('Aeneas.Std.Result.ok') == mount['transformations']['qualified_constructors']
            assert text.count('let ⟨ _, _, _, ') == 3
            # Reverse the mechanical surface repairs to check the original emitted bodies exactly.
            text = text.replace('public import WireLoopMonotonicity\n', '')
            text = text.replace('← behavior_core.commands.canonical_emissions commands', '← commands.canonical_emissions commands')
            text = text.replace('behavior_core.commands.CommandEmission', 'commands.CommandEmission')
            text = text.replace('Aeneas.Std.Result.ok', 'ok').replace('let ⟨ _, _, _, ', 'let ⟨ (), (), (), ')
            text = text.replace('" → "', r'" \226\134\146 "')
            assert text.encode() == raw
        else:
            assert mounted == raw
    law = asm('lean/project/WireLoopMonotonicity.lean')
    record = json.loads(asm('lean/logs/assembly-loop-monotonicity.json'))
    assert mount['monotonicity'] == record['source'] == binding(law) and record['exit'] == 0
    assert record['log'] == binding(asm('lean/logs/assembly-loop-monotonicity.log'))


def check_formatting(new, old):
    pairs = (
        (b'WItem, WLifecycle, WModule, WRead,\n    WReadBody,', b'WItem, WLifecycle, WModule,\n    WRead, WReadBody,'),
        (b'    true\n}\n\n\nfn ordered_derived_items(', b'    true\n}\n\nfn ordered_derived_items('),
        (b'let count = item.fields.len().saturating_sub(1).min(item.field_locs.len());',
         b'let count = item\n        .fields\n        .len()\n        .saturating_sub(1)\n        .min(item.field_locs.len());'),
    )
    for before, after in pairs:
        assert old.count(before) == 1
        old = old.replace(before, after)
    assert new == old


def same_definitions(current, previous, verified):
    old = json.loads(previous('result-with-format.json'))
    new = json.loads(current('result-with-format.json'))
    old_scope = json.loads(previous('scope-with-format.json'))
    new_scope = json.loads(current('scope-with-format.json'))
    assert old['trial'] == old_scope['trial'] == verified['before']
    assert new['trial'] == new_scope['trial'] == verified['after']
    assert old['trial']['tree'] == PRIOR and new['trial']['tree'] == CURRENT
    for key in ('compilers', 'translator', 'start_from', 'opaque'):
        assert old_scope[key] == new_scope[key]
    path = 'crates/behavior-core/src/admit/typecheck.rs'
    assert {'blob': blob(previous('source/' + path)), 'binding': binding(previous('source/' + path))} == old_scope['exact_sources'][path]
    assert old_scope['exact_sources'].keys() == new_scope['exact_sources'].keys()
    modified = [key for key, value in old_scope['exact_sources'].items() if new_scope['exact_sources'][key] != value]
    assert modified == verified['modified_sources'] == [path]
    check_formatting(current('source/' + path), previous('source/' + path))
    spans = re.compile(rb"(?m)^([ \t]*Source: 'crates/behavior-core/src/admit/typecheck\.rs', lines )\d+:\d+-\d+:\d+")
    for artifact in ('Types.lean', 'Funs.lean', 'TypesExternal_Template.lean', 'FunsExternal_Template.lean'):
        before = previous('generated-with-format/' + artifact)
        after = current('generated-with-format/' + artifact)
        want = verified['products'][artifact]
        assert binding(before) == old['products'][artifact] == want['before']
        assert binding(after) == new['products'][artifact] == want['after']
        left, left_count = spans.subn(rb'\g<1><source coordinates>', before.replace(OLD_DIRECT.encode(), b'DirectJoinedAdmission'))
        right, right_count = spans.subn(rb'\g<1><source coordinates>', after.replace(DIRECT.encode(), b'DirectJoinedAdmission'))
        assert left_count == right_count == want['source_spans']
        assert left == right and binding(right) == want['normalized']


def replay(current, ranked):
    for name in PROOFS:
        source = current(f'lean/project/{name}.lean')
        receipt = json.loads(current(f'lean/logs/{name}.json'))
        assert receipt['exit'] == 0 and receipt['source'] == binding(source)
        assert receipt['log'] == binding(current(f'lean/logs/{name}.log'))
        if name in PROOFS[:4]:
            previous = source.replace(DIRECT.encode(), OLD_DIRECT.encode())
            assert binding(previous) == ranked[f'assembly/lean/project/{name}.lean']
    allowed = {'Classical.choice', 'Quot.sound', 'propext'}
    for name in ('TypesExternal', 'FunsExternal'):
        raw = current(f'lean/project/{DIRECT}/{name}.lean').decode()
        allowed.update(re.findall(r'^axiom\s+([\w.]+)', raw, re.M))
    roots = json.loads(current('lean/formatted-axioms.json'))
    closure = set(json.loads(current('lean/formatted-kernel-axioms.json'))['closure'])
    assert set(roots) == {'PublicAdmissionComposition.exact', 'PublicAdmissionComposition.profileRefusal',
        'ReferenceMembership.exactReferenceMembership', 'CanonicalCommandKeys.exactCanonicalEmissions',
        'DeclarationLocations.exactDeclarationLocations', 'ModuleConstruction.exactBuild',
        'ModuleConstruction.refusesBeforeIdentity', 'ConstructionAdmission.exactAdmission',
        *(f'ModuleIdentityTable.exact{suffix}' for suffix in ('Entries', 'EnumNames', 'NominalNames', 'EntityNames',
            'DerivedNames', 'InvariantNames', 'GlobalInvariantNames', 'ConstraintNames', 'ActionNames',
            'ReadNames', 'CommandNames'))}
    assert set().union(*(set(row) for row in roots.values())) <= closure <= allowed and 'sorryAx' not in closure
    for label, status, marker in (
        ('formatted-admission-kernel', 0, 'Fresh default kernel accepted 19 roots'),
        ('formatted-admission-invalid-proof', 1, "declaration type mismatch, 'ConstructionAdmission.exactAdmission'"),
    ):
        log = current(f'lean/logs/{label}.log')
        receipt = json.loads(current(f'lean/logs/{label}.json'))
        assert receipt['exit'] == status and receipt['log'] == binding(log) and marker.encode() in log


def main():
    files = members()
    current = lambda path: files['current/' + path]
    previous = lambda path: files['previous/' + path]
    archived = previous('archive-index.json')
    assert blob(archived) == '7b3c9cd0c7922c0fd556eb56d4165cd0c1267ff3'
    ranked = json.loads(archived)['files']
    for path in ('subject.json', 'scope-with-format.json', 'result-with-format.json', 'native/results.json',
                 'directed-typed-module/result.json', 'directed-typed-module/reports.json',
                 'directed-action-identity/inputs.json', 'directed-action-identity/before.jsonl'):
        assert binding(previous(path)) == ranked['membership/' + path]
    assert binding(previous('source/crates/behavior-core/src/admit/typecheck.rs')) == ranked['assembly/source/crates/behavior-core/src/admit/typecheck.rs']
    for name in ('Types.lean', 'Funs.lean', 'TypesExternal_Template.lean', 'FunsExternal_Template.lean'):
        path = 'generated-with-format/' + name
        assert binding(previous(path)) == ranked['assembly/' + path]
    subject = json.loads(current('subject.json'))
    assert subject == json.loads(files['qualification/subject.json']) and subject['tree'] == CURRENT
    assert json.loads(files['qualification/profile.json'])['candidate_tree'] == CURRENT
    profile = json.loads(files['qualification/resident/profile.json'])
    assert profile['runtime_tree'] == CURRENT and profile['candidate'] == subject['commit'] and profile['targets_ns'] == {'p95': 65000000}
    freeze = json.loads(files['qualification/resident/qualify191/freeze.json'])
    assert all(freeze['cells'][cell]['config'][3] == 128 for cell, _ in profile['schedule'] if cell != 'smoke')
    patch = files['qualification/source.patch']
    assert patch.startswith(b'diff --git a/crates/behavior-core/src/admit/typecheck.rs ')
    assert len(re.findall(rb'^diff --git ', patch, re.M)) == 1 and len(re.findall(rb'^@@ ', patch, re.M)) == 3
    same_definitions(current, previous, json.loads(current('definition-equivalence.json')))
    check_wide(current, current, subject, 'AssemblyFormattedAdmission664', 0)
    mounted_assembly(current)
    replay(current, ranked)
    native(current, subject, json.loads(previous('native/results.json')))
    products(current, CURRENT, json.loads(previous('directed-typed-module/result.json')),
             previous('directed-typed-module/reports.json'), previous('directed-action-identity/inputs.json'),
             previous('directed-action-identity/before.jsonl'))
    print('Verified exact formatted Rust extraction, 19 kernel roots and the frozen native products.')


if __name__ == '__main__':
    main()
