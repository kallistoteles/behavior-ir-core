"""Verify the exact Rust command and reference projections and the joined admission translation."""

import hashlib
import io
import json
from pathlib import Path
import re
import tarfile


ROOT = Path(__file__).resolve().parent
PRIOR = "2f0b8a9ae9a39755504947fe7353bb3a897a1d1e"
COMMANDS = "89e781032e327c398e709efacf4ba944b164a5ad"
MEMBERSHIP = "f646996202fba15a451e0096356b3363f5747e93"

def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def members():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.command-keys-and-joined-admission662.v1"
    parts = []
    for row in index["parts"]:
        assert re.fullmatch(r"stage662\.tar\.xz\.part\d\d", row["name"])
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


def verify_translation(raw, group, scope_name, result_name, out, base_name, tree, roots, opaque, proofs, replay):
    direct = 'Direct' + base_name
    scope = json.loads(raw(scope_name))
    result = json.loads(raw(result_name))
    subject = json.loads(raw('subject.json'))
    acquire = json.loads(raw(base_name + '-receipt.json'))
    emit = json.loads(raw(direct + '-receipt.json'))
    ir_bytes = raw(base_name + '.llbc')
    assert scope['trial'] == result['trial'] == subject and subject['tree'] == tree
    assert acquire['input_tree'] == tree and acquire['exit'] == result['exit'] == emit['exit'] == 0
    assert acquire['intermediate'] == result['ir'] == binding(ir_bytes)
    ir = json.loads(ir_bytes)
    options = ir['translated']['options']
    assert not ir['has_errors'] and scope['start_from'] == options['start_from'] == roots
    assert scope['opaque'] == options['opaque'] == opaque
    assert not any(options[name] for name in ('no_typecheck', 'no_normalize', 'skip_borrowck'))
    for path, expected in scope['exact_sources'].items():
        source = raw('source/' + path)
        assert expected == {'blob': blob(source), 'binding': binding(source)}
        [entry] = [row for row in ir['translated']['files'] if row and row['crate_name'] == 'behavior_core'
                   and row['name'].get('Local') == path]
        assert entry['contents'].encode() == source
    for product, expected in result['products'].items():
        assert expected == binding(raw(out + '/' + product))

    def compile_receipt(label, source):
        log = f'lean/logs/{label}'
        receipt = json.loads(raw(log + '.json'))
        assert receipt['exit'] == 0 and receipt['source'] == binding(source)
        assert receipt['log'] == binding(raw(log + '.log'))

    for name in ('TypesExternal', 'Types', 'FunsExternal', 'Funs'):
        template = name + ('_Template' if name.endswith('External') else '') + '.lean'
        lean = raw(f'lean/project/{direct}/{name}.lean')
        generated = raw(out + '/' + template)
        assert lean == (model_types(generated) if name == 'TypesExternal' and group == 'commands' else generated)
        compile_receipt(('command-keys-' if group == 'commands' else direct + '-') + name, lean)
    for label, name in proofs:
        compile_receipt(label, raw(f'lean/project/{name}.lean'))
    axioms = json.loads(raw('lean/axioms.json'))
    closure = set(json.loads(raw('lean/kernel-axioms.json'))['closure'])
    allowed = {'Classical.choice', 'Quot.sound', 'propext'}
    for name in ('TypesExternal', 'FunsExternal'):
        allowed.update(re.findall(r'^axiom\s+([\w.]+)', raw(f'lean/project/{direct}/{name}.lean').decode(), re.M))
    assert 'sorryAx' not in closure and closure <= allowed
    assert set().union(*(set(row) for row in axioms.values())) <= closure
    for label, status, marker in replay:
        log = raw(f'lean/logs/{label}.log')
        receipt = json.loads(raw(f'lean/logs/{label}.json'))
        assert receipt['exit'] == status and receipt['log'] == binding(log) and marker.encode() in log
    assert len(axioms) == 2
    return subject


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


def check_membership(raw, corpus, constraint_model):
    report = json.loads(raw('result.json'))
    assert report['corpus'] == binding(corpus) and report['old_oracle'] == binding(constraint_model)
    observed = raw('after.jsonl')
    assert raw('before.jsonl') == observed and report['expected'] == binding(raw('expected.json'))
    assert report['runs']['before']['tree'] == COMMANDS and report['runs']['after']['tree'] == MEMBERSHIP
    assert report['runs']['before']['executable'] != report['runs']['after']['executable']
    assert all(row['run']['exit'] == row['link']['exit'] == 0 and row['run']['log'] == binding(observed)
               for row in report['runs'].values())
    counts = {'modules': 0, 'constraints': 0, 'probes': 0}
    for case, constraints, recorded, actual in zip(json.loads(corpus), json.loads(constraint_model),
            json.loads(raw('expected.json')), map(json.loads, observed.splitlines()), strict=True):
        rows = []
        for entity in sorted(json.loads(case['text'])['entities'], key=lambda row: row['name']):
            fields = ['id'] + [field['name'] for field in entity['fields']]
            refs = []
            for field in entity['fields']:
                ty = field['type']
                leaf = ty['of'] if ty['t'] == 'option' else ty
                if leaf['t'] == 'ref':
                    refs.append([field['name'], leaf['entity']])
            keys = {ref[0] for ref in refs}
            probes = [[name, name in keys] for name in fields + ['', 'Z', 'å', 'z\0']]
            rows.append({'entity': entity['name'], 'fields': fields, 'ordered': refs, 'probes': probes})
            counts['probes'] += len(probes)
        assert actual == recorded == {**constraints, 'membership': rows} and constraints['case'] == case['case']
        counts['modules'] += 1
        counts['constraints'] += len(actual['constraints'])
    assert counts == report['totals'] == {'modules': 32, 'constraints': 64, 'probes': 640}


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
    direct = 'DirectAssemblyReferenceMembership662'
    mount = json.loads(asm('lean/assembly-mount.json'))
    for name in ('TypesExternal', 'Types', 'FunsExternal', 'Funs'):
        artifact = name + ('_Template' if name.endswith('External') else '') + '.lean'
        raw = asm('generated-with-format/' + artifact)
        mounted = asm(f'lean/project/{direct}/{name}.lean')
        assert mount[name] == {'original': binding(raw), 'mounted': binding(mounted)}
        label = 'assembly-mounted-' + name + ('-qualified' if name == 'Funs' else '')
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


def exact_rebound_proofs(assembly, commands, membership, previous, graph):
    modules = {
        'PublicAdmissionComposition': ('DirectJoinedGraph634', graph['proof/project/PublicAdmissionComposition.lean']),
        'JoinedReferenceMembership': ('DirectReferenceMembership662', binding(membership('lean/project/ReferenceMembership.lean'))),
        'JoinedCanonicalCommandKeys': ('DirectCanonicalCommandKeys661', binding(commands('lean/project/CanonicalCommandKeys.lean'))),
        'JoinedDeclarationLocations': ('DirectDeclarationLocations660', previous['locations/lean/project/DeclarationLocations.lean']),
    }
    for name in (*modules, 'JoinedAdmissionChecks'):
        raw = assembly(f'lean/project/{name}.lean')
        receipt = json.loads(assembly(f'lean/logs/{name}.json'))
        assert receipt['exit'] == 0 and receipt['source'] == binding(raw)
        assert receipt['log'] == binding(assembly(f'lean/logs/{name}.log'))
        if name in modules:
            package, original = modules[name]
            current_import = b'public import DirectAssemblyReferenceMembership662.Funs\n'
            assert raw.count(current_import) == 1
            assert original == binding(raw.replace(current_import, f'public import {package}.Funs\n'.encode()))
    assert graph['proof/project/WireLoopMonotonicity.lean'] == binding(assembly('lean/project/WireLoopMonotonicity.lean'))
    roots = json.loads(assembly('lean/joined-axioms.json'))
    allowed = {'Classical.choice', 'Quot.sound', 'propext'}
    for name in ('TypesExternal', 'FunsExternal'):
        raw = assembly(f'lean/project/DirectAssemblyReferenceMembership662/{name}.lean').decode()
        allowed.update(re.findall(r'^axiom\s+([\w.]+)', raw, re.M))
    closure = set(json.loads(assembly('lean/joined-kernel-axioms.json'))['closure'])
    assert set(roots) == {'PublicAdmissionComposition.exact', 'PublicAdmissionComposition.profileRefusal',
                          'ReferenceMembership.exactReferenceMembership', 'CanonicalCommandKeys.exactCanonicalEmissions',
                          'DeclarationLocations.exactDeclarationLocations'}
    assert set().union(*(set(row) for row in roots.values())) <= closure <= allowed and 'sorryAx' not in closure
    for label, status, marker in (
        ('joined-admission-kernel', 0, 'Fresh default kernel accepted 5 roots'),
        ('joined-admission-invalid-proof', 1, "declaration type mismatch, 'PublicAdmissionComposition.exact'"),
    ):
        log = assembly(f'lean/logs/{label}.log')
        receipt = json.loads(assembly(f'lean/logs/{label}.json'))
        assert receipt['exit'] == status and receipt['log'] == binding(log) and marker.encode() in log


def main():
    files = members()
    previous_index = files['previous/archive-index.json']
    assert blob(previous_index) == '7c40967cd0eb8bc4179372110044ec6750c2b724'
    prior = json.loads(previous_index)['files']
    for path, old in (
        ('native.json', 'native/results.json'), ('typed.json', 'directed-typed-module/result.json'),
        ('typed-reports.json', 'directed-typed-module/reports.json'),
        ('action-inputs.json', 'directed-action-identity/inputs.json'),
        ('action-before.jsonl', 'directed-action-identity/before.jsonl'),
    ):
        assert binding(files['previous/' + path]) == prior['locations/' + old]
    oracle_index = files['oracle/archive-index.json']
    assert blob(oracle_index) == '9622a6d027b7ee94c2198412561a17fce6b826e5'
    oracle = json.loads(oracle_index)['files']
    for item in ('corpus.json', 'expected.json'):
        assert binding(files['oracle/' + item]) == oracle['references/reference-observations/' + item]
    commands = lambda path: files['commands/' + path]
    membership = lambda path: files['membership/' + path]
    assembly = lambda path: files['assembly/' + path]
    command_subject = verify_translation(
        commands, 'commands', 'scope.json', 'result.json', 'generated', 'CanonicalCommandKeys661', COMMANDS,
        ['crate::commands::canonical_emissions'], ['crate::commands::canonical_keys'],
        [('canonical-command-keys-full-5', 'CanonicalCommandKeys'), ('CanonicalCommandKeyChecks', 'CanonicalCommandKeyChecks')],
        [('canonical-command-keys-kernel', 0, 'Fresh default kernel accepted 2 roots'),
         ('canonical-command-keys-invalid-proof', 1, "declaration type mismatch, 'CanonicalCommandKeys.exactCanonicalEmissions'")],
    )
    member_subject = verify_translation(
        membership, 'membership', 'scope.json', 'result.json', 'generated', 'ReferenceMembership662', MEMBERSHIP,
        ['crate::semantic::module::_::is_reference'], [],
        [('reference-membership-exact', 'ReferenceMembership'), ('ReferenceMembershipChecks', 'ReferenceMembershipChecks')],
        [('reference-membership-kernel', 0, 'Fresh default kernel accepted 2 roots'),
         ('reference-membership-invalid-proof', 1, "declaration type mismatch, 'ReferenceMembership.exactReferenceMembership'")],
    )
    prior_native = json.loads(files['previous/native.json'])
    assert prior_native['subject']['tree'] == PRIOR
    native(commands, command_subject, prior_native)
    native(membership, member_subject, json.loads(commands('native/results.json')))
    log = commands('native/canonical-command-unit-tests.log')
    unit = json.loads(commands('native/canonical-command-unit-tests.json'))
    assert unit['exit'] == 0 and unit['log'] == binding(log) and b'4 passed; 0 failed' in log
    assert b'a_collision_between_different_semantic_bytes_is_refused_not_deduplicated ... ok' in log
    typed = json.loads(files['previous/typed.json'])
    for raw, subject in ((commands, command_subject), (membership, member_subject)):
        products(raw, subject['tree'], typed, files['previous/typed-reports.json'],
                 files['previous/action-inputs.json'], files['previous/action-before.jsonl'])
    check_membership(lambda path: membership('directed-reference-membership/' + path),
                     files['oracle/corpus.json'], files['oracle/expected.json'])
    check_wide(commands, None, command_subject, 'AssemblyCanonicalCommandKeys661', 2, b"item 'any'")
    check_wide(membership, assembly, member_subject, 'AssemblyReferenceMembership662', 0)
    mounted_assembly(assembly)
    graph_index = files['graph/archive-index.json']
    assert blob(graph_index) == '5591efacc5e46dd2f1d3841bc6ad4c6fa8c7fa3b'
    exact_rebound_proofs(assembly, commands, membership, prior, json.loads(graph_index)['files'])
    quality = json.loads(files['quality-first/receipts/canonical.json'])
    quality_first = json.loads(files['quality-first/subject.json'])
    quality_formatted = json.loads(files['quality-formatted/subject.json'])
    assert quality['status'] == 'finished' and quality['exit'] == 1
    assert quality_first == member_subject
    assert b'gates: FAILED cargo fmt' in files['quality-first/receipts/canonical.log']
    assert quality_formatted['tree'] == 'f991097c41674442399c5141b2b660d536ddb47b'
    patch = files['quality-formatted/source.patch']
    assert len(re.findall(rb'^diff --git ', patch, re.M)) == 1
    assert patch.startswith(b'diff --git a/crates/behavior-core/src/admit/typecheck.rs ')
    assert len(re.findall(rb'^@@ ', patch, re.M)) == 3
    print('Verified four scoped roots and five joined roots, 640 reference probes and the compiled joined admission extraction.')


if __name__ == '__main__':
    main()
