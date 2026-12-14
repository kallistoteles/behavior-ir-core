"""Verify the archived JSON shape route trial, replay proof and independent native observations."""

import hashlib
import io
import json
import re
from pathlib import Path
import tarfile

FORMAT = "core038.archive-shape715.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage715.tar.xz.part{slot:02d}"
        piece = (folder / item["name"]).read_bytes()
        assert 0 < len(piece) <= 90000 and binding(piece) == item["binding"]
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



PACKAGE = 'DirectArchiveShapeRoute715'
OWNER = 'crates/behavior-core/src/commands.rs'
TRIAL = '974bef8119ba2ae547cc7d061d65e739571b9fa1'
BASE = '73cc1aa26b2081c6e20194cec264f67e582bc357'
NEW_ROOTS = {
    'ArchiveShapeModel.orderedMembersClosed',
    'ArchiveShapeModel.primitiveContentIgnored',
    'ArchiveShapeModel.primitivePositionalRefusesExtra',
    'ArchiveShapeModel.indexedTagDependsOnContent',
    'ArchiveShapeModel.successfulObjectKeys',
    'ArchiveShapeModel.boolDescriptorIgnoresAdditionalFields',
    'ArchiveShapeModel.idDescriptorRefusesUnknownField',
    'ArchiveShapeModel.nestedNumericTagResolvesBool',
    'ArchiveShapeRoute.exactError',
    'ArchiveShapeRoute.exactShape',
    'ArchiveShapeRoute.exactDiagnostic',
    'ArchiveShapeRoute.exactTypedView',
    'ArchiveShapeRoute.archiveStopsAtShapeFailure',
    'ArchiveShapeRoute.replayReadsExactShape',
}
WIRE_PROOFS = ('WireLoopMonotonicity', 'NativeWireLengthBound', 'WireTraversalOrder', 'WireTraversalExact')


def git_blob(data):
    return hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()


def verify_source(folder, files):
    def data(name):
        return json.loads(files[name])

    scope = data('capture/scope-with-format.json')
    source = files['trial/source/' + OWNER]
    previous = files['previous/source/' + OWNER]
    delta = data('trial/shape-delta.json')
    changed = delta['changes'][OWNER]
    assert set(delta['changes']) == {OWNER}
    assert [delta['before'][1], delta['trial'][1]] == [BASE, TRIAL]
    assert delta['paths_compared'] == 1683
    assert changed['trial_blob'] == git_blob(source) and changed['previous_blob'] == git_blob(previous)
    assert changed['trial'] == binding(source) and changed['previous'] == binding(previous)
    assert (folder / 'archived-shape-route.patch').read_bytes() == files['trial/archived-shape-route.patch']
    assert delta['patch'] == binding(files['trial/archived-shape-route.patch'])
    assert scope['exact_sources'][OWNER] == {'blob': git_blob(source), 'binding': binding(source)}
    assert scope['trial']['tree'] == TRIAL
    predecessor = data('previous/remote-readback.json')
    assert predecessor['commit'] == '0fd934ae9609657f28f3d011b43d2db9f479118f'
    for directory, label in (('shape-capture', 'DirectArchiveClosedShape715'),
                             ('shape-adapter-capture', 'DirectArchiveSerdeShape715')):
        attempt = 'attempts/' + directory + '/'
        raw_check = data(attempt + 'result-with-format.json')
        assert raw_check['exit'] == 2 and raw_check['trial']['tree'] == BASE
        assert b'SharedStrBytes105.prototype requires actual body' in files[attempt + label + '.stderr']
    result = data('capture/result-with-format.json')
    intermediate = files[f'capture/{PACKAGE}.llbc']
    assert result['exit'] == 0 and result['trial']['tree'] == TRIAL and result['ir'] == binding(intermediate)
    ir = json.loads(intermediate)
    assert not ir['has_errors']
    for path in ('admit/hash.rs', 'record.rs', 'commands.rs', 'facts.rs', 'wire.rs', 'semantic/types.rs'):
        key = 'crates/behavior-core/src/' + path
        [embedded] = [row['contents'].encode() for row in ir['translated']['files'] if row
                      and row['crate_name'] == 'behavior_core' and row['name'].get('Local') == key]
        assert embedded == files['trial/source/' + key]
    mount = data('proof/mount.json')
    for module, pins in mount['modules'].items():
        name = module + ('_Template' if module.endswith('External') else '') + '.lean'
        assert binding(files['capture/generated/' + name]) == pins['raw']
        assert result['products'][name] == pins['raw']
        assert binding(files[f'proof/project/{PACKAGE}/{module}.lean']) == pins['mounted']
    wire = files['trial/source/crates/behavior-core/src/wire.rs']
    assert delta['shared_wire']['wire_source'] == binding(wire)
    compare_wire_definitions(files, delta['shared_wire']['functions'])
    return binding(source)


def compare_wire_definitions(files, expected):
    def definition(program, name):
        pattern = r'^def\s+' + re.escape(name) + r'(?=\s|$)'
        [declaration] = list(re.finditer(pattern, program, re.M))
        return program[declaration.start():].split('\n/-- ', 1)[0].split('\nend', 1)[0].rstrip()

    old = files['precedent/generated/Funs.lean'].decode()
    new = files['capture/generated/Funs.lean'].decode()
    assert len(expected) == 7
    for name, pin in expected.items():
        before, after = definition(old, name), definition(new, name)
        assert before == after and binding(after.encode()) == pin


def predicted_identity(declaration):
    def text_bytes(label):
        body = label.encode('utf-8')
        return len(body).to_bytes(4, 'big') + body

    def type_bytes(descriptor):
        tag = descriptor['t']
        primitive = {'bool': 1, 'int': 2, 'decimal': 3, 'string': 4}
        if tag in primitive:
            return bytes([primitive[tag]])
        if tag == 'option':
            return bytes([16]) + type_bytes(descriptor['of'])
        if tag == 'id':
            return bytes([33]) + text_bytes(descriptor['entity'])
        assert tag in ('enum', 'nominal')
        identity = descriptor['hash']
        assert identity.startswith('sha256:') and len(identity) == 71
        return bytes([32 if tag == 'enum' else 34]) + bytes.fromhex(identity[7:])

    fields = declaration['fields']
    product = b''.join(text_bytes(field['name']) + type_bytes(field['type']) for field in fields)
    preimage = b'behavior.command_declaration.v1\0'
    preimage += text_bytes(declaration['name']) + len(fields).to_bytes(4, 'big') + product
    return 'sha256:' + hashlib.sha256(preimage).hexdigest()


def verify_native(files, source):
    result = json.loads(files['native/result.json'])
    prior = json.loads(files['previous/native-result.json'])
    assert result['source']['tree'] == TRIAL and result['source']['baseline_tree'] == BASE
    assert result['exact_source_bindings'][OWNER] == source and result['build']['exit'] == 0
    assert result['inputs'] == binding(files['native/cases.jsonl'])
    assert files['native/baseline.jsonl'] == files['native/trial.jsonl']
    assert files['native/trial.jsonl'].startswith(files['previous/native-trial.jsonl'])
    assert result['observations']['baseline']['library'] == prior['observations']['trial']['library']
    assert result['observations']['trial']['library'] != result['observations']['baseline']['library']
    for name in ('baseline', 'trial'):
        assert result['observations'][name]['run']['log'] == binding(files[f'native/{name}.jsonl'])
    accepted = 0
    admitted = 0
    labels = set()
    for raw_case, raw_output in zip(files['native/cases.jsonl'].splitlines(),
                                    files['native/trial.jsonl'].splitlines(), strict=True):
        case, output = json.loads(raw_case), json.loads(raw_output)
        assert case['case'] == output['case'] and case['case'] not in labels
        labels.add(case['case'])
        answer = output['parsed']
        assert answer == output['typed']
        if case['case'].startswith('archive-identity/'):
            [declaration] = case['document']['commands']['declarations']
            predicted = predicted_identity(declaration)
            if 'identity' in case:
                assert output['admitted_identity'] == case['identity'] == declaration['declaration_hash'] == predicted
                admitted += 1
            else:
                assert declaration['declaration_hash'] != predicted
        expected = case['expected']
        if 'intents' in expected:
            assert output['borrowed'] == {'valid': True}
            assert len(answer['intents']) == expected['intents']
            assert json.loads(answer['canonical']) == case['document'] and answer['state'] == case['document']['result']
            assert answer['intents'] == case['document']['commands']['intents']
            accepted += 1
        else:
            assert answer == output['borrowed'] and answer['error'] == 'INVALID_DECISION_RECORD'
            if 'message' in expected:
                assert answer['message'] == expected['message']
            else:
                assert answer['message'].startswith(expected['prefix'])
    assert len(labels) == result['cases'] == 4694
    assert len([label for label in labels if label.startswith('archive-identity/')]) == 56
    assert len([label for label in labels if label.startswith('archive-shape/')]) == 2608
    assert admitted == result['admission_identities'] == 28
    assert accepted == result['accepted'] == 281 and result['refused'] == 4413


def verify_proofs(files):
    roots = json.loads(files['proof/proof-axioms.json'])
    closure = set(json.loads(files['proof/kernel-axioms.json'])['closure'])
    assert len(roots) == 160 and set(roots) == set(json.loads(files['previous/proof-axioms.json'])) | NEW_ROOTS
    assert set().union(*(set(row) for row in roots.values())) <= closure
    assert 'sorryAx' not in closure
    for target in ('decode_archived_type', 'decode_archived_enum', 'decode_archived_nominal', 'archive_scale_allowed'):
        assert f'commands.{target}' not in closure
    assert 'commands.decode_archive_types' not in closure
    assert 'commands.decode_archive_types_loop' not in closure
    assert 'commands.archive_hash_out_of_order' not in closure
    for target in ('decode_archive_declarations', 'decode_archive_declarations_loop',
                   'decode_archive_declarations_loop.body', 'decode_archived_declaration',
                   'decode_archived_fields', 'decode_archived_fields_loop', 'decode_archived_fields_loop.body',
                   'decode_archived_field', 'archived_scalar_hash'):
        assert f'commands.{target}' not in closure
    assert {'semantic.types.Type.Insts.CoreCloneClone.clone', 'core.str.Str.len', 'commands.read_archive_shape'} <= closure
    for target in ('archive_types_match_use', 'archive_types_match_use_loop', 'archive_types_match_use_loop.body',
                   'Descriptor.resolve', 'supported_scalar'):
        assert f'commands.{target}' not in closure and f'behavior_core.commands.{target}' not in closure
    assert {'alloc.collections.btree.map.BTreeMap.len', 'alloc.collections.btree.map.BTreeMap.keys',
            'alloc.collections.btree.set.BTreeSet.len', 'alloc.collections.btree.set.BTreeSet.contains',
            'alloc.collections.btree.map.Keys.Insts.CoreIterTraitsIteratorIteratorSharedAK.next'} <= closure
    for target in ('admit.hash.command_declaration', 'admit.hash.command_declaration_loop',
                   'admit.hash.command_declaration_loop.body', 'admit.hash.CheckedEnc.count', 'admit.hash.CheckedEnc.str',
                   'admit.hash.CheckedEnc.ty', 'admit.hash.Enc.ty', 'commands.checked_count', 'commands.decode_archive_body'):
        assert target not in closure and f'behavior_core.{target}' not in closure
    assert 'Array.Insts.CoreCmpPartialOrdArray.ge' in closure
    assert 'commands.check_archive_lengths' not in closure
    assert 'wire.checked_wire_lengths' not in closure
    assert 'commands.archive_wire_error_message' in closure
    assert 'commands.check_archive_canonical_order' not in closure
    assert 'commands.matches_intent_order_loop' not in closure
    assert 'commands.decode_archive' not in closure
    assert 'record.validate_common_body' not in closure
    assert 'record.validate_common_body_prefix' not in closure
    for name in ('DecisionVersion', 'ActionReplayProfile', 'ArchiveHeader', 'HashDigits', 'CanonicalHash', 'OrderedDecisionBody', 'OrderedCommandArchive', 'CanonicalIntentOrder', 'ArchiveLengthRoute', 'ArchivedTypeChecks', 'ArchivedTypeCatalog', 'ArchivedCommandFields', 'ArchivedCommandDeclarations', 'ArchivedDescriptor', 'ArchivedTypeUsage', 'ArchivedTypeCoverage',
                 'ArchivedCoverageReplay', 'CommandEncodingFraming', 'CommandTypeEncoding', 'CommandDeclarationIdentity',
                 'ArchivedDeclarationIdentity'):
        before = files[f'previous/proof/{name}.lean'].replace(b'DirectArchiveCommandIdentityLoop714', PACKAGE.encode())
        assert before == files[f'proof/project/{name}.lean']
    for name in WIRE_PROOFS:
        before = files[f'previous/proof/{name}.lean'].replace(b'DirectArchiveCommandIdentityLoop714', PACKAGE.encode())
        assert before == files[f'proof/project/{name}.lean']
    checks = {'archive-shape-kernel-fresh-kernel': (0, b'Fresh default kernel accepted 160 roots'),
              'archive-shape-kernel-wrong-proof': (1, b'declaration type mismatch'),
              'archive-shape-unit-field-control': (1, b'primitive label')}
    for name, (exit_code, marker) in checks.items():
        log = files[f'proof/logs/{name}.log']
        receipt = json.loads(files[f'proof/logs/{name}.json'])
        assert receipt['exit'] == exit_code and receipt['log'] == binding(log) and marker in log


def verify_suites(files):
    status = json.loads(files['native/existing-suites.json'])
    log = files['native/existing-suites.log']
    assert status['source']['tree'] == TRIAL and status['run']['exit'] == 0
    assert status['run']['log'] == binding(log)
    lines = log.decode().splitlines()
    names = [Path(line.split()[1]).stem for line in lines if line.lstrip().startswith('Running tests/')]
    assert names == status['suites']
    counts = [int(line.split()[3]) for line in lines if line.startswith('test result: ok. ')]
    assert counts == status['counts'] and len(status['suites']) == len(counts) == 6
    assert all(counts) and sum(counts) == status['total']
    return status['total']


def verify_derived_shape(files):
    audit = json.loads(files['trial/derive-shape.json'])
    assert binding(files['trial/Cargo.lock']) == audit['lock']
    schemas = {'ArchiveBody': ['declarations', 'types', 'intents'],
               'ArchivedDeclaration': ['name', 'fields', 'declaration_hash'],
               'ArchivedField': ['name', 'type'], 'ArchivedIntent': ['declaration', 'payload', 'intent_hash']}
    native = json.loads(files['native/result.json'])
    for directory, tree in (('serde-native', BASE), ('serde-native-trial', TRIAL)):
        preparation = json.loads(files[f'{directory}/preparation.json'])
        result = json.loads(files[f'{directory}/result.json'])
        assert preparation['source'] == result['source'] and result['source']['tree'] == tree
        assert result['cases'] == 1494 and result['accepted'] == 196 and result['refused'] == 1298
        assert preparation['fragment'] == binding(files[f'{directory}/archive-shape-source.rs'])
        expansion = files[f'{directory}/expanded.rs']
        assert preparation['expansion']['log'] == binding(expansion)
        assert result['observer'] == preparation['executable']
        assert result['input'] == binding(files[f'{directory}/cases.jsonl'])
        assert result['observations']['log'] == binding(files[f'{directory}/shapes.jsonl'])
        for label, keys in schemas.items():
            assert audit['expansions'][label]['fields'] == keys
            assert ('struct ' + label + ' with ' + str(len(keys)) + ' elements').encode() in expansion
        assert b'TaggedContentVisitor::<__Field>::new("t",' in expansion
        assert len(re.findall(rb'InternallyTaggedUnitVisitor::new\("Descriptor",', expansion)) == 4
    for name in ('cases.jsonl', 'shapes.jsonl'):
        assert files[f'serde-native/{name}'] == files[f'serde-native-trial/{name}']
    for case, native_shape in zip(files['serde-native-trial/cases.jsonl'].splitlines(),
                                  files['serde-native-trial/shapes.jsonl'].splitlines(), strict=True):
        expected, observed = json.loads(case), json.loads(native_shape)
        assert expected['case'] == observed['case'] and expected['expected'] == observed['shape']
    model = files['proof/project/ArchiveShapeModel.lean']
    observer = files['proof/project/ArchiveShapeObservation.lean']
    assert files['proof/ArchiveShapeRun.lean'] == (
        model.replace(b'public import Aeneas\n', b'public import Aeneas\npublic import Lean.Data.Json\n', 1) +
        observer.split(b'@[expose] public section\n', 1)[1]
    )
    receipt = json.loads(files['proof/logs/archive-shape-model-native-3.json'])
    log = files['proof/logs/archive-shape-model-native-3.log']
    assert receipt['exit'] == 0 and receipt['log'] == binding(log)
    assert log.strip() == b'Lean shape interpreter matched 1494 native observations (196 acceptances).'
    assert native['source']['tree'] == TRIAL


def main():
    folder = Path(__file__).resolve().parent
    files = load_bytes(folder)
    source = verify_source(folder, files)
    verify_native(files, source)
    verify_proofs(files)
    verify_derived_shape(files)
    total = verify_suites(files)
    print(f'Verified exact trial source, 4694 independent native observations, {total} existing tests and 160 fresh kernel roots.')


if __name__ == '__main__':
    main()
