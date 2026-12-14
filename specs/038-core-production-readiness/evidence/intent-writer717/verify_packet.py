"""Verify the checked command intent identity writer trial, replay proof and independent native observations."""

from collections import Counter
from decimal import Decimal
import hashlib
from hashlib import sha256
import io
import json
import re
from pathlib import Path
import tarfile

FORMAT = "core038.intent-writer717.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage717.tar.xz.part{slot:02d}"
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



PACKAGE = 'DirectIntentWriter717'
OWNER = 'crates/behavior-core/src/admit/hash.rs'
TRIAL = 'a4c33b44c34abee7d781ca1f69c24e41a58f4403'
BASE = 'b5ec1f0a58913cd697672f02407bee46f51df23b'
NEW_ROOTS = {
    'CommandIntentIdentity.iteratorStart',
    'CommandIntentIdentity.iteratorEmpty',
    'CommandIntentIdentity.iteratorNext',
    'CommandIntentIdentity.exactStep',
    'CommandIntentIdentity.exactLoop',
    'CommandIntentIdentity.exactReference',
    'CommandIntentIdentity.exactWriter',
    'CommandIntentIdentity.acceptedWriterBindsExactPreimage',
    'CommandValueEncoding.integer',
    'CommandValueEncoding.exactDispatch',
    'CommandValueEncoding.exactPrimitive',
    'CommandValueEncoding.exactRaw',
    'CommandValueEncoding.writeValue',
    'CommandValueEncoding.exactChecked',
    'CommandValueEncoding.acceptedCommandIdentity'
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
    delta = data('trial/writer-delta.json')
    changed = delta['changes'][OWNER]
    assert set(delta['changes']) == {OWNER}
    assert [delta['before'][1], delta['trial'][1]] == [BASE, TRIAL]
    assert delta['paths_compared'] == 1683
    assert changed['trial_blob'] == git_blob(source) and changed['previous_blob'] == git_blob(previous)
    assert changed['trial'] == binding(source) and changed['previous'] == binding(previous)
    assert (folder / 'checked-intent-writer.patch').read_bytes() == files['trial/checked-intent-writer.patch']
    assert delta['patch'] == binding(files['trial/checked-intent-writer.patch'])
    assert scope['exact_sources'][OWNER] == {'blob': git_blob(source), 'binding': binding(source)}
    assert scope['trial']['tree'] == TRIAL
    predecessor = data('previous/remote-readback.json')
    assert predecessor['commit'] == 'f573ef9ec6d2fe6f5e7d06144ded90c0734868f7'
    original = 'attempts/writer-original/'
    attempt = data(original + 'result-with-format.json')
    assert attempt['exit'] == 1 and attempt['trial']['tree'] == BASE
    assert b'Early returns inside of loops are not supported yet' in files[original + 'DirectIntentWriterOriginal717.stdout']
    result = data('capture/result-with-format.json')
    intermediate = files[f'capture/{PACKAGE}.llbc']
    assert result['exit'] == 0 and result['trial']['tree'] == TRIAL and result['ir'] == binding(intermediate)
    ir = json.loads(intermediate)
    assert not ir['has_errors']
    options = ir['translated']['options']
    assert options['start_from'] == scope['start_from'] and options['opaque'] == scope['opaque']
    assert not any(options[name] for name in ('no_typecheck', 'no_normalize', 'skip_borrowck'))
    assert 'crate::admit::hash::command_intent' in options['start_from']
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


DOMAIN = b'behavior.command_intent.v1\0'


def encoded_word(identity):
    domain, separator, word = identity.partition(':')
    body = bytes.fromhex(word)
    assert domain == 'sha256' and separator and len(body) == 32 and word == body.hex()
    return body


def encoded_text(text):
    assert isinstance(text, str), text
    body = text.encode('utf-8')
    return len(body).to_bytes(4, 'big') + body


def encoded_decimal(text):
    assert isinstance(text, (str, int)) and type(text) is not bool, text
    raw = format(Decimal(text), 'f')
    if '.' in raw:
        raw = raw.rstrip('0').rstrip('.')
    return encoded_text('0' if raw == '-0' else raw)


def record_fields(value, names):
    if isinstance(value, list):
        return dict(zip(names, value, strict=True))
    assert isinstance(value, dict), value
    return value


def descriptor(value):
    tags = ('bool', 'int', 'decimal', 'string', 'enum', 'nominal', 'id', 'option')
    if isinstance(value, list):
        tag, *fields = value
        if isinstance(tag, int):
            tag = tags[tag]
        label = {'id': 'entity', 'option': 'of', 'enum': 'hash', 'nominal': 'hash'}.get(tag)
        contents = {} if label is None else dict(zip([label], fields, strict=True))
        return dict(contents, t=tag)
    tag = value['t']
    return dict(value, t=tags[tag]) if isinstance(tag, int) else value


def scalar_bytes(ty, value, types, observed):
    ty = descriptor(ty)
    tag = ty['t']
    observed[tag] += 1
    if tag == 'option':
        if value is None:
            observed['option-none'] += 1
            return b'\0'
        observed['option-some'] += 1
        return b'\1' + scalar_bytes(ty['of'], value, types, observed)
    if tag == 'bool':
        assert type(value) is bool, value
        return bytes([value])
    if tag == 'int':
        assert type(value) is int, value
        return value.to_bytes(8, 'big', signed=True)
    if tag == 'decimal':
        return encoded_decimal(value)
    if tag in ('id', 'string'):
        return encoded_text(value)
    if tag == 'enum':
        definition = types[ty['hash']]
        assert definition['kind'] == 'enum' and value in definition['values'], (ty, value)
        return encoded_text(value)
    assert tag == 'nominal', ty
    definition = types[ty['hash']]
    assert definition['kind'] == 'nominal', ty
    return scalar_bytes(definition['underlying'], value, types, observed)


def intent_preimage(intent, declaration, types, observed):
    fields = [record_fields(field, ('name', 'type')) for field in declaration['fields']]
    payload = intent['payload']
    assert set(payload) == {field['name'] for field in fields}
    body = [DOMAIN, encoded_word(intent['declaration']), len(fields).to_bytes(4, 'big')]
    for field in fields:
        name = field['name']
        body.extend([encoded_text(name), scalar_bytes(field['type'], payload[name], types, observed)])
    return b''.join(body)


def audit(raw):
    coverage, versions = Counter(), Counter()
    unique = set()
    accounted = 0
    for line in raw.splitlines():
        row = json.loads(line)
        parsed = row['parsed']
        if 'canonical' not in parsed:
            continue
        canonical = json.loads(parsed['canonical'])
        archive = canonical.get('commands')
        versions[canonical['record_version']] += 1
        if not archive:
            continue
        field_names = ('name', 'fields', 'declaration_hash')
        declarations = {}
        for entry in archive['declarations']:
            item = record_fields(entry, field_names)
            declarations[item['declaration_hash']] = item
        types = {item['hash']: item for item in archive['types']}
        assert archive['intents'] == parsed['intents'], row['case']
        order = []
        for intent in archive['intents']:
            body = intent_preimage(intent, declarations[intent['declaration']], types, coverage)
            digest = sha256(body).hexdigest()
            assert intent['intent_hash'] == 'sha256:' + digest, row['case']
            order.append((digest, body))
            unique.add(digest)
            accounted += 1
        assert order == sorted(order), row['case']
    return {'native_bytes': len(raw), 'native_sha256': sha256(raw).hexdigest(),
            'accepted': dict(versions), 'occurrences': accounted, 'identities': len(unique),
            'scalar_writes': dict(coverage)}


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
    assert len(labels) == result['cases'] == 5004
    assert len([label for label in labels if label.startswith('archive-identity/')]) == 56
    assert len([label for label in labels if label.startswith('archive-intent/')]) == 118
    assert len([label for label in labels if label.startswith('archive-intent-identity/')]) == 192
    inputs = files['native/trial.jsonl']
    pinned = json.loads(files['native/intent-identities.json'])
    assert audit(inputs) == pinned
    assert pinned['occurrences'] == 1636 and pinned['identities'] == 396
    original = json.loads(files['trial/identity-original.json'])
    assert audit(files['previous/native-trial.jsonl']) == original and original['occurrences'] == 1540
    assert admitted == result['admission_identities'] == 28
    assert accepted == result['accepted'] == 399 and result['refused'] == 4605


def verify_proofs(files):
    roots = json.loads(files['proof/proof-axioms.json'])
    closure = set(json.loads(files['proof/kernel-axioms.json'])['closure'])
    assert len(roots) == 189 and set(roots) == set(json.loads(files['previous/proof-axioms.json'])) | NEW_ROOTS
    assert set().union(*(set(row) for row in roots.values())) <= closure
    assert 'sorryAx' not in closure
    assert 'decimal.Dec.to_normalized_string' in closure
    for name in ('command_intent', 'command_intent_loop', 'command_intent_loop.body',
                 'CheckedEnc.href', 'CheckedEnc.value', 'Enc.value', 'Enc.i64'):
        assert f'admit.hash.{name}' not in closure and f'behavior_core.admit.hash.{name}' not in closure
    assert {'commands.CommandIntent.new', 'commands.CommandIntentBag.new', 'semantic.value.decode_scalar',
            'semantic.value.encode', 'decimal.Dec.on_grid', 'decimal.Dec.in_fixed_range'} <= closure
    transparent = ('decode_archive_intents', 'decode_archive_intents_loop', 'decode_archive_intent',
                   'decode_archive_payload', 'decode_archive_payload_loop', 'decode_archive_payload_field',
                   'archive_find_payload_field', 'archive_payload_in_grid', 'archive_keys_match_use')
    for name in transparent:
        assert f'commands.{name}' not in closure and f'behavior_core.commands.{name}' not in closure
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
                 'ArchivedDeclarationIdentity', 'ArchiveShapeModel', 'ArchiveShapeRoute', 'ArchivedPayload', 'ArchivedIntentScan'):
        before = files[f'previous/proof/{name}.lean'].replace(b'DirectArchiveTypedIntent716', PACKAGE.encode())
        assert before == files[f'proof/project/{name}.lean']
    for name in WIRE_PROOFS:
        before = files[f'previous/proof/{name}.lean'].replace(b'DirectArchiveTypedIntent716', PACKAGE.encode())
        assert before == files[f'proof/project/{name}.lean']
    checks = {'command-intent-writer-fresh-kernel': (0, b'Fresh default kernel accepted 189 roots'),
              'command-intent-writer-wrong-proof': (1, b'declaration type mismatch'),
              'command-intent-writer-header-control': (1, b'Type mismatch')}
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


def main():
    folder = Path(__file__).resolve().parent
    files = load_bytes(folder)
    source = verify_source(folder, files)
    verify_native(files, source)
    verify_proofs(files)
    total = verify_suites(files)
    print(f'Verified exact trial source, 5004 independent native observations, {total} existing tests and 189 fresh kernel roots.')


if __name__ == '__main__':
    main()
