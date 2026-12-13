"""Verify the public bounded root and its source extraction bindings."""

import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.public-root-slots564.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage564.tar.xz.part{slot:02d}"
        piece = (folder / item["name"]).read_bytes()
        assert 0 < len(piece) <= 45000 and binding(piece) == item["binding"]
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



def verify(folder):
    files = load_bytes(folder)

    def record(name):
        return json.loads(files[name])

    scope = record('scope.json')
    result = record('result.json')
    subject = record('subject.json')
    acquired = record('ModuleWithEnumCommand564-receipt.json')
    native = record('original-native.json')
    assert subject == result['trial'] == scope['trial'] == native['subject']
    assert subject['tree'] == acquired['input_tree'] == 'd5700c0ecc138a5844cc7483d35c69566b473240'
    assert subject['commit'] == 'a8f819ba25fdcc51dea9aab088058f0d146498bd'
    assert acquired['exit'] == result['exit'] == 0 and acquired['stop'] is None
    assert acquired['intermediate'] == result['ir'] == binding(files['DirectModuleWithEnumCommand564.llbc'])
    assert result['products']['translation.json'] == binding(files['generated/translation.json'])
    for name, pair in record('lean/mount.json').items():
        raw = name + ('_Template' if name.endswith('External') else '') + '.lean'
        assert pair['original'] == result['products'][raw] == binding(files['generated/' + raw])
        assert pair['mounted'] == binding(files['lean/project/DirectModuleWithEnumCommand564/' + name + '.lean'])
    assert scope['exact_sources']['crates/behavior-core/src/wire.rs']['binding'] == subject['source']['binding']
    assert scope['start_from'] == ['crate::admit::admit', 'crate::admit::validate_command_wire_limits']
    assert set(scope['opaque']).isdisjoint({'crate::wire::decode_module_commands', 'crate::wire::decode_module_enums'})
    assert 'crate::admit::validate_wire_profile' in scope['opaque'] and 'crate::wire::decode_type' in scope['opaque']
    roots = record('lean/axioms.json')
    assert set(roots) == {'PublicRootSlots.versionAtRoot', 'PublicRootSlots.legacyEnumSlot',
                          'PublicRootSlots.commandEnumSlot', 'BoundedModuleBody.exact', 'PublicBoundedDecoder.publicExact'}
    axioms = set().union(*map(set, roots.values()))
    assert axioms.isdisjoint({'sorryAx', 'wire.Obj.get', 'wire.Obj.new', 'wire.decode_module_commands',
                              'wire.decode_module_enums', 'wire.decode_module_body', 'wire.decode_module'})
    checks = (
        ('PublicRootSlots-version', 0, b''),
        ('BoundedModuleBody-final', 0, b''),
        ('CheckedRootRoute-exact', 0, b''),
        ('PublicBoundedDecoder', 0, b''),
        ('RootSlotChecks', 0, b"'PublicBoundedDecoder.publicExact' depends on axioms:"),
        ('root-slots-fresh-replay', 0, b'Fresh default kernel accepted 5 roots'),
        ('root-slots-invalid-proof', 1, b"declaration type mismatch, 'PublicBoundedDecoder.publicExact'"),
        ('root-slot-version-mutation', 1, b'BoundedFields.consume object'),
    )
    for label, code, marker in checks:
        prefix = 'lean/logs/' + label
        receipt = record(prefix + '.json')
        log = files[prefix + '.log']
        assert receipt['exit'] == code and receipt['log'] == binding(log) and marker in log
        if label == 'root-slots-fresh-replay':
            reported = {line.removeprefix('Declared axiom in closure ') for line in log.decode().splitlines()
                        if line.startswith('Declared axiom in closure ')}
            assert reported == axioms
    assert native['graphs'] == 65536 and native['build']['exit'] == native['graph_run']['exit'] == 0
    assert sum(value['cases'] for value in native['matrices'].values()) == 1752
    n = 'nominals/'
    n_scope = record(n + 'scope.json')
    n_acquire = record(n + 'ModuleNominals566-receipt.json')
    n_result = record(n + 'result.json')
    assert n_scope['trial'] == n_result['trial'] == record(n + 'subject.json') == subject
    assert n_acquire['exit'] == n_result['exit'] == 0 and n_acquire['stop'] is None
    assert n_acquire['input_tree'] == subject['tree'] and n_scope['start_from'] == ['crate::wire::decode_module_nominals']
    assert n_result['ir'] == n_acquire['intermediate'] == binding(files[n + 'DirectModuleNominals566.llbc'])
    for name, pair in record(n + 'lean/mount.json').items():
        raw = name + ('_Template' if name.endswith('External') else '') + '.lean'
        assert pair['original'] == n_result['products'][raw] == binding(files[n + 'generated/' + raw])
        assert pair['mounted'] == binding(files[n + 'lean/project/DirectModuleNominals566/' + name + '.lean'])
    nominal_roots = record(n + 'lean/axioms.json')
    assert set(nominal_roots) == {'NominalSlots.exactOptional', 'NominalSlots.scaleAccepted',
                                 'NominalEntry.exactEntry', 'NominalSection.exact'}
    for label, exit_code, marker in (
        ('nominal-fresh-replay', 0, b'Fresh default kernel accepted 4 roots'),
        ('nominal-invalid-proof', 1, b"declaration type mismatch, 'NominalSection.exact'"),
        ('nominal-scale-mutation', 1, b'unsolved goals'),
    ):
        prefix = n + 'lean/logs/' + label
        receipt = record(prefix + '.json')
        log = files[prefix + '.log']
        assert receipt['exit'] == exit_code and receipt['log'] == binding(log) and marker in log
        if exit_code == 0:
            declared = {line.removeprefix('Declared axiom in closure ') for line in log.decode().splitlines()
                        if line.startswith('Declared axiom in closure ')}
            assert declared == set().union(*map(set, nominal_roots.values()))
    cases = record(n + 'native/result.json')
    assert files[n + 'native/baseline.jsonl'] == files[n + 'native/candidate.jsonl']
    assert cases['corpus'] == binding(files[n + 'native/nominal-cases.json'])
    assert cases['subjects']['candidate']['subject'] == subject
    rows = {row['path']: row for line in files[n + 'native/candidate.jsonl'].splitlines() if (row := json.loads(line))}
    assert len(rows) == cases['cases'] == 32 and cases['exact_refusal_controls'] == 20
    assert all(cases['subjects'][role]['observations'] == binding(files[n + f'native/{role}.jsonl'])
               for role in ('baseline', 'candidate'))
    for path, digest in record(n + 'native/boundaries.json').items():
        report = json.loads(rows[path]['text_admission']['report'])
        assert digest['admission_codes'] == [error['code'] for error in report.get('errors', [])]
        assert digest['wire_error'] == rows[path]['wire_admission'].get('decode_error')
    print('Verified exact root and nominal Rust acquisitions, nine proof roots, and 32 focused comparisons.')


if __name__ == '__main__':
    verify(Path(__file__).resolve().parent)
