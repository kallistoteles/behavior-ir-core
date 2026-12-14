"""Verify the checked-module preimage proofs and public digest observations."""

import base64
import hashlib
import io
import json
from pathlib import Path
import re
import tarfile


ROOT = Path(__file__).resolve().parent
CURRENT = 'f991097c41674442399c5141b2b660d536ddb47b'
PRIOR = 'f646996202fba15a451e0096356b3363f5747e93'
DIRECT = 'DirectCheckedModuleIdentity664'
BYTES = 'DirectCheckedModuleIdentityBytes664'
RANKS = {label: rank for rank, label in enumerate(
    ('enum', 'nominal', 'entity', 'derived', 'invariant', 'action', 'constraint', 'read', 'command'), 1)}

def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def members():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.checked-module-preimage665.v1"
    parts = []
    for row in index["parts"]:
        assert re.fullmatch(r"stage665\.tar\.xz\.part\d\d", row["name"])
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


def encoding_input(raw, subject, name, suffix, end):
    solve = json.loads(raw('result' + suffix + '.json'))
    scope = json.loads(raw('scope' + suffix + '.json'))
    capture = json.loads(raw(name + '-receipt.json'))
    translate = json.loads(raw('Direct' + name + '-receipt.json'))
    assert solve['trial'] == scope['trial'] == subject
    assert capture['input_tree'] == CURRENT and capture['exit'] == 0
    assert solve['exit'] == translate['exit'] == end
    assert solve['ir'] == capture['intermediate'] == binding(raw(name + '.llbc'))
    for stream in ('stdout', 'stderr'):
        assert translate[stream] == binding(raw(f'Direct{name}.{stream}'))
    ir = json.loads(raw(name + '.llbc'))
    assert not ir['has_errors']
    options = ir['translated']['options']
    owner = ['crate::admit::hash::module_v2' if end == 0 else 'crate::admit::hash::module']
    assert scope['start_from'] == options['start_from'] == owner
    assert scope['opaque'] == options['opaque'] == ['crate::admit::hash::sha256_chunks']
    assert not any(options[name] for name in ('no_typecheck', 'no_normalize', 'skip_borrowck'))
    for path, receipt in scope['exact_sources'].items():
        data = raw('source/' + path)
        assert receipt == {'blob': blob(data), 'binding': binding(data)}
        [entry] = [row for row in ir['translated']['files'] if row and row['crate_name'] == 'behavior_core'
                   and row['name'].get('Local') == path]
        assert entry['contents'].encode() == data
    for path, expected in solve['products'].items():
        assert expected == binding(raw('generated/' + path))
    if end == 2:
        assert solve['products'] == {} and b"item 'len'" in raw('Direct' + name + '.stdout')
        assert b'ExactSizeIterator' in raw('Direct' + name + '.stdout')


def definition(text, keyword, name):
    pattern = rf'^{keyword} {re.escape(name)}(?=\s)\s*.*?(?=\n\n)'
    [found] = re.findall(pattern, text, re.M | re.S)
    return found


def verify_binding(raw, prior):
    mount = json.loads(raw('lean/module-hash-mount.json'))
    assert mount['models'] == ['U32.Insts.CoreConvertTryFromU64TryFromIntError.try_from',
        'U64.Insts.CoreConvertTryFromUsizeTryFromIntError.try_from', 'core.str.Str.len', 'core.str.Str.as_bytes']
    types = {
        'axiom alloc.collections.btree.map.BTreeMap (K : Type _) (V : Type _) (A :\n  Type _) : Type':
            'structure alloc.collections.btree.map.BTreeMap (K : Type u) (V : Type v) (A : Type w) where\n'
            '  entries : List (K × V)',
        'axiom alloc.collections.btree.map.Iter (K : Type _) (V : Type _) : Type':
            'structure alloc.collections.btree.map.Iter (K : Type u) (V : Type v) where\n'
            '  remaining : List (K × V)',
    }
    for name in ('TypesExternal', 'Types', 'FunsExternal', 'Funs'):
        filename = name + ('_Template' if name.endswith('External') else '') + '.lean'
        original = raw('generated/' + filename).decode()
        first = raw(f'lean/project/{DIRECT}/{name}.lean')
        if name == 'TypesExternal':
            for left, right in types.items():
                assert original.count(left) == 1
                original = original.replace(left, right)
        assert first.decode() == original
        transformed = raw(f'lean/project/{BYTES}/{name}.lean')
        expected = first.decode().replace(DIRECT, BYTES)
        if name == 'FunsExternal':
            for symbol in mount['models']:
                axiom = definition(prior('generated/FunsExternal_Template.lean').decode(), 'axiom', symbol)
                implementation = definition(prior('lean/project/DirectCommandEmission639/FunsExternal.lean').decode(), 'def', symbol)
                assert definition(expected, 'axiom', symbol) == axiom
                expected = expected.replace(axiom, implementation)
        assert transformed.decode() == expected
        assert mount['modules'][name] == {'input': binding(first), 'bound': binding(transformed)}
        verify_compile(raw, 'checked-module-bytes-' + name, transformed)
    old = prior('lean/project/CheckedFraming.lean')
    mounted = raw('lean/project/ModuleHashFraming.lean')
    assert mounted == old.replace(b'DirectCommandEmission639', BYTES.encode()).replace(b'namespace CheckedFraming', b'namespace ModuleHashFraming').replace(b'end CheckedFraming', b'end ModuleHashFraming')
    assert raw('lean/project/CheckedModuleIdentityForBytes.lean') == raw('lean/project/CheckedModuleIdentity.lean').replace(DIRECT.encode(), BYTES.encode())
    for label, module in (('checked-module-bytes-sequence', 'CheckedModuleIdentityForBytes'),
                          ('checked-module-bytes-primitives', 'ModuleHashFraming'),
                          ('module-hash-v2-count-result-normalized', 'ModuleHashBytes'),
                          ('ModuleHashByteChecks', 'ModuleHashByteChecks')):
        verify_compile(raw, label, raw(f'lean/project/{module}.lean'))
    roots = json.loads(raw('lean/module-hash-bytes-axioms.json'))
    assert set(roots) == {'CheckedModuleIdentity.exactRows', 'CheckedModuleIdentity.exactModuleIdentity',
        'ModuleHashFraming.appendsCheckedCount', 'ModuleHashFraming.appendsTextAfterCount',
        *(f'ModuleHashBytes.{name}' for name in ('entryUsesUtf8', 'exactEntry', 'exactEncodedRows', 'exactCheckedPreimage',
            'exactCountRefusal', 'exactTextRefusal', 'rejectsOversizedTable'))}
    allowed = {'Classical.choice', 'Quot.sound', 'propext'}
    for name in ('TypesExternal', 'FunsExternal'):
        allowed.update(re.findall(r'^axiom\s+([\w.]+)', raw(f'lean/project/{BYTES}/{name}.lean').decode(), re.M))
    closure = set(json.loads(raw('lean/module-hash-bytes-kernel-axioms.json'))['closure'])
    assert set().union(*(set(row) for row in roots.values())) <= closure <= allowed and 'sorryAx' not in closure
    for label, code, marker in (
        ('module-hash-bytes-kernel', 0, 'Fresh default kernel accepted 11 roots'),
        ('module-hash-bytes-invalid-proof', 1, "declaration type mismatch, 'ModuleHashBytes.exactCheckedPreimage'"),
    ):
        receipt = json.loads(raw(f'lean/logs/{label}.json'))
        log = raw(f'lean/logs/{label}.log')
        assert receipt['exit'] == code and receipt['log'] == binding(log) and marker.encode() in log


def verify_compile(raw, label, source):
    receipt = json.loads(raw(f'lean/logs/{label}.json'))
    assert receipt['exit'] == 0 and receipt['source'] == binding(source)
    assert receipt['log'] == binding(raw(f'lean/logs/{label}.log'))


def text(label):
    data = label.encode('utf-8')
    return len(data).to_bytes(4, 'big') + data


def digest(rows, checked):
    prefix = b'behavior.module.v2\0' + text('0.8') if checked else b'behavior.module.v1\0'
    body = len(rows).to_bytes(4, 'big')
    for tag, label, content in sorted(rows, key=lambda row: (row[0], row[1].encode('utf-8'))):
        assert 1 <= tag <= 9 and len(content) == 32
        body += bytes([tag]) + text(label) + content
    return prefix + body, 'sha256:' + hashlib.sha256(prefix + body).hexdigest()


def verify_native(raw, corpus):
    emitted = json.loads(raw('directed-typed-module/result.json'))
    reports = json.loads(raw('directed-typed-module/reports.json'))
    bytes_report = json.loads(raw('public-module-preimages.json'))
    assert emitted['runs']['after'] == bytes_report['native'] and bytes_report['native']['tree'] == CURRENT
    assert emitted['projection'] == bytes_report['reports'] == binding(raw('directed-typed-module/reports.json'))
    assert emitted['original']['corpus'] == bytes_report['inputs'] == binding(corpus)
    assert len(reports) == emitted['modules'] == bytes_report['cases'] == 35
    profiles = {'Legacy': 0, 'CommandIntents': 0}
    assert sum(len(row['items']) for row in reports.values()) == emitted['items'] == 474
    for case in json.loads(corpus):
        report = reports[case['path']]
        version = json.loads(case['text'])['ir_version']
        checked = version == '0.8'
        profile = 'CommandIntents' if checked else 'Legacy'
        profiles[profile] += 1
        rows = []
        for key, value in report['items'].items():
            kind, label = key.split(':', 1)
            domain, encoded = value.split(':', 1)
            assert domain == 'sha256'
            rows.append((RANKS[kind], label, bytes.fromhex(encoded)))
        expected, sha = digest(rows, checked)
        row = bytes_report['expected'][case['path']]
        assert row == {'profile': profile, 'wire_version': version, 'items': len(rows),
                       'preimage_base64': base64.b64encode(expected).decode('ascii'), 'digest': sha}
        assert sha == report['behavior_version']
    assert profiles == bytes_report['by_profile'] == {'Legacy': 25, 'CommandIntents': 10}
    folder = 'directed-legacy-module/'
    legacy = json.loads(raw(folder + 'result.json'))
    legacy_inputs = raw(folder + 'corpus.json')
    predicted = raw(folder + 'expected.json')
    observed = raw(folder + 'after.jsonl')
    assert observed == raw(folder + 'before.jsonl')
    assert legacy['inputs'] == binding(legacy_inputs) and legacy['expected'] == binding(predicted)
    assert legacy['runs']['before']['subject']['tree'] == PRIOR and legacy['runs']['after']['subject']['tree'] == CURRENT
    assert legacy['runs']['before']['executable'] != legacy['runs']['after']['executable']
    assert all(row['run']['exit'] == row['link']['exit'] == 0 and row['run']['log'] == binding(observed)
               for row in legacy['runs'].values())
    fixtures = json.loads(legacy_inputs)
    assert len(fixtures) == legacy['cases'] == 19
    assert sum(len(entries) for _, entries in fixtures) == legacy['rows']
    for (label, entries), want, line in zip(fixtures, json.loads(predicted), observed.splitlines(), strict=True):
        rows = [(tag, name, bytes(raw_digest)) for tag, name, raw_digest in entries]
        canon = {(tag, name): number for tag, name, number in rows}
        legacy_sha = digest(rows, False)[1]
        map_sha = digest([(tag, name, number) for (tag, name), number in canon.items()], False)[1]
        assert want == json.loads(line) == {'label': label, 'generic': legacy_sha, 'map': map_sha}


def main():
    files = members()
    current = lambda path: files['current/' + path]
    prior = lambda path: files['framing/' + path]
    archived = files['previous/archive-index.json']
    assert blob(archived) == '0109016b3d49f8db598b98104ea342385afacf9a'
    reference = json.loads(archived)['files']
    for path in ('subject.json', 'directed-typed-module/reports.json', 'directed-typed-module/result.json',
                 'source/crates/behavior-core/src/admit/hash.rs', 'source/crates/behavior-core/src/semantic/module.rs'):
        assert reference['current/' + path] == binding(current(path))
    framing = prior('archive-index.json')
    assert blob(framing) == 'a9e0e34a17cc61cf893c4ebb9a59dac489af7118'
    older = json.loads(framing)['files']
    for path in ('generated/FunsExternal_Template.lean', 'lean/project/CheckedFraming.lean',
                 'lean/project/DirectCommandEmission639/FunsExternal.lean'):
        archived_path = ('proof/' + path.removeprefix('lean/') if path.startswith('lean/') else 'framing/' + path)
        assert older[archived_path] == binding(prior(path))
    subject = json.loads(current('subject.json'))
    assert subject['tree'] == CURRENT
    encoding_input(current, subject, 'CheckedModuleIdentity664', '', 0)
    encoding_input(current, subject, 'LegacyModuleIdentity664', '-legacy-identity', 2)
    verify_binding(current, prior)
    verify_native(current, files['oracle/typed-module-corpus.json'])
    print('Verified 11 fresh checked-module roots, 35 public preimages and 19 legacy fixture pairs.')


if __name__ == '__main__':
    main()
