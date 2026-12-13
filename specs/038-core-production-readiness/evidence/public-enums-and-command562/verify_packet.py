"""Verify public enum composition and command root capacity evidence."""

import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.public-enums-and-command562.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage562.tar.xz.part{slot:02d}"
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

    native = record('original-native.json')
    assert native['graphs'] == 65536 and native['graph_run']['exit'] == native['build']['exit'] == 0
    assert sum(value['cases'] for value in native['matrices'].values()) == 1752
    for prefix, stem in (('public/', 'ModuleWithScopedEnums562'), ('command/', 'ModuleCommands563')):
        subject = record(prefix + 'subject.json')
        scope = record(prefix + 'scope.json')
        result = record(prefix + 'result.json')
        acquisition = record(prefix + stem + '-receipt.json')
        assert subject == scope['trial'] == result['trial'] == native['subject']
        assert subject['tree'] == acquisition['input_tree'] == 'd5700c0ecc138a5844cc7483d35c69566b473240'
        assert subject['commit'] == 'a8f819ba25fdcc51dea9aab088058f0d146498bd'
        assert acquisition['exit'] == result['exit'] == 0 and acquisition['stop'] is None
        assert acquisition['intermediate'] == result['ir'] == binding(files[prefix + 'Direct' + stem + '.llbc'])
        assert result['products']['translation.json'] == binding(files[prefix + 'generated/translation.json'])
        for name, pair in record(prefix + 'lean/mount.json').items():
            raw = name + ('_Template' if name.endswith('External') else '') + '.lean'
            assert pair['original'] == result['products'][raw] == binding(files[prefix + 'generated/' + raw])
            assert pair['mounted'] == binding(files[prefix + f'lean/project/Direct{stem}/{name}.lean'])
        assert scope['exact_sources']['crates/behavior-core/src/wire.rs']['binding'] == subject['source']['binding']
        assert scope['start_from'] == (['crate::admit::admit', 'crate::admit::validate_command_wire_limits'] if prefix == 'public/'
                                        else ['crate::wire::decode_module_commands'])
        if prefix == 'public/':
            assert 'crate::admit::validate_wire_profile' in scope['opaque']
            assert 'crate::wire::decode_module_enums' not in scope['opaque']
        roots = record(prefix + 'lean/axioms.json')
        assert len(roots) == 2
        for label, exit_code, marker in (
            (('public-enum-fresh-replay' if prefix == 'public/' else 'command-root-fresh-replay'), 0,
             b'Fresh default kernel accepted 2 roots'),
            (('public-enum-invalid-proof' if prefix == 'public/' else 'command-root-invalid-proof'), 1,
             b'declaration type mismatch'),
        ):
            path = prefix + 'lean/logs/' + label
            receipt = record(path + '.json')
            log = files[path + '.log']
            assert receipt['exit'] == exit_code and receipt['log'] == binding(log) and marker in log
            if exit_code == 0:
                axioms = {line.removeprefix('Declared axiom in closure ') for line in log.decode().splitlines()
                          if line.startswith('Declared axiom in closure ')}
                assert axioms == set().union(*map(set, roots.values()))
    marker = 'public/lean/logs/public-enum-section-mutation'
    mutation = record(marker + '.json')
    assert mutation['exit'] == 1 and mutation['log'] == binding(files[marker + '.log'])
    assert b'Type mismatch' in files[marker + '.log'] and b'EnumFields.exact' in files[marker + '.log']
    print('Verified two exact Rust acquisitions, four kernel roots, three controls and the 67,288 native observations.')


if __name__ == '__main__':
    verify(Path(__file__).resolve().parent)
