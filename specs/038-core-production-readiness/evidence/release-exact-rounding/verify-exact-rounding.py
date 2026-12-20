"""Reproduce the numeric projection and validate the captured native results."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

SOURCE = {'commit': '42003d56d72d38ef83177634b52a956372626cd4',
          'tree': '919aa091db78e3a2331f121c0ccd27f77c0e8010'}
CLI = 'behavior-0.16.0-x86_64-linux-musl'
EARLIER_SHA = 'eb029e24c60a9c2f8fc3bc24a7e78d2459a6c0ae42b4c2891f22038930177eb1'
EXCLUDED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json', 'protected-source'}


def binding(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def load(path):
    return json.loads(path.read_bytes())


def extract(archive, target, manifest):
    seen = set()
    with tarfile.open(archive, 'r:xz') as packed:
        for member in packed:
            relative = Path(member.name)
            assert member.isfile() and not relative.is_absolute() and '..' not in relative.parts
            assert not EXCLUDED.intersection(relative.parts)
            assert member.name not in seen and member.name in manifest['files']
            assert member.size == manifest['files'][member.name]['bytes'] <= 1024**2
            raw = packed.extractfile(member).read()
            assert binding(raw) == manifest['files'][member.name]
            seen.add(member.name)
            path = target / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
    assert seen == manifest['files'].keys()


def compiler_check(native):
    compiler = load(native / 'core-compiler.json')
    control = load(native / 'wrong-rounding-compiler.json')
    extraction = load(native / 'extraction.json')
    for prefix, receipt in (('rounding', compiler), ('wrong-rounding', control)):
        assert receipt['subject'] == SOURCE and receipt['compiler']['exit'] == 0
        log = 'core-compiler.log' if prefix == 'rounding' else 'wrong-rounding.log'
        assert receipt['compiler']['log'] == binding((native / log).read_bytes())
        assert extraction[prefix]['full'] == receipt['intermediate']
        assert extraction[prefix]['selected'] == binding((native / f'{prefix}-native.ir.txt').read_bytes())
    assert control['changed_subject'] != SOURCE
    patch = (native / 'wrong-rounding.patch').read_bytes()
    assert control['patch'] == binding(patch)
    assert [line for line in patch.splitlines() if line.startswith((b'+', b'-'))
            and not line.startswith((b'+++', b'---'))] == [
        b'-                            if fl.is_even() {',
        b'+                            if !fl.is_even() {',
    ]


def numeric_check(target):
    test_dir = target / 'tests'
    native = load(test_dir / 'test-results.json')
    public = load(test_dir / 'public-results.json')
    build = load(test_dir / 'worker-build.json')
    release = load(test_dir / 'release-status.json')
    assert release['source'] == build['source'] == SOURCE and release['status'] == 'passed'
    assert public['product'] == release['artifacts'][CLI] == build['packaged_cli']
    assert public['product']['sha256'] == '98c4982c45909e67a53729183a385c644bc72a8403168a778dafde8e3878bb25'
    assert public['earlier']['sha256'] == EARLIER_SHA
    assert native['worker'] == build['worker'] and build['target'] == 'x86_64-unknown-linux-musl'
    assert build['input'] == binding((test_dir / 'rounding_worker.rs').read_bytes())
    assert set(build['libraries']) == {'behavior_core', 'serde_json'}
    for module, data_dir, result in (('corpus', 'corpus', native), ('public_reads', 'public', public)):
        tests = test_dir / data_dir
        requests = (tests / 'cases.jsonl').read_bytes()
        observations = (tests / 'observations.jsonl').read_bytes()
        assert binding(requests) == result['requests'] and binding(observations) == result['observations']
        arguments = repr((str(tests), module))
        code = ("from importlib import import_module\nfrom pathlib import Path\nimport json\n"
                f"root, module = {arguments}\n"
                "root = Path(root)\n"
                "args = [(root / n).read_bytes() for n in ('cases.jsonl','observations.jsonl')]\n"
                "if module == 'public_reads': args.insert(0, (root / 'program.json').read_bytes())\n"
                "print(json.dumps(import_module(module).replay_observations(*args)))\n")
        replay = subprocess.check_output([sys.executable, '-B', '-c', code], cwd=test_dir, timeout=30)
        assert json.loads(replay) == result['outcomes']
    assert native['outcomes'] == {'VALUE': 1467, 'ExactBound': 222, 'Invalid': 5,
                                  'NotRepresentable': 7, 'Overflow': 284, 'DivisionByZero': 2}
    assert public['outcomes'] == {'VALUE': 270, 'EVALUATION_ERROR': 36}
    return native['outcomes'], public['outcomes']


def verify(archive, manifest, lean):
    assert manifest['source'] == SOURCE and binding(archive.read_bytes()) == manifest['archive']
    with tempfile.TemporaryDirectory(prefix='core-exact-rounding-audit-') as name:
        target = Path(name)
        extract(archive, target, manifest)
        compiler_check(target / 'native')
        direct, public = numeric_check(target)
        checked = subprocess.check_output([sys.executable, '-B', target / 'reproduce.py',
                                           '--lean', lean, '--report', target / 'reproduced.json'],
                                          timeout=150, text=True)
        assert json.loads(checked) == load(target / 'kernel-results.json') == manifest['kernel']
        return {'source': SOURCE, 'direct_outcomes': direct, 'public_outcomes': public, 'kernel': json.loads(checked)}


if __name__ == '__main__':
    assert __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--lean', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.archive, load(args.manifest), args.lean.resolve()), indent=2))
