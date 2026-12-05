"""Publish an owned research snapshot without rewriting the active user index."""
import hashlib
import json
import os
from pathlib import Path
import resource
import stat
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded, allocation_check, GateRunner37
from run import select_profile, select_allocation
from guarded_storage079 import observe, admit
from guarded_inventory076 import walk_regular_files
from retention_io068 import sync_retained
from source_manifest import verify
from phase_profile_logic import require_closed
from publication_pack092 import PACK_LIMIT

G = '/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git'
BASE = '2cf401cf509833ac4d392c922a9a55a97eda45fe'
ACTIVE_HEAD = '5cb79c3e04bd81b1d63f3d1eb583ba44ae764495'
WORK = P / 'research-publication092002'
ALT = P / 'research-publication092001/index'
BRANCH = 'refs/heads/research/038-core-production-readiness-20261129'
CHECKPOINT = 'refs/heads/research/038-core-production-readiness-checkpoint-092'
PREFIX = 'specs/038-core-production-readiness'
NATIVE = {'crates/behavior-verify/src/governance/trusted.rs', 'crates/behavior-verify/tests/value_normalization.rs'}
FLOOR = 4009754624
INDEX_LIMIT = 40 * 1024**2
sha = lambda raw: hashlib.sha256(raw).hexdigest()


def publication_data_growth(budget, block_size):
    if not isinstance(budget, dict):
        raise ValueError('InvalidPublicationDataBudget')
    tree = budget.get('filesystem_rounded_bytes')
    commit_ref = budget.get('additional_commit_ref_allowance_bytes')
    if (any(type(value) is not int or value < 0 for value in [tree, commit_ref])
            or type(block_size) is not int or block_size <= 0):
        raise ValueError('InvalidPublicationDataBudget')
    # The existing pack helper caps the combined pack/index bytes. Reserve
    # rounding for both files and every later tree/commit/ref allocation now.
    return PACK_LIMIT + 2 * block_size + tree + commit_ref


def validate_retry_seed(expected, actual, differences):
    if expected != actual or differences:
        raise ValueError('RetrySeedChangedOrStaged')


def owned(name):
    return name.startswith(PREFIX + '/') or name in NATIVE


def git(args, data=None, alternate=False):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS='0', PYTHONDONTWRITEBYTECODE='1')
    env.pop('GIT_INDEX_FILE', None)
    if alternate:
        env['GIT_INDEX_FILE'] = str(guarded(ALT))
    child = subprocess.run([G, '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
        '-c', 'core.looseCompression=1', '-c', 'core.preloadindex=false',
        '-c', 'index.threads=1', '-c', 'pack.threads=1', *args],
        cwd=R, env=env, input=data, capture_output=True, timeout=120)
    if child.returncode:
        raise RuntimeError(child.stderr.decode())
    return child.stdout


def index_digest(path):
    path = guarded(path)
    info = path.stat()
    assert stat.S_ISREG(info.st_mode) and info.st_size <= INDEX_LIMIT
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(65536), b''):
            result.update(block)
    return result.hexdigest()


def tree_rows(base):
    rows = {}
    for raw in git(['ls-tree', '-r', '-z', '--full-tree', base, '--', PREFIX, *sorted(NATIVE)]).split(b'\0'):
        if raw:
            header, name = raw.split(b'\t', 1)
            mode, kind, blob = header.decode().split()
            assert kind == 'blob' and owned(name.decode())
            rows[name.decode()] = (mode, blob)
    return rows


def validate_checkout(head, branch, checksum, plan):
    if (head != plan['active_head'] or branch != plan['branch']
            or checksum != plan['original_index_sha256']):
        raise ValueError('ActiveCheckoutChanged')


def copy_opaque_index(source, destination, expected_sha, *, max_bytes=15 * 1024**2):
    if type(max_bytes) is not int or not 0 <= max_bytes <= 15 * 1024**2:
        raise ValueError('OpaqueIndexCopyBound')
    source = guarded(source)
    destination = guarded(destination)
    info = source.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > max_bytes:
        raise ValueError('OpaqueIndexCopyBound')
    if index_digest(source) != expected_sha:
        raise ValueError('OpaqueIndexCopySubject')
    copied = 0
    with source.open('rb') as input_stream, destination.open('xb') as output:
        for block in iter(lambda: input_stream.read(65536), b''):
            copied += len(block)
            if copied > max_bytes:
                raise ValueError('OpaqueIndexCopyGrowth')
            output.write(block)
        output.flush(); os.fsync(output.fileno())
    if index_digest(destination) != expected_sha or index_digest(source) != expected_sha:
        raise ValueError('OpaqueIndexCopyIdentity')


def push_snapshot(commit, parent, branch, invoke):
    if invoke(['ls-remote', 'origin', branch]).decode().split()[0] != parent:
        raise ValueError('ResearchRemoteChanged')
    invoke(['push', '--force-with-lease=' + branch + ':' + parent,
            'origin', commit + ':' + branch])
    if invoke(['ls-remote', 'origin', branch]).decode().split()[0] != commit:
        raise ValueError('ResearchRemotePublicationMismatch')


def unchanged_checkout(plan):
    validate_checkout(git(['rev-parse', 'HEAD']).decode().strip(),
        git(['symbolic-ref', 'HEAD']).decode().strip(),
        index_digest(Path(plan['original_index'])), plan)


def create_checkpoint(plan, message):
    unchanged_checkout(plan)
    names = {name.decode() for name in git(['diff', '--cached', '--name-only', '-z', plan['base']], alternate=True).split(b'\0') if name}
    if names != {row['path'] for row in plan['updates']} or not all(owned(name) for name in names):
        raise ValueError('SnapshotOutsideOwnedPlan')
    tree = git(['write-tree'], alternate=True).decode().strip()
    assert tree == plan['tree_budget']['root_tree']
    names = {name.decode() for name in git(['diff-tree', '--no-commit-id', '--name-only', '-r', '-z', plan['base'], tree]).split(b'\0') if name}
    assert names == {row['path'] for row in plan['updates']}
    assert not git(['for-each-ref', '--format=%(objectname)', CHECKPOINT])
    commit = git(['commit-tree', tree, '-p', plan['base']], message.encode()).decode().strip()
    unchanged_checkout(plan)
    git(['update-ref', CHECKPOINT, commit, '0' * 40])
    unchanged_checkout(plan)
    return dict(commit=commit, parent=plan['base'], tree=tree, local_review_ref=CHECKPOINT,
                active_checkout_head_preserved=True, entire_original_index_preserved=True)


def main():
    mode = sys.argv[1]
    assert mode in ['prepare', 'stage', 'commit', 'push']
    assert not guarded(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (240, 240))
    resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3, 8 * 1024**3))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    allocation = select_allocation(F, 'phase64')
    allocation_check(allocation)
    quality = json.loads(read(F / 'evidence/current-native-quality-022.json'))
    verify(R, F / 'evidence', quality['files_manifest'])
    for run, codes in [('stdmap092-construct001', {1}), ('stdmap092-model-red001', {1}), ('stdmap092-model-red003', {0}), ('stdmap092-model-green001', {1}), ('stdmap092-model-green002', {1}), ('stdmap092-model-green004', {1}), ('stdmap092-model-green005', {1}), ('stdmap092-model-green006', {1}), ('stdmap092-model-green007', {1}), ('stdmap092-model-green008', {1}), ('stdmap092-model-green009', {0})]:
        require_closed(json.loads(read(F/'evidence'/run/'receipt.json')),
            json.loads(read(F/'evidence'/(run+'-source-after.json'))),codes)
    work = guarded(WORK)
    if mode == 'prepare':
        work.mkdir(mode=0o700, exist_ok=False)
        guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
        assert git(['rev-parse', 'HEAD']).decode().strip() == ACTIVE_HEAD
        assert git(['symbolic-ref', 'HEAD']).decode().strip() == BRANCH
        assert not git(['for-each-ref', '--format=%(objectname)', CHECKPOINT])
        profile, profile_sha = select_profile(F, 'data-reserve3824')
        gate = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
        gate.control_paths = (F,)
        usage, free = observe(gate)
        growth = dict(cache_growth=16 * 1024**2, temporary_growth=0,
                      evidence_growth=0, data_growth=0)
        admit(gate.limits, usage, free, **growth)
        guarded(work / 'prepare-preflight.json').write_text(json.dumps(dict(
            usage=usage, free=free, prospective_growth=growth)) + '\n')
        previous_index = guarded(P / 'research-publication091001/index')
        previous_digest = index_digest(previous_index)
        validate_retry_seed(previous_digest, index_digest(ALT),
            git(['diff', '--cached', '--name-only', BASE], alternate=True))
        assert not guarded(P / 'research-publication092001/staged.json').exists()
        assert read(P / 'research-publication092001/controller.py') == read(F / 'inputs/publication092.py')
        original = Path(git(['rev-parse', '--git-path', 'index']).decode().strip())
        original = guarded(original if original.is_absolute() else R / original)
        checksum = index_digest(original)
        before = tree_rows(BASE)
        paths = {str(path.relative_to(R)): path for path in walk_regular_files(F)}
        paths.update({name: guarded(R / name) for name in NATIVE})
        updates = []
        for name, path in sorted(paths.items()):
            assert owned(name)
            raw = read(path)
            info = path.stat()
            assert stat.S_ISREG(info.st_mode)
            mode_bits = '100755' if info.st_mode & 0o111 else '100644'
            blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
            if before.get(name) != (mode_bits, blob):
                updates.append(dict(path=name, mode=mode_bits, blob=blob, bytes=len(raw), sha256=sha(raw)))
        assert updates and sum(row['bytes'] for row in updates) <= 2 * 1024**2
        plan = dict(base=BASE, active_head=ACTIVE_HEAD, branch=BRANCH, original_index=str(original),
            original_index_sha256=checksum, updates=updates,
            retained_missing_published_paths=sorted(set(before) - set(paths)),
            controller_sha256=sha(read(Path(__file__))), source_manifest=quality['files_manifest'],
            scope='Only the private owned index and local checkpoint ref change. Missing old evidence checkout copies retain their unchanged BASE blobs. Active HEAD and every byte of the real index remain unchanged.')
        from git_tree_budget092_retry import measure
        plan['tree_budget'] = measure(plan)
        guarded(work / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')
        sync_retained([work / 'controller.py', work / 'plan.json'], [work, P])
        print(json.dumps(dict(mode=mode, changed_paths=len(updates), original_index_unchanged=True,
            historical_blobs_retained=len(plan['retained_missing_published_paths']))))
        return
    plan = json.loads(read(work / 'plan.json'))
    assert plan['controller_sha256'] == sha(read(Path(__file__)))
    unchanged_checkout(plan)
    if mode == 'stage':
        assert not guarded(work / 'staged.json').exists()
        profile, profile_sha = select_profile(F, 'data-reserve3824')
        gate = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
        gate.control_paths = (F, R / 'docs/production.md', R / 'scripts/check-boundary.sh',
            R / 'scripts/tests/test_check_boundary.sh', R / 'crates/behavior-cli/src/lib.rs',
            R / 'crates/behavior-cli/tests/cli_delivery.rs')
        usage, free = observe(gate)
        projection = dict(cache_growth=20 * 1024**2, temporary_growth=0,
                          evidence_growth=0, data_growth=publication_data_growth(plan['tree_budget'], os.statvfs(F).f_frsize))
        admit(gate.limits, usage, free, **projection)
        guarded(work / 'preflight.json').write_text(json.dumps(dict(
            usage=usage, free=free, prospective_growth=projection, profile_sha256=profile_sha)) + '\n')
        from publication_pack092 import install_owned_blobs
        packed = install_owned_blobs(plan['updates'], work)
        records = []
        for row in plan['updates']:
            raw = read(guarded(R / row['path']))
            assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
            records.append((row['mode'] + ' ' + row['blob'] + '\t' + row['path']).encode() + b'\0')
        unchanged_checkout(plan)
        git(['update-index', '--index-version=4', '-z', '--index-info'], b''.join(records), alternate=True)
        unchanged_checkout(plan)
        report = dict(changed_paths=len(records), entire_real_index_unchanged=True, pack=packed)
        guarded(work / 'staged.json').write_text(json.dumps(report, indent=2) + '\n')
        print(json.dumps(report))
    elif mode == 'commit':
        assert guarded(work / 'staged.json').exists()
        vfs = os.statvfs(F)
        budget = plan['tree_budget']
        assert vfs.f_bavail * vfs.f_frsize - budget['filesystem_rounded_bytes'] - budget['additional_commit_ref_allowance_bytes'] >= FLOOR
        message = 'Check iterator dispatch boundary and private library model092\n\nSix native construction controls pass; compiled consume-first mutation fails101 and actual override requires generic method dispatch. Four strict existing-tool constructor roots remain Aeneas2 despite actual default-body acquisition. A private pinned Core.Iter source candidate compiles and its three Type0 model equations pass independent expected-type/axiom/fresh-kernel checks over2250selected declarations; invalid proof and forced-default dispatch reject. Dependency registry changes only Iterator.map and its default function. Preserve all failed setup/thread/import/Universe/exporter/staging attempts and complete evidence/custody. Original3600-entry library and3593candidate inventory remain explicit; same-carrier callback universe and all native/dictionary/heap/alias/compiler/ABI/full-tool adoption boundaries remain open. No production/source/trust/latency acceptance; Native954/q022 and15complete37open unchanged. Preserve active HEAD and full real staging index.\n'
        result = create_checkpoint(plan, message)
        guarded(work / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(result))
    else:
        result = json.loads(read(work / 'result.json'))
        assert git(['rev-parse', result['commit'] + '^']).decode().strip() == BASE
        assert git(['rev-parse', result['commit'] + '^{tree}']).decode().strip() == plan['tree_budget']['root_tree']
        push_snapshot(result['commit'], BASE, BRANCH, git)
        unchanged_checkout(plan)
        report = dict(result, remote_verified=True, remote_branch=BRANCH,
                      local_active_branch_remains_at=ACTIVE_HEAD, whole_product_complete=False)
        guarded(work / 'push-result.json').write_text(json.dumps(report, indent=2) + '\n')
        print(json.dumps(report))


if __name__ == '__main__':
    main()
