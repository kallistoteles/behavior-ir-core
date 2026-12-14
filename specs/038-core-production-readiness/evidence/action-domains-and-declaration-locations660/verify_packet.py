"""Verify the Rust action encoding and declaration location evidence."""

import hashlib
import io
import json
from pathlib import Path
import re
import tarfile


ROOT = Path(__file__).resolve().parent
PRIOR = "ebbaa4770c46831314d452f4849a50912bd83114"
ENCODING = "7d2b3fa7ac3e7def498e31e6e437cb86307aea08"
METADATA = "ef8bb5047b47973ad2fa8a4132b6cd2492569cb7"
LOCATIONS = "2f0b8a9ae9a39755504947fe7353bb3a897a1d1e"

def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def members():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.action-domains-and-declaration-locations660.v1"
    parts = []
    for row in index["parts"]:
        assert re.fullmatch(r"stage660\.tar\.xz\.part\d\d", row["name"])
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


def location_types(raw):
    for abstract, concrete in (
        (b'axiom alloc.collections.btree.map.BTreeMap (K : Type _) (V : Type _) (A :\n  Type _) : Type',
         b'structure alloc.collections.btree.map.BTreeMap (K : Type u) (V : Type v) (A : Type w) where\n'
         b'  entries : List (K \xc3\x97 V)'),
        (b'axiom serde_json.map.Map (K : Type _) (V : Type _) : Type',
         b'structure serde_json.map.Map (K : Type u) (V : Type v) where\n'
         b'  entries : List (K \xc3\x97 V)'),
    ):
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
        assert lean == (location_types(generated) if name == 'TypesExternal' and group == 'locations' else generated)
        compile_receipt(f'{direct}-{name}', lean)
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
    assert len(axioms) == (6 if group == 'encoding' else 4)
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


def location_products(raw, corpus):
    folder = 'directed-declaration-locations/'
    receipt = json.loads(raw(folder + 'result.json'))
    before = raw(folder + 'before.jsonl')
    after = raw(folder + 'after.jsonl')
    assert before == after and receipt['inputs'] == binding(corpus)
    assert receipt['runs']['before']['tree'] == PRIOR and receipt['runs']['after']['tree'] == LOCATIONS
    assert receipt['runs']['before']['executable'] != receipt['runs']['after']['executable']
    assert all(row['compile']['exit'] == row['run']['exit'] == 0 and row['run']['log'] == binding(after)
               for row in receipt['runs'].values())
    totals = {'enums': 0, 'nominals': 0}
    for case, line in zip(json.loads(corpus), after.splitlines(), strict=True):
        observed = json.loads(line)
        assert observed['path'] == case['path']
        document = json.loads(case['text'])
        for group in totals:
            projected = [{'name': item['name'], 'loc': item['loc']} for item in document.get(group, ())]
            assert observed[group] == sorted(projected, key=lambda row: row['name'].encode('utf-8'))
            totals[group] += len(projected)
    assert totals == receipt['located'] == {'enums': 54, 'nominals': 27}
    assert receipt['cases'] == len(after.splitlines()) == 35


def main():
    data = members()
    framing_index = data['framing/archive-index.json']
    assert blob(framing_index) == 'a9e0e34a17cc61cf893c4ebb9a59dac489af7118'
    framing = data['framing/Funs.lean']
    assert binding(framing) == json.loads(framing_index)['files']['framing/generated/Funs.lean']
    prior_index = data['previous/archive-index.json']
    assert blob(prior_index) == '1b2a0fd17e5fbb4b8f0b5126bd6dd7948f025b4b'
    prior = json.loads(prior_index)['files']
    for path, old in (
        ('native.json', 'native/results.json'),
        ('typed.json', 'directed-typed-module/result.json'),
        ('typed-reports.json', 'directed-typed-module/reports.json'),
        ('action-inputs.json', 'directed-action-identity/inputs.json'),
        ('action-before.jsonl', 'directed-action-identity/before.jsonl'),
    ):
        assert binding(data['previous/' + path]) == prior['actions/' + old]
    predecessor = json.loads(data['previous/native.json'])
    metadata = json.loads(data['metadata/native.json'])
    assert metadata['subject']['tree'] == METADATA and metadata['predecessor']['tree'] == ENCODING
    assert predecessor['subject']['tree'] == PRIOR
    typed = json.loads(data['previous/typed.json'])
    encoding = lambda path: data['encoding/' + path]
    locations = lambda path: data['locations/' + path]
    source_encoding = verify_translation(
        encoding, 'encoding', 'scope-encoding.json', 'result-encoding.json', 'generated-encoding',
        'ActionDomainEncoding658', ENCODING, ['crate::admit::hash::action', 'crate::admit::hash::action_v2'],
        ['crate::admit::hash::sha256_chunks', 'crate::admit::hash::_::ty'],
        [('action-domains-compositional', 'ActionDomains'), ('legacy-action-slice-encoding', 'ActionReferenceBytes'),
         ('ActionDomainEncodingChecks', 'ActionDomainEncodingChecks')],
        [('action-domain-kernel', 0, 'Fresh default kernel accepted 6 roots'),
         ('action-domain-invalid-proof', 1, "declaration type mismatch, 'ActionReferenceBytes.exactLegacyActionWithSlices'")],
    )
    source_locations = verify_translation(
        locations, 'locations', 'scope.json', 'result.json', 'generated', 'DeclarationLocations660', LOCATIONS,
        ['crate::admit::typecheck::declaration_locations'], [],
        [('declaration-locations-2', 'DeclarationLocations'), ('DeclarationLocationChecks', 'DeclarationLocationChecks')],
        [('declaration-locations-kernel', 0, 'Fresh default kernel accepted 4 roots'),
         ('declaration-locations-invalid-proof', 1, "declaration type mismatch, 'DeclarationLocations.exactDeclarationLocations'")],
    )
    definitions = encoding('generated-encoding/Funs.lean')
    matches = json.loads(encoding('action-framing-body-bindings.json'))
    assert matches.keys() == {'admit.hash.Enc.finish', 'admit.hash.Enc.href', 'admit.hash.CheckedEnc.count',
                              'admit.hash.CheckedEnc.str', 'admit.hash.CheckedEnc.href', 'admit.hash.CheckedEnc.finish'}
    for name, expected in matches.items():
        for text in (definitions, framing):
            start = re.search(rb'^def ' + re.escape(name.encode()) + rb'(?=\s)', text, re.M).start()
            body = text[start:text.index(b'/-- ', start)]
            assert {'equal': True, **binding(body)} == expected
    assert b'def admit.typecheck.declaration_locations\n' in locations('generated/Funs.lean')
    wide = json.loads(locations('result-with-format.json'))
    wide_scope = json.loads(locations('scope-with-format.json'))
    acquired = json.loads(locations('AssemblyDeclarationLocations660-receipt.json'))
    emit = json.loads(locations('DirectAssemblyDeclarationLocations660-receipt.json'))
    assert wide['trial'] == wide_scope['trial'] == source_locations and wide['products'] == {}
    assert acquired['input_tree'] == LOCATIONS and acquired['exit'] == 0
    assert acquired['intermediate'] == wide['ir'] and wide['exit'] == emit['exit'] == 2
    for stream, marker in (('stdout', b"item 'collect'"), ('stderr', b'143/143')):
        log = locations('DirectAssemblyDeclarationLocations660.' + stream)
        assert emit[stream] == binding(log) and marker in log
    native(encoding, source_encoding, predecessor)
    native(locations, source_locations, metadata)
    for raw, subject in ((encoding, source_encoding), (locations, source_locations)):
        products(raw, subject['tree'], typed, data['previous/typed-reports.json'],
                 data['previous/action-inputs.json'], data['previous/action-before.jsonl'])
    corpus = data['oracle/typed-module-corpus.json']
    assert typed['original']['corpus'] == binding(corpus)
    location_products(locations, corpus)
    print('Verified two exact Rust scopes, ten Lean replay roots and native controls, including 81 public source locations.')


if __name__ == '__main__':
    main()
