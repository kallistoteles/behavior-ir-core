"""Actual isolated Git controls for checkout/staging preservation and scope."""
import importlib
from pathlib import Path
import sys
import tempfile
import unittest

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import guarded
import publication079 as pub


class IsolatedPublication(unittest.TestCase):
    def setUp(self):
        self.saved = {key: getattr(pub, key) for key in ['R', 'ALT', 'BRANCH', 'CHECKPOINT']}
        self.addCleanup(lambda: [setattr(pub, k, v) for k, v in self.saved.items()])
        self.temp = tempfile.TemporaryDirectory(prefix='publication079-test-', dir=guarded(P / 'tmp'))
        self.addCleanup(self.temp.cleanup)
        pub.R = Path(self.temp.name)
        pub.ALT = pub.R / 'owned-index'
        pub.BRANCH = 'refs/heads/research/test'
        pub.CHECKPOINT = 'refs/heads/research/test-checkpoint079'
        pub.git(['init', '--initial-branch=research/test', '.'])
        pub.git(['config', 'user.name', 'Publication control'])
        pub.git(['config', 'user.email', 'publication@example.invalid'])
        pub.git(['read-tree', '--empty'])
        self.owned = 'specs/038-core-production-readiness/example.txt'
        old = pub.git(['hash-object', '-w', '--stdin'], b'original').decode().strip()
        pub.git(['update-index', '--add', '--cacheinfo', '100644,' + old + ',' + self.owned])
        tree = pub.git(['write-tree']).decode().strip()
        self.base = pub.git(['commit-tree', tree], b'Control baseline\n').decode().strip()
        pub.git(['update-ref', pub.BRANCH, self.base])
        pub.git(['read-tree', self.base], alternate=True)
        user = pub.git(['hash-object', '-w', '--stdin'], b'user staging').decode().strip()
        pub.git(['update-index', '--add', '--cacheinfo', '100644,' + user + ',user.txt'])
        new = pub.git(['hash-object', '-w', '--stdin'], b'changed owned file').decode().strip()
        pub.git(['update-index', '--add', '--cacheinfo', '100644,' + new + ',' + self.owned], alternate=True)
        self.index = pub.R / '.git/index'
        self.digest = pub.index_digest(self.index)
        self.plan = dict(base=self.base, branch=pub.BRANCH, original_index=str(self.index),
            original_index_sha256=self.digest, updates=[dict(path=self.owned)],
            tree_budget=dict(root_tree=pub.git(['write-tree'], alternate=True).decode().strip()))

    def test_exact_owned_checkpoint_preserves_active_head_and_entire_user_index(self):
        value = pub.create_checkpoint(self.plan, 'Owned control\n')
        self.assertEqual(pub.git(['rev-parse', 'HEAD']).decode().strip(), self.base)
        self.assertEqual(pub.index_digest(self.index), self.digest)
        self.assertEqual(pub.git(['rev-parse', pub.CHECKPOINT]).decode().strip(), value['commit'])
        self.assertEqual(pub.git(['rev-parse', value['commit'] + '^']).decode().strip(), self.base)
        self.assertEqual(pub.git(['diff-tree', '--no-commit-id', '--name-only', '-r', self.base, value['commit']]).decode().strip(), self.owned)

    def test_concurrent_user_staging_change_refuses_without_moving_any_ref(self):
        other = pub.git(['hash-object', '-w', '--stdin'], b'concurrent staging').decode().strip()
        pub.git(['update-index', '--add', '--cacheinfo', '100644,' + other + ',other.txt'])
        changed = pub.index_digest(self.index)
        with self.assertRaisesRegex(ValueError, 'ActiveCheckoutChanged'):
            pub.create_checkpoint(self.plan, 'Must refuse\n')
        self.assertEqual(pub.index_digest(self.index), changed)
        self.assertEqual(pub.git(['for-each-ref', '--format=%(objectname)', pub.CHECKPOINT]), b'')

    def test_unrelated_snapshot_change_refuses_before_ref_creation(self):
        other = pub.git(['hash-object', '-w', '--stdin'], b'unrelated').decode().strip()
        pub.git(['update-index', '--add', '--cacheinfo', '100644,' + other + ',unrelated.txt'], alternate=True)
        with self.assertRaisesRegex(ValueError, 'SnapshotOutsideOwnedPlan'):
            pub.create_checkpoint(self.plan, 'Must refuse\n')
        self.assertEqual(pub.git(['for-each-ref', '--format=%(objectname)', pub.CHECKPOINT]), b'')
        self.assertEqual(pub.index_digest(self.index), self.digest)


if __name__ == '__main__':
    unittest.main()
