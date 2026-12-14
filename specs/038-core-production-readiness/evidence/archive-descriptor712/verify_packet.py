"""Verify unchanged archive descriptor source, replay proof and independent native observations."""

import hashlib
import io
import json
import re
from pathlib import Path
import tarfile

FORMAT = "core038.archive-descriptor712.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage712.tar.xz.part{slot:02d}"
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



PACKAGE = 'DirectArchiveDescriptorCloneBoundary712'
TRIAL = '78f584bffd3b976c95b6433880b72e81a4ca5f90'
PREVIOUS_PUBLICATION = '8414c444fc4de0732d4cb612a99d44588b741f37'
OWNERS = tuple(
    'crates/behavior-core/src/' + name for name in ('commands.rs', 'record.rs', 'facts.rs', 'wire.rs', 'semantic/types.rs')
)
NEW_ROOTS = {
    'ArchivedDescriptor.exactAllowed', 'ArchivedDescriptor.exactResolve',
    'ArchivedDescriptor.optionalPreservesFailure', 'ArchivedDescriptor.nestedOptionRefused',
    'ArchivedDescriptor.replayResolvesDescriptors',
}
WIRE_PROOFS = ('WireLoopMonotonicity', 'NativeWireLengthBound', 'WireTraversalOrder', 'WireTraversalExact')


def data(files, name):
    return json.loads(files[name])


def verify_source(files):
    scope = data(files, 'capture/scope-with-format.json')
    older_scope = data(files, 'capture/scope-derive-attempt.json')
    trial = data(files, 'trial/subject.json')
    receipt = data(files, 'trial/descriptor-source.json')
    earlier = data(files, 'previous/remote-readback.json')
    assert trial['tree'] == TRIAL and receipt['trial'] == scope['trial'] == trial
    assert receipt['prior_publication'] == earlier['commit'] == PREVIOUS_PUBLICATION
    assert scope['exact_sources'] == older_scope['exact_sources']
    assert set(scope['opaque']) == set(older_scope['opaque']) | {'crate::semantic::types::_::clone'}
    assert 'crate::commands::_::resolve' not in scope['opaque']
    attempt = data(files, 'capture/result-derive-attempt.json')
    assert attempt['exit'] == 2 and attempt['trial'] == trial
    assert data(files, 'capture/DirectArchiveDescriptor712-receipt.json')['exit'] == 2
    assert b"semantic/types.rs', lines 125:16-125:21" in files['capture/DirectArchiveDescriptor712.stdout']
    result = data(files, 'capture/result-with-format.json')
    intermediate = files[f'capture/{PACKAGE}.llbc']
    extracted = data(files, 'capture/ArchiveDescriptorCloneBoundary712-receipt.json')
    assert result['exit'] == extracted['exit'] == 0 and result['trial'] == trial
    assert result['ir'] == extracted['intermediate'] == binding(intermediate)
    ir = json.loads(intermediate)
    assert not ir['has_errors']
    options = ir['translated']['options']
    assert options['opaque'] == scope['opaque']
    assert not any(options[name] for name in ('no_typecheck', 'no_normalize', 'skip_borrowck'))
    for owner in OWNERS:
        [embedded] = [row['contents'].encode() for row in ir['translated']['files'] if row
                      and row['crate_name'] == 'behavior_core' and row['name'].get('Local') == owner]
        assert embedded == files['trial/source/' + owner]
        assert binding(embedded) == receipt['exact_sources'][owner]
    assert binding(files['trial/source/' + OWNERS[0]]) == trial['source']['binding']
    mount = data(files, 'proof/mount.json')
    for module, pins in mount['modules'].items():
        name = module + ('_Template' if module.endswith('External') else '') + '.lean'
        assert binding(files['capture/generated/' + name]) == pins['raw']
        assert result['products'][name] == pins['raw']
        assert binding(files[f'proof/project/{PACKAGE}/{module}.lean']) == pins['mounted']
    compare_wire_definitions(files, receipt['shared_wire'])
    return receipt

def compare_wire_definitions(files, expected):
    def definition(program, name):
        pattern = r'^def\s+' + re.escape(name) + r'(?=\s|$)'
        [declaration] = list(re.finditer(pattern, program, re.M))
        return program[declaration.start():].split('\n/-- ', 1)[0].split('\nend', 1)[0].rstrip()

    old = files['previous/Funs.lean'].decode()
    new = files['capture/generated/Funs.lean'].decode()
    assert len(expected) == 7
    for name, pin in expected.items():
        before, after = definition(old, name), definition(new, name)
        assert before == after and binding(after.encode()) == pin


def verify_native(files, receipt):
    result = data(files, 'native/result.json')
    prior = data(files, 'previous/native-result.json')
    assert result['source'] == prior['source'] == receipt['trial']
    assert result['exact_source_bindings'][OWNERS[0]] == receipt['exact_sources'][OWNERS[0]]
    assert result['build'] == prior['build'] and result['build']['exit'] == 0
    assert result['inputs'] == binding(files['native/cases.jsonl'])
    assert files['native/archive.jsonl'].startswith(files['previous/native-trial.jsonl'])
    assert result['observation']['library'] == prior['observations']['trial']['library'] == receipt['same_native_library']
    assert result['observation']['run']['log'] == binding(files['native/archive.jsonl'])
    accepted = 0
    labels = set()
    for raw_case, raw_output in zip(files['native/cases.jsonl'].splitlines(),
                                    files['native/archive.jsonl'].splitlines(), strict=True):
        case, output = json.loads(raw_case), json.loads(raw_output)
        assert case['case'] == output['case'] and case['case'] not in labels
        labels.add(case['case'])
        answer = output['parsed']
        assert answer == output['typed']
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
    assert len(labels) == result['cases'] == 1928
    assert accepted == result['accepted'] == 219 and result['refused'] == 1709


def field_ops_only(program):
    start = program.index(b'structure Operations where')
    end = program.index(b'structure Library extends Operations', start)
    old = program[start:end]
    resolve = '  resolve : commands.Descriptor → Types → Checked SemType'.encode()
    exact = '  exactResolve : ∀ desc types, commands.Descriptor.resolve desc types = ok (resolve desc types)'.encode()
    for field in (resolve, exact):
        assert old.count(field + b'\n') == 1
        old = old.replace(field + b'\n', b'')
    return (program[:start] + old.replace(b'structure Operations where', b'structure StorageOperations where') +
            b'structure Operations extends StorageOperations where\n' + resolve + b'\n' + exact + b'\n\n' +
            program[end:])


def verify_proofs(files):
    roots = data(files, 'proof/proof-axioms.json')
    previous = data(files, 'previous/proof-axioms.json')
    closure = set(data(files, 'proof/kernel-axioms.json')['closure'])
    assert len(previous) == 105 and len(roots) == 110 and set(roots) == set(previous) | NEW_ROOTS
    assert set().union(*(set(row) for row in roots.values())) <= closure
    assert 'sorryAx' not in closure
    for target in ('Descriptor.resolve', 'supported_scalar', 'decode_archive_declarations',
                   'decode_archived_declaration', 'decode_archived_fields', 'decode_archived_field',
                   'decode_archive_types', 'decode_archived_enum', 'decode_archived_nominal',
                   'parse_hash', 'check_archive_lengths', 'check_archive_canonical_order', 'decode_archive'):
        assert f'commands.{target}' not in closure and f'behavior_core.commands.{target}' not in closure
    assert {'commands.decode_archive_body', 'commands.decode_archive_intents',
            'semantic.types.Type.Insts.CoreCloneClone.clone', 'alloc.collections.btree.map.BTreeMap.get',
            'commands.archive_types_match_use', 'admit.hash.command_declaration'} <= closure
    for name in ('DecisionVersion', 'ActionReplayProfile', 'ArchiveHeader', 'HashDigits', 'CanonicalHash',
                 'OrderedDecisionBody', 'OrderedCommandArchive', 'CanonicalIntentOrder', 'ArchiveLengthRoute',
                 'ArchivedTypeChecks', 'ArchivedTypeCatalog', 'ArchivedCommandFields', 'ArchivedCommandDeclarations',
                 *WIRE_PROOFS):
        before = files[f'previous/proof/{name}.lean'].replace(b'DirectArchiveDeclarations711', PACKAGE.encode())
        if name == 'ArchivedCommandFields':
            before = field_ops_only(before)
        assert before == files[f'proof/project/{name}.lean']
    checks = {'archived-descriptor-fresh-kernel': (0, b'Fresh default kernel accepted 110 roots'),
              'archived-descriptor-wrong-proof': (1, b'declaration type mismatch'),
              'archived-descriptor-lookup-control': (1, b'case Enum.Ok.some.Enum')}
    for name, (exit_code, marker) in checks.items():
        log = files[f'proof/logs/{name}.log']
        receipt = data(files, f'proof/logs/{name}.json')
        assert receipt['exit'] == exit_code and receipt['log'] == binding(log) and marker in log

def verify_suites(files):
    status = json.loads(files['previous/native-existing-suites.json'])
    log = files['previous/native-existing-suites.log']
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
    source = verify_source(files)
    verify_native(files, source)
    verify_proofs(files)
    total = verify_suites(files)
    print(f'Verified exact trial source, 1928 native observations, {total} existing tests from the same tree and 110 fresh kernel roots.')


if __name__ == '__main__':
    main()
