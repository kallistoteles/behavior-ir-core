"""Reproduce the compiled reference fold and its public conformance evidence."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tarfile
import tempfile

SOURCE = {'commit': '42003d56d72d38ef83177634b52a956372626cd4',
          'tree': '919aa091db78e3a2331f121c0ccd27f77c0e8010'}
CANDIDATE = '98c4982c45909e67a53729183a385c644bc72a8403168a778dafde8e3878bb25'
PREVIOUS = 'eb029e24c60a9c2f8fc3bc24a7e78d2459a6c0ae42b4c2891f22038930177eb1'
FILES = {
    'reproduce.py', 'kernel-results.json',
    'lean/Kernel.lean', 'lean/Compiled.lean', 'lean/Fold.lean',
    'native/check_fold.py', 'native/verify_memory_creation.py', 'native/verify_writer_ir.py',
    'native/fold-enum.rs', 'native/fold.ir.txt', 'native/changed-fold.ir.txt',
    'native/core-compiler.json', 'native/core-compiler.log',
    'native/wrong-integer-fold-sum.patch', 'native/wrong-integer-fold-sum.log',
    'native/wrong-integer-fold-sum-compiler.json', 'native/extraction.json',
    'tests/corpus.py', 'tests/cases.jsonl', 'tests/observations.jsonl', 'tests/results.json',
    'tests/program-0.7.json', 'tests/program-0.8.json', 'tests/release-status.json',
}


def binding(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def load(path):
    return json.loads(path.read_bytes())


def extract(archive, manifest, directory):
    members = manifest['files']
    assert set(members) == FILES
    seen = set()
    with tarfile.open(archive, 'r:xz') as packed:
        for member in packed:
            name = member.name
            assert member.isfile() and name in FILES and name not in seen
            assert member.size == members[name]['bytes'] <= 2 * 1024**2
            raw = packed.extractfile(member).read()
            assert binding(raw) == members[name]
            path = directory / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            seen.add(name)
    assert seen == FILES


def receipts(native):
    compiler = load(native / 'core-compiler.json')
    control = load(native / 'wrong-integer-fold-sum-compiler.json')
    extraction = load(native / 'extraction.json')
    for key, receipt, log in (
            ('fold', compiler, 'core-compiler.log'),
            ('changed-fold', control, 'wrong-integer-fold-sum.log')):
        assert receipt['subject'] == SOURCE and receipt['compiler']['exit'] == 0
        assert receipt['compiler']['log'] == binding((native / log).read_bytes())
        assert extraction[key]['full'] == receipt['intermediate']
        assert extraction[key]['selected'] == binding((native / f'{key}.ir.txt').read_bytes())
    assert extraction['fold_enum'] == binding((native / 'fold-enum.rs').read_bytes())
    assert control['changed_subject'] != SOURCE
    patch = (native / 'wrong-integer-fold-sum.patch').read_bytes()
    assert control['patch'] == binding(patch)
    edits = [line for line in patch.splitlines() if line.startswith((b'+', b'-'))
             and not line.startswith((b'+++', b'---'))]
    assert edits == [b'-                        int_acc = int_acc.checked_add(i).ok_or_else(|| {',
                     b'+                        int_acc = int_acc.checked_sub(i).ok_or_else(|| {']


def tests(directory):
    corpus = runpy.run_path(str(directory / 'corpus.py'))
    release = load(directory / 'release-status.json')
    assert release['source'] == SOURCE and release['status'] == 'passed'
    for version in ('0.7', '0.8'):
        assert (directory / f'program-{version}.json').read_bytes() == corpus['canonical'](corpus['program'](version))
    cases = corpus['plan']()
    assert (directory / 'cases.jsonl').read_bytes() == corpus['jsonl'](cases)
    observations = (directory / 'observations.jsonl').read_bytes()
    result = load(directory / 'results.json')
    assert result['candidate']['sha256'] == CANDIDATE and result['previous']['sha256'] == PREVIOUS
    assert result['observations'] == corpus['binding'](observations)
    assert result['outcomes'] == corpus['review'](observations)
    totals = {}
    for case, count in result['outcomes'].items():
        outcome = case.rsplit('/', 1)[1]
        totals[outcome] = totals.get(outcome, 0) + count
    return {'exact_public_records': len(cases), 'outcomes': totals}


def verify(archive, manifest, lean):
    assert manifest['source'] == SOURCE and manifest['archive'] == binding(archive.read_bytes())
    with tempfile.TemporaryDirectory(prefix='core-query-fold-audit-') as name:
        target = Path(name)
        extract(archive, manifest, target)
        receipts(target / 'native')
        corpus = tests(target / 'tests')
        p = subprocess.run([sys.executable, '-B', target / 'reproduce.py', '--lean', lean],
                           stdin=subprocess.DEVNULL, capture_output=True, check=True, timeout=160)
        kernel = json.loads(p.stdout)
        assert kernel == manifest['kernel'] == load(target / 'kernel-results.json')
    return {'source': SOURCE, **corpus, 'kernel': kernel, 'verified_archive_members': len(FILES)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--lean', type=Path, required=True)
    args = parser.parse_args()
    assert __debug__
    print(json.dumps(verify(args.archive, load(args.manifest), args.lean.resolve()), indent=2))
