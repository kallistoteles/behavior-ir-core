"""Verify the proof archive and repeat its projection and fresh kernel checks."""

import argparse
from hashlib import sha256
import json
import runpy
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

EXCLUDED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json', 'protected-source'}


def binding(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def verify(archive, manifest, lean):
    assert binding(archive.read_bytes()) == manifest['archive']
    seen = set()
    with tempfile.TemporaryDirectory(prefix='core-selective-evaluation-') as name:
        target = Path(name)
        with tarfile.open(archive, 'r:xz') as packed:
            for member in packed:
                relative = Path(member.name)
                assert member.isfile() and not relative.is_absolute() and '..' not in relative.parts
                assert not EXCLUDED.intersection(relative.parts)
                assert member.name not in seen and member.name in manifest['files']
                assert member.size == manifest['files'][member.name]['bytes'] <= 8 * 1024**2
                raw = packed.extractfile(member).read()
                assert binding(raw) == manifest['files'][member.name]
                seen.add(member.name)
                path = target / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
        assert seen == manifest['files'].keys()
        checked = subprocess.check_output([sys.executable, '-B', target / 'reproduce.py',
                                           '--lean', lean, '--report', target / 'reproduced.json'],
                                          timeout=180, text=True)
        assert json.loads(checked) == json.loads((target / 'kernel-results.json').read_bytes()) == manifest['kernel']
        native = json.loads((target / 'native/selective-native.json').read_bytes())
        assert len(native['controls_rejected']) == 7 and native['compiler_bodies'] == 6
        assert native['flags'] == {'and': ['false', 'true'], 'or': ['true', 'false'],
                                   'any': ['true', 'false'], 'all': ['false', 'true']}
        corpus = target / 'tests/corpus'
        receipt = json.loads((corpus / 'receipt.json').read_bytes())
        assert receipt['source'] == manifest['source']
        assert receipt['binary']['sha256'] == '98c4982c45909e67a53729183a385c644bc72a8403168a778dafde8e3878bb25'
        assert receipt['old_binary']['sha256'] == 'eb029e24c60a9c2f8fc3bc24a7e78d2459a6c0ae42b4c2891f22038930177eb1'
        files = {'program': 'program.json', 'cases': 'cases.json', 'observations': 'observations.jsonl'}
        for key, path in files.items():
            assert receipt[key] == binding((corpus / path).read_bytes())
        oracle = runpy.run_path(str(target / 'tests/corpus.py'))
        assert oracle['canonical'](oracle['program']()) == (corpus / 'program.json').read_bytes()
        plan = list(oracle['plan']())
        assert oracle['canonical'](plan) == (corpus / 'cases.json').read_bytes()
        observations = [json.loads(row) for row in (corpus / 'observations.jsonl').read_bytes().splitlines()]
        assert len(plan) == len(observations) == receipt['products'] == 76
        outcomes = {'VALUE': 0, 'EVALUATION_ERROR': 0}
        for index, (expected, row) in enumerate(zip(plan, observations, strict=True)):
            request, value, error, selected, reached = expected
            assert row['index'] == index
            result = row['record']
            assert result['read']['name'] == request['read'] and result['input'] == request['input']
            assert row['candidate'] == row['original'] == binding(oracle['canonical'](result))
            if error is None:
                assert row['exit'] == 0 and result['result'] == 'VALUE' and result['value'] == value
                assert type(result['value']) is type(value)
            else:
                assert row['exit'] != 0 and result['result'] == 'EVALUATION_ERROR'
                diagnostic, = result['reasons']
                assert diagnostic == {'code': 'EVALUATION_ERROR', 'loc': oracle['LOC'], 'message': error}
            direct, fields = oracle['observations'](result)
            assert direct == sorted([['row', field] for field in selected]) and fields == sorted(reached)
            outcomes[result['result']] += 1
        assert outcomes == {'VALUE': 63, 'EVALUATION_ERROR': 13}
        for left, right in zip(observations[40::2], observations[41::2], strict=True):
            assert left['candidate'] == right['candidate']
        compiler = json.loads((target / 'native/core-compiler.json').read_bytes())
        assert compiler['subject'] == manifest['source'] and compiler['compiler']['exit'] == 0
        assert compiler['compiler']['log'] == binding((target / 'native/core-compiler.log').read_bytes())
        control = json.loads((target / 'native/wrong-default-compiler.json').read_bytes())
        assert control['subject'] == manifest['source'] and control['compiler']['exit'] == 0
        assert control['changed_subject'] != control['subject'] and control['intermediate']['bytes'] > 0
        assert control['compiler']['log'] == binding((target / 'native/wrong-default.log').read_bytes())
        patch = (target / 'native/wrong-default.patch').read_bytes()
        assert control['patch'] == binding(patch)
        assert [line for line in patch.splitlines() if line.startswith((b'+', b'-'))
                and not line.startswith((b'+++', b'---'))] == [
            b'-                v => Ok(v),',
            b'+                v => self.eval(d, vals, phase, reads).or(Ok(v)),',
        ]
        extraction = json.loads((target / 'native/wrong-default-extraction.json').read_bytes())
        assert extraction['previous_controller_exit'] == 1 and extraction['compiler_exit'] == 0
        assert extraction['full_intermediate'] == control['intermediate']
        assert extraction['projected_intermediate'] == binding((target / 'native/wrong-default-native.ir.txt').read_bytes())
        return {'source': manifest['source'], 'compiler_functions': native['compiler_bodies'],
                'native_controls': len(native['controls_rejected']), 'read_outcomes': outcomes,
                'kernel': json.loads(checked)}


if __name__ == '__main__':
    assert __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--lean', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.archive, json.loads(args.manifest.read_bytes()), args.lean.resolve()), indent=2))
