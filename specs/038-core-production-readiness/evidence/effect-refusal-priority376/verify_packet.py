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
    assert index["format"] == "core038.effect-refusal-priority376.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage376.tar.xz.part{number:02}"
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

    core = read('release-effect-result.json')
    assert core['exit'] == 0 and core['source']['tree'] == 'c3d819ec9b3b91626dccdcb58bcc9005878cf9eb'
    assert core['source']['parent_commit'] == 'ae316a7ae4d1e1a6d19cdbce369498aabdff9095'
    assert core['products']['Funs.lean'] == binding(files['project/Effect366/Funs.lean'])
    for module in ('EffectPriorityInterfaces','EffectLookupModel','EffectPriority','EffectPriorityAxioms','WrongEffectPriority'):
        stamp=read(f'logs/{module}.json')
        assert stamp['exit'] == int(module.startswith('Wrong'))
        assert stamp['source'] == binding(files[f'project/{module}.lean'])
        assert stamp['log'] == binding(files[f'logs/{module}.log'])
    fresh=files['logs/priority-fresh-kernel.log']
    corrupted=files['logs/priority-substituted-proof.log']
    for name,log,exit in [('priority-fresh-kernel',fresh,0),('priority-substituted-proof',corrupted,1)]:
        stamp=read(f'logs/{name}.json')
        assert stamp['exit']==exit and stamp['log']==binding(log) and b'sorryAx' not in log
    assert b'Fresh default kernel accepted 3 roots' in fresh
    assert b'(kernel) declaration type mismatch' in corrupted
    assert b'alloc.fmt.format' in fresh and b'alloc.collections.btree.map.BTreeMap.get' in fresh
    negative=files['logs/WrongEffectPriority.log']
    assert b'unsolved goals' in negative and b'EFFECT_ON_READONLY' in negative and b'RESERVED_NAME' in negative
    good=files['project/EffectPriority.lean']
    bad=files['project/WrongEffectPriority.lean']
    assert good.replace(b'namespace EffectPriority',b'namespace WrongEffectPriority').replace(
        b'end EffectPriority',b'end WrongEffectPriority').replace(
        b'    | _ => .refusal (toStr "EFFECT_ON_READONLY")',
        b'    | _ => .refusal (toStr "RESERVED_NAME")') == bad
    formatting = files['logs/EffectPriorityInterfaces.log']
    assert b'fun {T} _DisplayInst x => ok ()' in formatting and b'fun {N M} x x_1 => ok ()' in formatting
    assert b'def Aeneas.Std.core.fmt.Arguments : Type :=\nUnit' in formatting
    return {'fresh_lean_roots':3, 'negative_controls':2, 'selected_type_and_refusal_code':True,
            'exact_formatted_diagnostic_text':'open'}


if __name__ == '__main__':
    print(verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).absolute().parent))
