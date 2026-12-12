"""Verify the frozen Rust inputs, native comparisons, translator trials and Lean diagnostics."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile


def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def unpack(root):
    index = json.loads((root / "archive-index.json").read_bytes())
    assert index["format"] == "core038.release-effect-lookup372.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage372.tar.xz.part{number:02}"
        part = (root / item["name"]).read_bytes()
        assert 0 < len(part) <= 45_000 and binding(part) == item["binding"]
        payload.extend(part)
    assert binding(payload) == index["archive"] and len(payload) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=BytesIO(payload), mode="r:xz") as archive:
        for member in archive:
            path = PurePosixPath(member.name)
            assert member.isfile() and member.size <= 32 * 1024**2
            assert not path.is_absolute() and ".." not in path.parts
            assert member.name not in files and member.name in index["files"]
            files[member.name] = archive.extractfile(member).read()
            assert binding(files[member.name]) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files


def verify(root):
    files = unpack(root)

    def read(name):
        return json.loads(files[name])

    frozen = read('native/effect-native-result.json')
    assert frozen['exact_observations'] == 768
    assert frozen['composition']['release_tree'] == read('first/composition.json')['parent_tree']
    expected = read('native/effect-expectations.json')
    assert expected == frozen['targeted_expected_codes'] and len(expected) == 8
    assert expected['unknown-param-before-id'] == 'UNKNOWN_PARAM'
    assert expected['readonly-before-id'] == 'EFFECT_ON_READONLY'
    assert expected['valid-effect'] is None
    a, b = [frozen['observations'][arm] for arm in ('reference','candidate')]
    assert a['library'] != b['library'] and a['admission']['executable'] != b['admission']['executable']
    assert a['arguments']['run']['log'] == b['arguments']['run']['log'] and a['arguments']['cases'] == b['arguments']['cases'] == 46
    for label, count in [('admission202',202),('graphs512',512),('effect8',8)]:
        left,right = [arm['admission']['matrices'][label] for arm in (a,b)]
        assert left['cases'] == right['cases'] == count
        assert left['run']['exit'] == right['run']['exit'] == 0
        assert left['run']['log'] == right['run']['log']
    for arm,log in [(a,'reference'),(b,'candidate')]:
        assert arm['build']['log'] == binding(files[f'native/{log}-native-build.log'])
        commands = [json.loads(line) for line in files[f'native/{log}-native-build.log'].splitlines() if line.startswith(b'{')]
        [actual] = [row for row in commands if row.get('reason') == 'compiler-artifact' and
            row['target']['name'] == 'behavior_core' and any(name.endswith('.rlib') for name in row['filenames'])]
        assert actual['fresh'] is False
        effect = files[f'native/{log}-effect8.log']
        assert arm['admission']['matrices']['effect8']['run']['log'] == binding(effect)
        for line in effect.splitlines():
            observed = json.loads(line)
            codes = [item['code'] for item in json.loads(observed['text_admission']['report']).get('errors',[])]
            assert (codes[0] if codes else None) == expected[observed['path']]
    invalid = read('invalid-shared-target.json')
    assert invalid['candidate']['fresh'] and not invalid['reference']['fresh']
    assert invalid['candidate']['library_filenames'] == invalid['reference']['library_filenames']

    first, second, complete = [read(folder+'/result.json') for folder in ('first','indexed','release')]
    assert first['exit'] == second['exit'] == 2 and not first['products'] and not second['products']
    assert b'higher-ranked lifetime to a free lifetime' in files['first/effect360.stdout']
    assert b'PureMicroPassesGeneral.ml, line 2300' in files['indexed/effect363.stdout']
    assert complete['exit'] == 0 and complete['source']['tree'] == frozen['composition']['tree']
    assert b'def admit.typecheck.effect_target\n' in files['release/generated/Funs.lean']
    for name,pin in complete['products'].items():
        assert pin == binding(files['release/generated/'+name])
    for name in ('TypesExternal','Types','FunsExternal','Funs'):
        stamp = read(f'lean/logs/Effect366-{name}.json')
        assert stamp['exit'] == 0 and stamp['source'] == binding(files[f'lean/project/Effect366/{name}.lean'])
    for name in ('Types','Funs'):
        assert files[f'lean/project/Effect366/{name}.lean'] == files[f'release/generated/{name}.lean']

    for name in ('EffectOrderedScan','EffectClone','EffectProofAxioms','WrongEffectOrderedScan'):
        stamp = read(f'proof/logs/{name}.json')
        assert stamp['exit'] == int(name.startswith('Wrong'))
        assert stamp['source'] == binding(files[f'proof/project/{name}.lean'])
        assert stamp['log'] == binding(files[f'proof/logs/{name}.log'])
    controls=(('effect-fresh-kernel',0,b'Fresh default kernel accepted 4 roots'),
              ('effect-substituted-proof',1,b'(kernel) declaration type mismatch'))
    for name,expected,marker in controls:
        stamp=read(f'proof/logs/{name}.json')
        log=files[f'proof/logs/{name}.log']
        assert stamp['exit']==expected and stamp['log']==binding(log) and marker in log
        assert b'sorryAx' not in log
    assert b'Selected closure contained 4842 declarations' in files['proof/logs/effect-fresh-kernel.log']
    bad=files['proof/logs/WrongEffectOrderedScan.log']
    assert b'Type mismatch' in bad and b'!compare' in bad and b'FirstAt' in bad

    upstream = read('upstream/upstream-match.json')
    assert upstream['upstream'] == 'b89ab1eb38812ae8d668fae9974bbb92ca3eb37f'
    assert len(upstream['files']) == 5
    for row in upstream['files']:
        assert row['identical'] and row['local_sha256'] == row['upstream_sha256']
        assert row['upstream_sha256'] == binding(files['upstream/'+PurePosixPath(row['source']).name])['sha256']
    return {'native_exact_observations':768,'targeted_priority_cases':8,'actual_effect_translation':True,
            'lean_generated_modules_checked':4,'fresh_lean_roots':4,'upstream_diagnostic_files_identical':5}


if __name__ == '__main__':
    print(verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).absolute().parent))
