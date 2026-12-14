"""Verify the stable command intent ordering and archive replay trial, replay proof and independent native observations."""

from collections import Counter
from decimal import Decimal
import hashlib
from hashlib import sha256
from itertools import product
import io
import json
import re
from pathlib import Path
import tarfile

FORMAT = "core038.intent-bag719.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage719.tar.xz.part{slot:02d}"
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



PACKAGE = 'DirectArchiveIntentBag719'
OWNER = 'crates/behavior-core/src/commands.rs'
TRIAL = '919aa091db78e3a2331f121c0ccd27f77c0e8010'
BASE = '1408b6612279d4f5e09003bcf16b5b5f15cd3748'
NEW_ROOTS = {
    'IntentBagModel.pairwiseOfAdjacent',
    'IntentBagModel.consistentOfPairwise',
    'IntentBagModel.adjacentOfConsistent',
    'IntentBagModel.exactAdjacency',
    'IntentBagModel.consistencyPreserved',
    'IntentBagModel.stableOrderUnique',
    'IntentHashOrder.bound',
    'IntentHashOrder.lexImpliesRank',
    'IntentHashOrder.lexTrichotomy',
    'IntentHashOrder.rankMatchesLex',
    'IntentHashOrder.rankInj',
    'IntentContentComparison.exactByteNe',
    'IntentContentComparison.zippedAllEqual',
    'IntentContentComparison.zippedAnyDifferent',
    'IntentContentComparison.exactWordEq',
    'IntentContentComparison.exactContentNe',
    'CanonicalCommandBag.iteratorStart',
    'CanonicalCommandBag.iteratorEmpty',
    'CanonicalCommandBag.iteratorNext',
    'CanonicalCommandBag.exactConflict',
    'CanonicalCommandBag.exactAdjacent',
    'CanonicalCommandBag.exactCollisionCheck',
    'CanonicalCommandBag.exactCountCheck',
    'CanonicalCommandBag.orderSorted',
    'CanonicalCommandBag.orderPreserves',
    'CanonicalCommandBag.orderStable',
    'CanonicalCommandBag.exactBuild',
    'CanonicalCommandBag.acceptsPreciselyConsistent',
    'CanonicalCommandBag.acceptedKeepsEveryOccurrence',
    'CanonicalCommandBag.acceptedCanonicalOrderUnique',
    'CompleteArchivedIntentReplay.exactArchive',
    'CompleteArchivedIntentReplay.archivePreservesOccurrences',
    'CompleteArchivedIntentReplay.fullReplayUsesCertifiedConstruction'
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
    delta = data('trial/bag-delta.json')
    changed = delta['changes'][OWNER]
    assert set(delta['changes']) == {OWNER}
    assert [delta['before'][1], delta['trial'][1]] == [BASE, TRIAL]
    assert delta['paths_compared'] == 1683
    assert changed['trial_blob'] == git_blob(source) and changed['previous_blob'] == git_blob(previous)
    assert changed['trial'] == binding(source) and changed['previous'] == binding(previous)
    assert (folder / 'single-sort-intent-bag.patch').read_bytes() == files['trial/single-sort-intent-bag.patch']
    assert delta['patch'] == binding(files['trial/single-sort-intent-bag.patch'])
    assert scope['exact_sources'][OWNER] == {'blob': git_blob(source), 'binding': binding(source)}
    assert scope['trial']['tree'] == TRIAL
    predecessor = data('previous/remote-readback.json')
    assert predecessor['commit'] == '5fb42a6869df6729cbd76901a6d70d018989ce81'
    combined = 'attempts/constructor-capture/'
    attempt = data(combined + 'result-with-format.json')
    assert attempt['exit'] == 2 and attempt['trial']['tree'] == BASE
    assert b"could not find the information for item 'collect'" in files[combined + 'DirectIntentConstructor718.stdout']
    result = data('capture/result-with-format.json')
    intermediate = files[f'capture/{PACKAGE}.llbc']
    assert result['exit'] == 0 and result['trial']['tree'] == TRIAL and result['ir'] == binding(intermediate)
    ir = json.loads(intermediate)
    assert not ir['has_errors']
    options = ir['translated']['options']
    assert options['start_from'] == scope['start_from'] and options['opaque'] == scope['opaque']
    assert not any(options[name] for name in ('no_typecheck', 'no_normalize', 'skip_borrowck'))
    assert {'crate::admit::hash::command_intent', 'crate::commands::decode_archived_intent'} <= set(options['start_from'])
    assert 'crate::commands::sort_intents_by_hash' in options['opaque']
    assert 'crate::commands::decode_archive_intents' not in options['opaque']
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
    compare_definitions(files, 'precedent/generated/Funs.lean', delta['shared_wire']['functions'], 7)
    hash_source = files['trial/source/crates/behavior-core/src/admit/hash.rs']
    assert delta['shared_writer']['writer_source'] == binding(hash_source)
    compare_definitions(files, 'writer/generated/Funs.lean', delta['shared_writer']['functions'], 5)
    compare_definitions(files, 'previous/generated/Funs.lean', delta['shared_constructor'], 7)
    return binding(source)


def compare_definitions(files, previous, expected, count):
    def definition(program, name):
        pattern = r'^def\s+' + re.escape(name) + r'(?=\s|$)'
        [declaration] = list(re.finditer(pattern, program, re.M))
        return program[declaration.start():].split('\n/-- ', 1)[0].split('\nend', 1)[0].rstrip()

    old = files[previous].decode()
    new = files['capture/generated/Funs.lean'].decode()
    assert len(expected) == count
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
    assert len(labels) == result['cases'] == 5132
    assert len([label for label in labels if label.startswith('archive-identity/')]) == 56
    assert len([label for label in labels if label.startswith('archive-intent/')]) == 118
    assert len([label for label in labels if label.startswith('archive-intent-identity/')]) == 192
    inputs = files['native/trial.jsonl']
    pinned = json.loads(files['native/intent-identities.json'])
    assert audit(inputs) == pinned
    assert pinned['occurrences'] == 4184 and pinned['identities'] == 396
    assert len([label for label in labels if label.startswith('archive-bag/')]) == 128
    assert inputs.startswith(files['previous/native-trial.jsonl'])
    assert admitted == result['admission_identities'] == 28
    assert accepted == result['accepted'] == 463 and result['refused'] == 4669


def verify_proofs(files):
    roots = json.loads(files['proof/proof-axioms.json'])
    closure = set(json.loads(files['proof/kernel-axioms.json'])['closure'])
    reused = set(json.loads(files['previous/proof-axioms.json']))
    restored = {root for root in json.loads(files['restored/proof-axioms.json']) if root.startswith('ArchivedIntentScan.')}
    assert len(reused) == 202 and len(restored) == 7 and len(roots) == 242 and set(roots) == reused | restored | NEW_ROOTS
    assert set().union(*(set(row) for row in roots.values())) <= closure
    assert 'sorryAx' not in closure
    assert 'decimal.Dec.to_normalized_string' in closure
    for name in ('command_intent', 'command_intent_loop', 'command_intent_loop.body',
                 'CheckedEnc.href', 'CheckedEnc.value', 'Enc.value', 'Enc.i64'):
        assert f'admit.hash.{name}' not in closure and f'behavior_core.admit.hash.{name}' not in closure
    assert {'commands.sort_intents_by_hash', 'commands.intent_invalid_value', 'semantic.types.hash_display', 'semantic.value.decode_scalar',
            'semantic.value.encode', 'decimal.Dec.on_grid', 'decimal.Dec.in_fixed_range'} <= closure
    transparent = ('CommandIntent.new', 'intent_payload_fields_match', 'intent_payload_fields_match_loop',
                   'intent_payload_fields_match_loop.body', 'intent_payload_fields_error', 'encode_intent_payload',
                   'encode_intent_payload_loop', 'encode_intent_payload_loop.body', 'encode_intent_field', 'intent_record',
                   'CommandIntentBag.new', 'decode_archive_intents', 'decode_archive_intents_loop', 'decode_archive_intent',
                   'check_command_key_count', 'check_intent_collisions', 'check_intent_collisions_loop',
                   'check_intent_collisions_loop.body', 'hash_content_conflict',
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
                 'ArchivedDeclarationIdentity', 'ArchiveShapeModel', 'ArchiveShapeRoute', 'ArchivedPayload', 'CommandIntentIdentity', 'CommandValueEncoding', 'IntentPayloadKeyModel',
                 'IntentPayloadKeys', 'IntentPayloadEncoding', 'TypedIntentConstruction', 'ArchivedTypedIntentConstruction'):
        before = files[f'previous/proof/{name}.lean'].replace(b'DirectScopedIntentConstructor718', PACKAGE.encode())
        assert before == files[f'proof/project/{name}.lean']
    for name in WIRE_PROOFS:
        before = files[f'previous/proof/{name}.lean'].replace(b'DirectScopedIntentConstructor718', PACKAGE.encode())
        assert before == files[f'proof/project/{name}.lean']
    scan = files['previous/proof/ArchivedIntentScan.lean'].replace(b'DirectIntentWriter717', PACKAGE.encode())
    assert scan == files['proof/project/ArchivedIntentScan.lean']
    checks = {'canonical-command-bag-fresh-kernel': (0, b'Fresh default kernel accepted 242 roots'),
              'canonical-command-bag-wrong-proof': (1, b'declaration type mismatch'),
              'canonical-command-bag-ignore-collision-control': (1, b'Type mismatch')}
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


KEYS = (bytes(31) + b'\1', bytes(31) + b'\1', bytes(31) + b'\2',
        b'\1' + bytes(31), b'\1' + bytes(31), b'\xff' + bytes(31))
CONTENTS = (b'', b'\0', b'\0', b'\t', b'\t\0', b'\7' * 257)


def expected(variants):
    groups = {}
    for position, variant in enumerate(variants):
        key = KEYS[variant]
        content, positions = groups.setdefault(key, (CONTENTS[variant], []))
        if content != CONTENTS[variant]:
            return {'error': 'HASH_CONTENT_CONFLICT', 'message': 'equal command hashes have unequal semantic content'}
        positions.append(position)
    return {'positions': [position for key in sorted(groups) for position in groups[key][1]]}


def exercise():
    for length in range(6):
        for index, variants in enumerate(product(range(6), repeat=length)):
            yield f'all/{length}/{index}', tuple(reversed(variants))
    for length in (32, 257, 1024):
        good = [(5, 0, 0, 2, 3)[position % 5] for position in range(length)]
        yield f'many/{length}/mixed', good
        yield f'many/{length}/last-collision', good[:-1] + [4]
        yield f'many/{length}/first-collision', [1] + good[1:]
        yield f'many/{length}/repeated', [5] * length


def verify_private_model(data):
    rows = list(map(json.loads, data.splitlines()))
    accepted = 0
    max_output = 0
    for row, (case, variants) in zip(rows, exercise(), strict=True):
        assert row['case'] == case
        result = expected(variants)
        assert row['outcome'] == result, case
        if 'positions' in result:
            assert len(result['positions']) == len(variants)
            accepted += 1
            max_output = max(max_output, len(variants))
    return {'cases': len(rows), 'sha256': sha256(data).hexdigest(), 'accepted': accepted,
            'refused': len(rows) - accepted, 'largest_accepted': max_output}


def verify_private(files):
    baseline = files['private/baseline/outcomes.jsonl']
    trial = files['private/trial/outcomes.jsonl']
    assert baseline == trial
    report = verify_private_model(trial)
    assert report == json.loads(files['private/model-result.json'])
    assert report['cases'] == 9343 and report['accepted'] == 4073 and report['refused'] == 5270 and report['largest_accepted'] == 1024
    for side, expected_tree, source in (('baseline', BASE, files['previous/source/' + OWNER]),
                                        ('trial', TRIAL, files['trial/source/' + OWNER])):
        result = json.loads(files[f'private/{side}/result.json'])
        assert result['trial']['tree'] == expected_tree and result['run']['exit'] == 0
        assert result['original'] == binding(source)
        assert result['instrumented'] == binding(source + files['private/probe.rs'])
        assert result['run']['log'] == binding(files[f'private/{side}/test.log'])
        assert result['outcomes'] == binding(files[f'private/{side}/outcomes.jsonl'])

def main():
    folder = Path(__file__).resolve().parent
    files = load_bytes(folder)
    source = verify_source(folder, files)
    verify_native(files, source)
    verify_private(files)
    verify_proofs(files)
    total = verify_suites(files)
    print(f'Verified exact trial source, 5132 public and 9343 private native observations, {total} existing tests and 242 fresh kernel roots.')


if __name__ == '__main__':
    main()
