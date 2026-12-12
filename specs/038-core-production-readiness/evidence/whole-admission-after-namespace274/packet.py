"""Bind the complete admission replay and compare exact diagnostic signatures."""

from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).absolute().parent
OUT = ROOT / 'publication'
SPEC = 'specs/038-core-production-readiness/'
REPORT = 'status-274-whole-admission-after-namespace.md'
EVIDENCE = 'evidence/whole-admission-after-namespace274'
PREVIOUS = 'evidence/whole-admission-replay270/audit.json'
RAW = ('scope.json', 'result.json', 'source-before.json', 'source-after.json',
       'whole-acquisition-receipt.json', 'whole-acquisition.stdout', 'whole-acquisition.stderr',
       'whole274-receipt.json', 'whole274.stdout', 'whole274.stderr', 'run_whole_admission.py', 'packet.py')


def digest(path):
    with path.open('rb') as stream:
        return {'bytes': path.stat().st_size, 'sha256': file_digest(stream, 'sha256').hexdigest()}


def read(name):
    return json.loads((ROOT / name).read_bytes())


def blob(commit, path):
    return subprocess.check_output(['git', '-C', ROOT.parent / 'git', 'cat-file', 'blob',
                                    f'{commit}:{SPEC}{path}'], timeout=30)


def signatures(diagnostics):
    return Counter((row['message'], tuple(row['owners'])) for row in diagnostics['primary_diagnostics'])


def compare(base, parser):
    previous_data = blob(base, PREVIOUS)
    previous = json.loads(previous_data)
    scope, result = read('scope.json'), read('result.json')
    capture, translation = read('whole-acquisition-receipt.json'), read('whole274-receipt.json')
    before, after = read('source-before.json'), read('source-after.json')
    assert scope['source'] == result['source'] == {key: before[key] for key in ('parent_commit', 'tree')}
    assert after == {**scope['source'], 'unchanged': True}
    assert capture['input_tree'] == result['source']['tree']
    assert scope['translator'] == previous['scope']['compiler'] == digest(ROOT / 'translator')
    assert scope['translation_wall_seconds'] == previous['scope']['wall_seconds_limit']
    assert scope['translation_address_bytes'] == previous['scope']['address_bytes_limit']
    assert capture['intermediate'] == result['input'] == digest(ROOT / 'whole274.llbc') == digest(ROOT / 'whole-acquisition.llbc')
    assert not result['products'] and not list((ROOT / 'generated').iterdir())
    assert (capture['exit'], capture['stop'], result['exit'], translation['exit'], translation['stop']) == (0, None, 2, 2, None)
    for stream in ('stdout', 'stderr'):
        assert capture[stream] == digest(ROOT / f'whole-acquisition.{stream}')
        assert translation[stream] == digest(ROOT / f'whole274.{stream}')
    parser.ROOT = ROOT
    observed = parser.diagnostics(parser.clean('whole274.stdout'), parser.clean('whole274.stderr'))
    a, b = signatures(previous['diagnostics']), signatures(observed)
    removed = a-b
    assert not b-a and (sum(a.values()), sum(b.values()), sum(removed.values())) == (71, 61, 10)
    assert all(len(owners) == 1 and 'admit::resolve::declarations::closure#' in owners[0] for _, owners in removed)
    assert not observed['loop_owners'] and not observed['mixed_groups']
    assert observed['terminal_exception'] == previous['diagnostics']['terminal_exception']
    return {'scope': scope, 'result': result, 'diagnostics': observed, 'translation': translation,
            'parent_audit_expected': PREVIOUS, 'parent_audit_sha': digest(root_parent_audit(base)),
            'removed': [{'diagnostic': message, 'owners': list(owners), 'count': count}
                        for (message, owners), count in sorted(removed.items())],
            'added': [], 'raw': {name: digest(ROOT / name) for name in RAW}}


def root_parent_audit(base):
    path = ROOT.parent / 'integrated270/publication/audit.json'
    assert path.read_bytes() == blob(base, PREVIOUS)
    return path


def main(base):
    sys.path.insert(0, str(ROOT.parent / 'integrated269'))
    import summarize
    audit = compare(base,summarize)
    OUT.mkdir(mode=0o700)
    for name in RAW:
        shutil.copyfile(ROOT / name, OUT / name)
    (OUT / 'audit.json').write_text(json.dumps(audit, indent=2) + '\n')
    (OUT / REPORT).write_text(f'''# Stage 274 — Whole admission after ordered namespace validation

Strict acquisition of the whole `admit_wire` root completes on the staged Stage 273 tree `{audit['result']['source']['tree']}`. The replay uses the same translator, address bound and wall bound as Stage 270. It reaches 424 of 586 transparent functions in {audit['translation']['wall_seconds']:.1f} seconds and exits 2 with `CFailure`. It emits zero Lean files. [Audit]({EVIDENCE}/audit.json) · [Raw diagnostics]({EVIDENCE}/whole274.stdout) · [Stage 270 replay](status-270-whole-admission-replay.md)

Comparing each primary diagnostic by message and ordered owners removes exactly the ten previously reported declaration-family closure errors. The other 61 signatures persist, including the remaining `declarations` context join. No new signatures, loop-return errors or mixed declaration groups appear. Thirteen diagnostics still name the recursive wire JSON projection. Twelve identify vector encoding and one identifies map encoding. [Scoped namespace and identifier results](status-273-namespace-and-identifier.md) · [Scope and tool identity]({EVIDENCE}/scope.json)

The full admission proof and the native release qualification of the staged source changes remain open. The qualified release and the p95 acceptance decision remain recorded in the readiness ledger. [Production-readiness ledger](readiness.md)
''')
    marker = '\n## Immediate implementation boundary\n'
    ledger = blob(base,'readiness.md').decode()
    assert ledger.count(marker)==1
    note = ('Stage 274 replays whole admission after the ordered namespace change. The ten named namespace closure errors disappear, '
            f'and the other 61 diagnostic signatures persist. [Whole admission replay]({REPORT})\n')
    (OUT / 'readiness.md').write_text(ledger.replace(marker, '\n' + note + marker))
    print('Stage 274 verified exact replay: 10 prior namespace closure diagnostics removed; 61 persist; 0 added.')


if __name__ == '__main__':
    main(sys.argv[1])
