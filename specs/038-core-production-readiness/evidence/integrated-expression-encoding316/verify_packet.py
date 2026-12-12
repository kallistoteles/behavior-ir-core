"""Verify archived exact expression framing and independently check the expected native hashes."""

from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile


def binding(data):
    return {'bytes': len(data), 'sha256': sha256(data).hexdigest()}


def unpack(root):
    index = json.loads((root/'archive-index.json').read_bytes())
    assert index['format'] == 'core038.expression-encoding316.v1'
    archive = bytearray()
    for number, row in enumerate(index['parts'], 1):
        expected = f'stage316.tar.xz.part{number:02}'
        assert row['name'] == expected
        part = (root/expected).read_bytes()
        assert 0 < len(part) <= 45_000 and binding(part) == row['binding']
        archive.extend(part)
    assert binding(archive) == index['archive'] and len(archive) <= 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=BytesIO(archive),mode='r:xz') as tar:
        for entry in tar:
            path = PurePosixPath(entry.name)
            assert entry.isfile() and entry.size <= 10 * 1024**2
            assert not path.is_absolute() and '..' not in path.parts
            assert entry.name not in files and entry.name in index['files']
            data = tar.extractfile(entry).read()
            assert binding(data) == index['files'][entry.name]
            files[entry.name] = data
    assert files.keys() == index['files'].keys()
    return files


def compute_identities(operator, width, pattern, reverse, rule):
    def hash_body(domain, contents):
        return sha256(domain + b'\0' + contents).digest()
    def string(value):
        return len(value).to_bytes(4,'big') + value
    domain = b'behavior.expr.v1'
    hashes = []
    for position in range(width):
        seed = position + pattern
        referent = hash_body(domain, bytes([1,1,int(seed % 3 == 0)]))
        for _ in range(seed % 4):
            referent = hash_body(domain, b'\x32\x01' + referent)
        hashes.append(referent)
    if reverse:
        hashes.reverse()
    encoded = {'and':b'\x30\x01','or':b'\x31\x01'}[operator] + width.to_bytes(4,'big')
    expr = hash_body(domain, encoded + b''.join(hashes))
    params = b'\x00\x00\x00\x01' + string(b'order') + b'\x00\x30' + string(b'Order')
    declaration = hash_body(b'behavior.derived.v1',bytes([int(rule)]) + params + expr)
    return expr, declaration



def diagnostic_keys(raw):
    log = re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]', '',raw.decode())
    heads = list(re.finditer(r'^\[Error\] (.*)$',log,re.M))
    counts = Counter()
    primary = [entry for entry in heads if not entry[1].startswith('Could not translate the ')]
    for number, entry in enumerate(primary):
        end = primary[number+1].start() if number+1 < len(primary) else len(log)
        owners = tuple(dict.fromkeys(re.findall(r"^Name pattern: '(.*)'$",log[entry.end():end],re.M)))
        assert len(owners) == 1
        counts[entry[1],owners] += 1
    return counts


def verify(root):
    files = unpack(root)
    def read(name):
        return json.loads(files[name])
    scoped = read('scoped/result.json')
    whole = read('whole/result.json')
    native = read('native/native-observations.json')
    full_suite = read('native/full-native-test.json')
    tree = scoped['source']['tree']
    assert scoped['source'] == whole['source'] == read('attempted-boundary/result.json')['source']
    assert tree == native['composition']['tree'] == full_suite['tree']
    assert files['source.patch'] == (root/'source.patch').read_bytes()
    assert scoped['exit'] == read('attempted-boundary/result.json')['exit'] == 0
    assert len(scoped['products']) == 6
    boundary = read('attempted-boundary/result.json')
    assert binding(files['attempted-boundary/encoding316.llbc']) == boundary['input']
    decoded = read('attempted-boundary/encoding316.llbc')['translated']
    assert decoded['options']['opaque'] == ['crate::admit::hash::{crate::admit::hash::Enc}::finish']
    [finish] = [row for row in decoded['fun_decls'] if row and row['item_meta']['name'][-1].get('Ident', [''])[0] == 'finish'
                and {'Ident':['hash', 0]} in row['item_meta']['name']]
    assert finish['item_meta']['opacity'] == 'Transparent' and 'Structured' in finish['body']
    assert binding(files['scoped/hash314.llbc']) == scoped['input']
    for unit in ('Funs.lean','Types.lean'):
        assert binding(files[f'scoped/generated/{unit}']) == scoped['products'][unit]
    assert b'Application type mismatch' in files['scoped/Hash314-Funs.log']
    assert b'DigestUpdate' in files['scoped/Hash314-Funs.log']
    selected = files['proof/project/Encoding316/FramingBodies.lean']
    definitions = re.split(rb'(?=^/-- \[)', selected, flags=re.M)[1:]
    definitions[-1] = definitions[-1][:definitions[-1].rfind(b'end behavior_core')]
    assert len(definitions) == 5
    assert all(scoped_body in files['scoped/generated/Funs.lean'] for scoped_body in definitions)
    for label, code in (('ExpressionEncoding',0),('encoding-fresh-kernel',0),
                        ('encoding-invalid-proof',1),('WrongExpressionEncoding',1)):
        receipt = read(f'proof/logs/{label}.json')
        assert receipt['exit'] == code and receipt['log'] == binding(files[f'proof/logs/{label}.log'])
    assert b'3 roots' in files['proof/logs/encoding-fresh-kernel.log']
    assert b'exactReferenceFrame' in files['proof/logs/encoding-invalid-proof.log']
    assert b'ControlFlow.cont (before, next)' in files['proof/logs/WrongExpressionEncoding.log']
    needle = b'    ok (cont (self1, index1))'
    assert selected.count(needle) == 1
    assert files['proof/project/Encoding316/FramingDropsDigest.lean'] == selected.replace(needle,b'    ok (cont (self, index1))')
    observed = files['native/variant.log']
    assert native['variant']['log'] == native['baseline']['log'] == binding(observed)
    assert native['executables'][0] != native['executables'][1]
    rows = [json.loads(row) for row in observed.splitlines()]
    assert native['cases'] == len(rows) == 192
    names = ('operator','width','pattern','reverse','rule')
    fields = {tuple(row[name] for name in names) for row in rows}
    expected = {(op,width,pattern,reverse,rule) for op in ('and','or') for width in (0,1,2,3,7,16,32,64)
                for pattern in range(3) for reverse in (False,True) for rule in (False,True)}
    assert fields == expected
    admitted = 0
    for row in rows:
        result = row['result']
        if row['width'] < 2:
            assert json.loads(result['refused'])['errors'][0]['code'] == 'DECODE_ERROR'
        else:
            expr, derived = compute_identities(*(row[name] for name in names))
            assert bytes(result['body']) == expr and bytes(result['declaration']) == derived
            assert result['evaluation']['result'] == 'ALLOW'
            admitted += 1
    assert native['accepted'] == admitted == 144
    cargo_log = files['native/full-native-test.log']
    assert binding(cargo_log) == full_suite['run']['log'] and full_suite['run']['exit'] == 0
    totals = re.findall(rb'^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;',cargo_log,re.M)
    assert len(totals) == full_suite['suites'] == 81
    counts = dict(zip(('passed','failed','ignored'),map(sum,zip(*(map(int,row) for row in totals),strict=True)),strict=True))
    assert counts == full_suite['totals'] == {'passed':568,'failed':0,'ignored':2}
    comparison = read('whole/diagnostic-comparison.json')
    assert not whole['products'] and whole['exit'] == 2
    before = diagnostic_keys(files['whole/previous.stdout'])
    after = diagnostic_keys(files['whole/whole315.stdout'])
    assert sum(before.values()) == comparison['previous_count'] == 27
    assert sum(after.values()) == comparison['count'] == len(comparison['diagnostics']) == 23
    assert not (after-before) and not comparison['added']
    assert Counter({(message,tuple(owners)):1 for message,owners in comparison['removed']}) == before-after
    assert all('::admit::hash::' in owners[0] for _,owners in before-after)
    return {'native': counts, 'independent_hashes': admitted, 'diagnostics': comparison['count']}


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).absolute().parent
    print(verify(root))
