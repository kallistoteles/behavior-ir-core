"""Verify a published command-payload correspondence packet."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import sys
import tarfile


def binding(data):
    return {'bytes': len(data), 'sha256': sha256(data).hexdigest()}


def unpack(root):
    index = json.loads((root/'archive-index.json').read_bytes())
    assert index['format'] == 'core038.command-payload-membership313.v1'
    archive = bytearray()
    for number, row in enumerate(index['parts'], 1):
        expected = f'stage313.tar.xz.part{number:02}'
        assert row['name'] == expected
        part = (root/expected).read_bytes()
        assert 0 < len(part) <= 45_000 and binding(part) == row['binding']
        archive.extend(part)
    assert binding(archive) == index['archive'] and len(archive) <= 2 * 1024**2
    files = {}
    with tarfile.open(fileobj=BytesIO(archive),mode='r:xz') as tar:
        for entry in tar:
            path = PurePosixPath(entry.name)
            assert entry.isfile() and entry.size <= 2 * 1024**2
            assert not path.is_absolute() and '..' not in path.parts
            assert entry.name not in files and entry.name in index['files']
            data = tar.extractfile(entry).read()
            assert binding(data) == index['files'][entry.name]
            files[entry.name] = data
    assert files.keys() == index['files'].keys()
    return files


def verify(root):
    files = unpack(root)
    def read(name):
        return json.loads(files[name])
    scoped = read('scoped/result.json')
    native = read('native/native-observations.json')
    suites = read('native/command-suites.json')
    whole = read('whole/result.json')
    assert scoped['source'] == whole['source']
    assert scoped['source']['tree'] == suites['composition']['tree'] == native['composition']['tree']
    assert scoped['exit'] == 0 and whole['exit'] == 137 and not whole['products']
    options = read('scoped/payload313.llbc')['translated']['options']
    assert options['opaque'] == options['include'] == options['exclude'] == []
    assert options['start_from'] == ['crate::admit::typecheck::command_payload_has_declared_fields']
    assert binding(files['scoped/payload313.llbc']) == scoped['input']
    assert files['source.patch'] == (root/'source.patch').read_bytes()
    for name in ('Types.lean','Funs.lean'):
        assert binding(files['scoped/project/Payload313/'+name]) == scoped['products'][name]
    for label, code in (('PayloadContract',0),('payload-fresh-kernel',0),('payload-invalid-proof',1),('PayloadWrongMember',1)):
        result = read(f'scoped/logs/{label}.json')
        assert result['exit'] == code and result['log'] == binding(files[f'scoped/logs/{label}.log'])
    assert b'3 roots' in files['scoped/logs/payload-fresh-kernel.log']
    assert b'5128 declarations' in files['scoped/logs/payload-fresh-kernel.log']
    assert b'exactPayloadAcceptance' in files['scoped/logs/payload-invalid-proof.log']
    assert 'present : field.name ∉ keys'.encode() in files['scoped/logs/PayloadWrongMember.log']
    emitted = files['scoped/project/Payload313/Funs.lean']
    branch = b'    else ok (done false)\n  else ok (done true)'
    assert emitted.count(branch) == 1
    assert files['scoped/project/Payload313/FunsMissingKey.lean'] == emitted.replace(branch, branch.replace(b'done false',b'done true'))
    observations = files['native/variant.log']
    assert native['variant']['log'] == native['baseline']['log'] == binding(observations)
    assert native['executables'][0] != native['executables'][1]
    rows = [json.loads(row) for row in observations.splitlines()]
    assert native['cases'] == len(rows) == 513
    assert rows[-1]['refused'] and 'DUPLICATE_NAME' in rows[-1]['refused']
    expected_cases = {(a,b,c,d) for a in range(8) for b in range(16) for c in (False,True) for d in (False,True)}
    actual_cases = {(row['declaration'],row['payload'],row['reverse'],row['guard']) for row in rows[:-1]}
    assert actual_cases == expected_cases
    count = 0
    for row in rows[:-1]:
        if row['declaration'] == row['payload']:
            assert row['result']['observed']['result'] == 'ALLOW'
            assert len(row['result']['observed']['commands']['intents']) == int(row['guard'])
            count += 1
        else:
            report = json.loads(row['result']['refused'])
            assert report['errors'][0]['code'] == 'COMMAND_PAYLOAD_FIELDS'
    assert native['accepted'] == count == 32
    for name, roles in suites['results'].items():
        assert roles['baseline']['passed'] == roles['variant']['passed']
        for role, result in roles.items():
            assert result['run']['exit'] == 0
            assert result['run']['log'] == binding(files[f'native/{role}-{name}-test.log'])
    passed = sum(roles['variant']['passed'] for roles in suites['results'].values())
    assert passed == 58
    return {'cases':len(rows),'accepted':count,'command_suite_passed':passed}


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).absolute().parent
    print(verify(root))
