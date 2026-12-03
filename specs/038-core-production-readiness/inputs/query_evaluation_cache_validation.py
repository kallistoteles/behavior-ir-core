"""Independently bind cached checker bytes and the unchanged proof engine frame."""
import hashlib
import json
from pathlib import Path
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from endpoint_baseline import executable_digest
from phase_profile_logic import require_closed
from replay_tool_cache import check

sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(guarded(path)))


def validate():
    frame = load(F / 'evidence/replay-tool-cache-source063001.json')
    original = read(R / frame['original_path']).decode()
    assert sha(original.encode()) == frame['original_sha256']
    changed = original
    assert len(frame['patches']) == 4
    for patch in frame['patches']:
        assert changed.count(patch['before']) == 1
        changed = changed.replace(patch['before'], patch['after'], 1)
    assert changed == read(F / frame['owned_copy']).decode() and sha(changed.encode()) == frame['owned_sha256']
    run = 'replay-tool-cache-controls003'
    require_closed(load(F / 'evidence' / run / 'receipt.json'), load(F / 'evidence' / (run + '-source-after.json')), {0})
    control = guarded(P / 'registry-construction-checks/replaycache063control003')
    result = load(control / 'result.json')
    assert result['complete'] and result['source_frame_checked']
    assert read(control / 'controller.py') == read(F / 'inputs/test_replay_tool_cache.py')
    assert result['rejected'] == [dict(case=c, rejection=r) for c, r in [
        ('changed-c-source', 'ReplayToolCSource'), ('forged-base-result', 'ReplayToolBaseIdentity'),
        ('unknown-policy-field', 'ReplayToolPolicy'), ('actual-corrupt-binary', 'ReplayToolBinaryDigest')]]
    base = guarded(P / 'registry-construction-checks/input062proof003')
    binary = guarded(base / 'compiled/kernel-literal-replay')
    policy = F / 'inputs/replay-tool-cache-001.json'
    assert read(control / 'ChangedReplay.c') == read(base / 'project/KernelLiteralReplay.c') + b'\n'
    forged, extra = load(policy), load(policy)
    forged['base_result_sha256'] = '0' * 64
    extra['accept_application'] = True
    assert load(control / 'forged-policy.json') == forged and load(control / 'extra-policy.json') == extra
    meta = check(policy, base / 'project/KernelLiteralReplay.lean', base / 'project/KernelLiteralReplay.c', binary)
    assert result['benign_tool_installation'] == meta and meta['application_proof_acceptance'] is False
    assert executable_digest(control / 'compiled/kernel-literal-replay') == meta['executable_sha256']
    # Reconstruct the corrupt executable's digest without creating another119MB
    # copy. The complete base and exact one-byte patch retain all original bytes.
    patches = []
    for i, code in [(1, 1), (2, 0), (3, 0)]:
        run = f'replay-tool-cache-controls{i:03d}'
        require_closed(load(F / 'evidence' / run / 'receipt.json'), load(F / 'evidence' / (run + '-source-after.json')), {code})
        work = guarded(P / 'registry-construction-checks' / f'replaycache063control{i:03d}')
        patch = load(work / 'corruption-patch.json')
        assert patch['base_path'] == str(binary) and patch['base_sha256'] == meta['executable_sha256']
        assert patch['offset'] == 123 and len(bytes.fromhex(patch['before'])) == len(bytes.fromhex(patch['after'])) == 1
        digest, offset = hashlib.sha256(), 0
        with binary.open('rb') as stream:
            while block := stream.read(65536):
                assert offset + len(block) <= 512 * 1024**2
                if offset <= patch['offset'] < offset + len(block):
                    local = patch['offset'] - offset
                    assert block[local:local + 1].hex() == patch['before']
                    block = block[:local] + bytes.fromhex(patch['after']) + block[local + 1:]
                digest.update(block)
                offset += len(block)
        assert offset == patch['bytes'] and digest.hexdigest() == patch['sha256']
        plan = load(F / 'evidence' / f'replay-tool-cache-mutant-preservation063{i:03d}.json')
        assert plan['patch'] == patch and plan['run'] == run
        assert not guarded(Path(patch['path'])).exists()
        patches.append(dict(run=run, sha256=patch['sha256'], reconstructed=True, accepted_integrity_run=i == 3))
    diagnostic = load(F / 'evidence/replay-tool-cache-diagnostic063001.json')
    original_helper = read(P / diagnostic['original_helper']).decode()
    assert sha(original_helper.encode()) == diagnostic['before_sha256']
    assert original_helper.count(diagnostic['change']['before']) == 1
    updated = original_helper.replace(diagnostic['change']['before'], diagnostic['change']['after'], 1)
    assert updated == read(F / 'inputs/replay_tool_cache.py').decode() and sha(updated.encode()) == diagnostic['after_sha256']
    assert 'NativeAccessorCanarySourceLink' in read(F / 'evidence/replay-tool-cache-controls001/stderr.txt').decode()
    return dict(tool_integrity_run='replay-tool-cache-controls003', negative_controls=4,
        earlier_integrity_attempts_excluded=[dict(run='replay-tool-cache-controls001', reason='Pinned immutable Nix cc symlink guard rejected before the corrupt-binary check.'),
            dict(run='replay-tool-cache-controls002', reason='Operationally complete but launcher did not first wait for dependency completion; fresh003 supplies accepted validation.')],
        engine_sha256=frame['owned_sha256'], policy_sha256=sha(read(policy)), helper_sha256=sha(read(F / 'inputs/replay_tool_cache.py')),
        base_tool=meta, reconstructed_corruption_patches=patches, application_proof_acceptance_inherited=False)
