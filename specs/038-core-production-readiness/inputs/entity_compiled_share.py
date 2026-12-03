"""Share exact closed compiler caches only; preserve every proof/failure byte."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from endpoint_baseline import executable_digest
from phase_profile_logic import require_closed


def load(path):
    return json.loads(read(guarded(path)))


def digest(path):
    return executable_digest(path) if path.name == 'kernel-literal-replay' else hashlib.sha256(read(path)).hexdigest()


label = sys.argv[1]
assert len(sys.argv) == 2 and re.fullmatch('[a-z0-9-]+', label)
assert not guarded(P / 'active-tree.json').exists()
policy = load(F / 'inputs' / ('compiled-share-' + label + '.json'))
assert set(policy) in [{'label', 'subjects'}, {'label', 'subjects', 'work_group'}] and policy['label'] == label
work_group = policy.get('work_group', 'entity-construction-checks')
assert work_group in ['entity-construction-checks', 'registry-construction-checks', 'command-scalar-proofs', 'command-construction-proofs']
require_closed(load(F / 'evidence/declaration-validation-proof001/receipt.json'),
               load(F / 'evidence/declaration-validation-proof001-source-after.json'), {0})
common = guarded(P / 'declaration-validation-checks/eval054proof001/compiled')
require_closed(load(F / 'evidence/entity-construction-proof003/receipt.json'),
               load(F / 'evidence/entity-construction-proof003-source-after.json'), {0})
entity_common = guarded(P / 'entity-construction-checks/entity056proof003/compiled')
require_closed(load(F / 'evidence/registry-construction-proof001/receipt.json'),
               load(F / 'evidence/registry-construction-proof001-source-after.json'), {0})
registry_common = guarded(P / 'registry-construction-checks/registry057proof001/compiled')
require_closed(load(F / 'evidence/command-scalar-proof002/receipt.json'),
               load(F / 'evidence/command-scalar-proof002-source-after.json'), {0})
scalar_common = guarded(P / 'command-scalar-proofs/command058proof002/compiled')
require_closed(load(F / 'evidence/admitted-schema-proof003/receipt.json'),
               load(F / 'evidence/admitted-schema-proof003-source-after.json'), {0})
schema_common = guarded(P / 'registry-construction-checks/schema060proof003/compiled')
require_closed(load(F / 'evidence/declared-expression-proof001/receipt.json'),
               load(F / 'evidence/declared-expression-proof001-source-after.json'), {0})
expression_common = guarded(P / 'registry-construction-checks/decl061proof001/compiled')
checker = guarded(P / 'evaluation-typing-checks/eval052axiom002/compiled/kernel-literal-replay')
require_closed(load(F / 'evidence/evaluation-typing-axiom002/receipt.json'),
               load(F / 'evidence/evaluation-typing-axiom002-source-after.json'), {1})
rows, statuses = [], []
for run, name in policy['subjects']:
    assert re.fullmatch('[a-z0-9-]+', run) and name.isalnum()
    receipt = load(F / 'evidence' / run / 'receipt.json')
    after = load(F / 'evidence' / (run + '-source-after.json'))
    assert receipt['tree_empty'] and receipt['group_empty'] and after['source_unchanged']
    if name not in receipt['argv']:
        assert work_group != 'command-scalar-proofs'
        registry_group = work_group == 'registry-construction-checks'
        command_group = work_group == 'command-construction-proofs'
        controller = str(F / ('inputs/command_construction_controls.py' if command_group else
                              'inputs/registry_construction_controls.py' if registry_group else 'inputs/entity_construction_controls.py'))
        assert controller in receipt['argv'] and run.startswith('command-construction-controls' if command_group else
                                                               'registry-construction-controls' if registry_group else 'entity-construction-controls')
        position = receipt['argv'].index(controller)
        stage_name = receipt['argv'][position + 1] if len(receipt['argv']) > position + 1 else 'entity-construction-controls001'
        assert stage_name.replace('-', '').isalnum()
        assert read(P / stage_name / 'controller.py') == read(Path(controller))
        if command_group:
            from command_construction_controls import CASES
        elif registry_group:
            from registry_construction_controls import CASES
        else:
            from entity_construction_controls import CASES
        matching = [(case, base) for case, base, _ in CASES if name[:-3] == base[:-3] and name[-3:].isdigit()]
        assert len(matching) == 1
        assert load(P / work_group / name / 'subject.json')['case'] == matching[0][0]
        if command_group:
            assert len(receipt['argv']) == position + 4
            stage = load(P / stage_name / 'result.json')
            selected = [row for row in stage['controls'] if row['work'] == name]
            assert stage['complete'] and len(selected) == 1 and selected[0]['case'] == matching[0][0]
            command = load(P / stage_name / (matching[0][0] + '.command.json'))
            assert command == {key: selected[0][key] for key in ['case', 'work', 'argv', 'exit_code', 'required_rejection']}
            assert command['exit_code'] == 1 and command['argv'][3:] == [name, 'audit' if matching[0][0] in ['weak-root', 'axiom-root'] else 'smoke', matching[0][0]]
    assert receipt['exit_code'] in [0, 1, -9] and receipt['stop_reason'] in [None, 'CacheGrowthLimit']
    assert not receipt['leftovers_killed'] or (receipt['exit_code'] == -9 and receipt['stop_reason'] == 'CacheGrowthLimit')
    statuses.append(dict(run=run, **{key: receipt[key] for key in ['exit_code', 'stop_reason', 'leftovers_killed']}))
    compiled = guarded(P / work_group / name / 'compiled')
    for directory, dirs, names in os.walk(compiled, followlinks=False):
        dirs[:] = sorted(n for n in dirs if n not in ['parameters.bin', 'compression_prover_key.bin'])
        for filename in sorted(names):
            if filename in ['parameters.bin', 'compression_prover_key.bin']:
                continue
            path = guarded(Path(directory) / filename)
            before = path.lstat()
            assert stat.S_ISREG(before.st_mode) and before.st_uid == os.getuid()
            if before.st_nlink != 1:
                continue
            candidate = checker if filename == 'kernel-literal-replay' else guarded(common / path.relative_to(compiled))
            if not candidate.exists() and filename != 'kernel-literal-replay':
                candidate = guarded(entity_common / path.relative_to(compiled))
            if not candidate.exists() and filename != 'kernel-literal-replay':
                candidate = guarded(registry_common / path.relative_to(compiled))
            if not candidate.exists() and filename != 'kernel-literal-replay':
                candidate = guarded(scalar_common / path.relative_to(compiled))
            if not candidate.exists() and filename != 'kernel-literal-replay':
                candidate = guarded(schema_common / path.relative_to(compiled))
            if not candidate.exists() and filename != 'kernel-literal-replay':
                candidate = guarded(expression_common / path.relative_to(compiled))
            if not candidate.exists() or candidate == path:
                continue
            retained = candidate.lstat()
            if (retained.st_size, stat.S_IMODE(retained.st_mode), retained.st_uid, retained.st_gid, retained.st_dev) != (before.st_size, stat.S_IMODE(before.st_mode), before.st_uid, before.st_gid, before.st_dev):
                continue
            if digest(path) != digest(candidate):
                continue
            rows.append(dict(path=str(path), canonical=str(candidate), bytes=before.st_size,
                             sha256=digest(path), mode=stat.S_IMODE(before.st_mode), uid=before.st_uid, gid=before.st_gid,
                             inode=before.st_ino, device=before.st_dev, atime_ns=before.st_atime_ns, mtime_ns=before.st_mtime_ns))
plan = guarded(F / 'evidence' / (label + '-plan.json'))
assert not plan.exists()
plan.write_text(json.dumps(dict(rows=rows, statuses=statuses,
    scope='Only individually terminal owned compiled caches whose full bytes/mode/ownership equal a closed canonical cache. All raw paths, bytes, original statuses and metadata ledgers remain. Restore independent copies and recorded per-path times before a historical consumer needing mutation or original timestamps. Cache-limited runs qualify only for cache preservation, never proof acceptance.'), indent=2) + '\n')
for row in rows:
    path, canonical = guarded(Path(row['path'])), guarded(Path(row['canonical']))
    assert path.lstat().st_nlink == 1 and path.lstat().st_ino == row['inode']
    assert digest(path) == digest(canonical) == row['sha256']
    temporary = guarded(path.with_name(label + '.tmp'))
    assert not temporary.exists()
    os.link(canonical, temporary)
    os.replace(temporary, path)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
for row in rows:
    path, canonical = Path(row['path']), Path(row['canonical'])
    assert path.lstat().st_ino == canonical.lstat().st_ino and digest(path) == row['sha256']
result = dict(files=len(rows), unique_apparent_bytes_reclaimed=sum(row['bytes'] for row in rows),
              all_raw_paths_and_bytes_preserved=True, validation_acceptance=False)
guarded(F / 'evidence' / (label + '-result.json')).write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
