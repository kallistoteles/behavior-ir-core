"""Install only an exact checked compiler artifact; grant no application acceptance."""
import hashlib
import json
import os
from pathlib import Path
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from endpoint_baseline import executable_digest
from phase_profile_logic import require_closed
from model_gate import tools


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(read(guarded(path)))


def check(policy_path, lean, c_source, candidate):
    policy = load(policy_path)
    keys = {'format', 'base_run', 'base_work', 'base_result_sha256', 'base_subject_sha256',
            'base_index_sha256', 'base_receipt_sha256', 'base_source_after_sha256'}
    if set(policy) != keys or policy['format'] != 'core038.replay-tool-cache.v1':
        raise ValueError('ReplayToolPolicy')
    if policy['base_run'] != 'evaluation-input-proof003' or policy['base_work'] != 'registry-construction-checks/input062proof003':
        raise ValueError('ReplayToolBaseIdentity')
    # This published index binds the original checked tool result, not a cached
    # application proof for any new subject. Its immutable source identity is fixed.
    index_raw = read(F / 'evidence/evaluation-input-001.json')
    if sha(index_raw) != '35a95d48464ac0ac1ed42d91c90e3f84c0c914fda71cec4a632edc19c8432aca' or sha(index_raw) != policy['base_index_sha256']:
        raise ValueError('ReplayToolPublishedIndex')
    base = guarded(P / policy['base_work'])
    result_raw, subject_raw = read(base / 'check/result.json'), read(base / 'subject.json')
    receipt_raw = read(F / 'evidence' / policy['base_run'] / 'receipt.json')
    after_raw = read(F / 'evidence' / (policy['base_run'] + '-source-after.json'))
    for key, raw in [('base_result_sha256', result_raw), ('base_subject_sha256', subject_raw),
                     ('base_receipt_sha256', receipt_raw), ('base_source_after_sha256', after_raw)]:
        if sha(raw) != policy[key]:
            raise ValueError('ReplayToolBaseIdentity')
    require_closed(json.loads(receipt_raw), json.loads(after_raw), {0})
    result, subject, index = json.loads(result_raw), json.loads(subject_raw), json.loads(index_raw)
    rows = [row for row in index['proofs'] if row['run'] == policy['base_run']]
    if len(rows) != 1 or rows[0]['result_sha256'] != sha(result_raw) or result['status'] != 'proved_for_declared_subject':
        raise ValueError('ReplayToolBaseIdentity')
    replay = result['literal_replay_control']
    if subject['sdk_archive_sha256'] != tools()['archive_sha256']:
        raise ValueError('ReplayToolSDKIdentity')
    if sha(read(lean)) != replay['source_sha256'] or sha(read(base / 'project/KernelLiteralReplay.lean')) != replay['source_sha256']:
        raise ValueError('ReplayToolLeanSource')
    if sha(read(c_source)) != replay['c_source_sha256'] or sha(read(base / 'project/KernelLiteralReplay.c')) != replay['c_source_sha256']:
        raise ValueError('ReplayToolCSource')
    compiler = replay['compiler']
    pinned = load(R / 'experiments/transition-study036/native-environment-inputs-v2.json')['tools']['cc']
    if compiler != pinned:
        raise ValueError('ReplayToolCompilerIdentity')
    compiler_path = Path(compiler['path'])
    if not compiler_path.is_absolute() or compiler_path.parts[:3] != ('/', 'nix', 'store') or set(compiler_path.parts) & {'parameters.bin', 'compression_prover_key.bin'}:
        raise ValueError('ReplayToolCompilerIdentity')
    # The pinned immutable Nix package exposes cc through a normal symlink.
    # Resolve only this already-pinned system input, then use the owned-path
    # guard and bounded digest on the concrete regular file inside /nix/store.
    resolved_compiler = compiler_path.resolve(strict=True)
    resolved_compiler.relative_to('/nix/store')
    if set(resolved_compiler.parts) & {'parameters.bin', 'compression_prover_key.bin'} or executable_digest(resolved_compiler) != compiler['sha256']:
        raise ValueError('ReplayToolCompilerIdentity')
    candidate = guarded(candidate)
    if not candidate.is_file() or candidate.is_symlink() or candidate.stat().st_uid != os.getuid():
        raise ValueError('ReplayToolBinaryIdentity')
    if executable_digest(candidate) != replay['executable_sha256']:
        raise ValueError('ReplayToolBinaryDigest')
    return dict(tool_only=True, application_proof_acceptance=False, base_run=policy['base_run'],
        base_result_sha256=sha(result_raw), source_sha256=replay['source_sha256'],
        c_source_sha256=replay['c_source_sha256'], executable_sha256=replay['executable_sha256'],
        sdk_archive_sha256=subject['sdk_archive_sha256'], compiler=compiler,
        policy_sha256=sha(read(policy_path)), helper_sha256=sha(read(Path(__file__))))


def install(policy_path, lean, c_source, destination):
    base = guarded(P / 'registry-construction-checks/input062proof003/compiled/kernel-literal-replay')
    evidence = check(policy_path, lean, c_source, base)
    destination = guarded(destination)
    destination.relative_to(P / 'registry-construction-checks')
    if destination.exists() or destination.name != 'kernel-literal-replay':
        raise ValueError('ReplayToolDestination')
    os.link(base, destination)
    if executable_digest(destination) != evidence['executable_sha256'] or destination.stat().st_ino != base.stat().st_ino:
        raise ValueError('ReplayToolInstalledIdentity')
    return evidence


if __name__ == '__main__':
    assert len(sys.argv) == 6 and sys.argv[1] == 'install'
    print(json.dumps(install(*map(Path, sys.argv[2:]))))
