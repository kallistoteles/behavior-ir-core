"""Verify the combined public nominal admission roots and evidence."""

import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.public-nominals567.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage567.tar.xz.part{slot:02d}"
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
    acquired = record('ModuleWithEnumCommandNominal567-receipt.json')
    native = record('original-native.json')
    assert subject == result['trial'] == scope['trial'] == native['subject']
    assert subject['tree'] == acquired['input_tree'] == 'd5700c0ecc138a5844cc7483d35c69566b473240'
    assert subject['commit'] == 'a8f819ba25fdcc51dea9aab088058f0d146498bd'
    assert acquired['exit'] == result['exit'] == 0 and acquired['stop'] is None
    assert acquired['intermediate'] == result['ir'] == binding(files['DirectModuleWithEnumCommandNominal567.llbc'])
    assert result['products']['translation.json'] == binding(files['generated/translation.json'])
    for name, pair in record('lean/mount.json').items():
        raw = name + ('_Template' if name.endswith('External') else '') + '.lean'
        assert pair['original'] == result['products'][raw] == binding(files['generated/' + raw])
        assert pair['mounted'] == binding(files['lean/project/DirectModuleWithEnumCommandNominal567/' + name + '.lean'])
    assert scope['exact_sources']['crates/behavior-core/src/wire.rs']['binding'] == subject['source']['binding']
    assert scope['start_from'] == ['crate::admit::admit', 'crate::admit::validate_command_wire_limits']
    assert set(scope['opaque']).isdisjoint({'crate::wire::decode_module_commands', 'crate::wire::decode_module_enums',
                                           'crate::wire::decode_module_nominals'})
    assert {'crate::admit::validate_wire_profile', 'crate::wire::decode_type'} <= set(scope['opaque'])
    roots = record('lean/axioms.json')
    assert set(roots) == {'NominalPrefix.afterVersion', 'NominalPrefix.afterCommands', 'NominalPrefix.afterEnums',
                          'NominalSection.exact', 'BoundedNominalBody.exact', 'PublicNominalDecoder.publicExact'}
    axioms = set().union(*map(set, roots.values()))
    assert axioms.isdisjoint({'sorryAx', 'wire.Obj.get', 'wire.Obj.new', 'wire.decode_module_commands',
                              'wire.decode_module_enums', 'wire.decode_module_nominals', 'wire.decode_module_body',
                              'wire.decode_module'})
    for label, code, marker in (
        ('NominalPrefix', 0, b''),
        ('BoundedNominalBody', 0, b''),
        ('CheckedNominalRoute', 0, b''),
        ('PublicNominalDecoder', 0, b''),
        ('PublicNominalChecks', 0, b"'PublicNominalDecoder.publicExact' depends on axioms:"),
        ('public-nominal-fresh-replay', 0, b'Fresh default kernel accepted 6 roots'),
        ('public-nominal-invalid-proof', 1, b"declaration type mismatch, 'PublicNominalDecoder.publicExact'"),
        ('public-nominal-section-mutation', 1, b'CheckedNominalRoute.publicExact'),
    ):
        prefix = 'lean/logs/' + label
        receipt = record(prefix + '.json')
        log = files[prefix + '.log']
        assert receipt['exit'] == code and receipt['log'] == binding(log) and marker in log
        if label == 'public-nominal-fresh-replay':
            reported = {line.removeprefix('Declared axiom in closure ') for line in log.decode().splitlines()
                        if line.startswith('Declared axiom in closure ')}
            assert reported == axioms
    assert native['graphs'] == 65536 and native['build']['exit'] == native['graph_run']['exit'] == 0
    assert sum(value['cases'] for value in native['matrices'].values()) == 1752
    prefix = 'native-nominal/'
    focused = record(prefix + 'result.json')
    assert focused['subjects']['candidate']['subject'] == subject
    assert focused['cases'] == 32 and focused['exact_refusal_controls'] == 20
    assert files[prefix + 'baseline.jsonl'] == files[prefix + 'candidate.jsonl']
    assert len(files[prefix + 'candidate.jsonl'].splitlines()) == 32
    assert focused['corpus'] == binding(files[prefix + 'nominal-cases.json'])
    print('Verified exact combined Rust scope, six public nominal proof roots, and 32 focused comparisons.')


if __name__ == '__main__':
    verify(Path(__file__).resolve().parent)
