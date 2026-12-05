"""The publication parent and active user checkout are deliberately different."""
import copy
import hashlib
from pathlib import Path
import tempfile
import unittest

import publication096 as publication
import git_tree_budget096 as budget
from publication096 import validate_checkout


class PublicationTests(unittest.TestCase):
    def test_metadata_binds_current_parent_and_private_snapshot(self):
        self.assertEqual(publication.BASE, 'e6fa98174578acfb6c2a30f92eebe5c4a49dffe9')
        self.assertEqual(publication.WORK.name, 'research-publication096001')
        self.assertEqual(publication.CHECKPOINT, 'refs/heads/research/038-core-production-readiness-checkpoint-096')
        self.assertEqual(publication.ACTIVE_HEAD, '5cb79c3e04bd81b1d63f3d1eb583ba44ae764495')
        self.assertEqual(publication.FLOOR, 3808 * 1024**2)

    def test_standalone_budget_selects_the_same_snapshot_as_the_publisher(self):
        self.assertEqual(budget.selected_plan_path(), publication.WORK / 'plan.json')

    def test_snapshot_parent_is_not_the_active_checkout(self):
        plan = dict(base='published087', active_head='user078', branch='research',
                    original_index_sha256='opaque-index')
        validate_checkout('user078', 'research', 'opaque-index', plan)
        with self.assertRaises(ValueError):
            validate_checkout('published087', 'research', 'opaque-index', plan)

    def test_every_user_checkout_coordinate_is_preserved(self):
        plan = dict(base='published087', active_head='user078', branch='research',
                    original_index_sha256='opaque-index')
        expected = copy.deepcopy(plan)
        validate_checkout('user078', 'research', 'opaque-index', plan)
        for head, branch, index in [('other', 'research', 'opaque-index'),
                                    ('user078', 'other', 'opaque-index'),
                                    ('user078', 'research', 'changed-index')]:
            with self.assertRaises(ValueError):
                validate_checkout(head, branch, index, plan)
        self.assertEqual(plan, expected)

    def test_opaque_copy_preserves_bytes_and_rejects_bad_subject_before_write(self):
        with tempfile.TemporaryDirectory(dir=publication.P / 'tmp', prefix='publication092-control-') as name:
            root = Path(name)
            source = root / 'source-index'
            source.write_bytes(b'opaque test bytes')
            expected = hashlib.sha256(source.read_bytes()).hexdigest()
            publication.copy_opaque_index(source, root / 'good-index', expected, max_bytes=17)
            self.assertEqual((root / 'good-index').read_bytes(), source.read_bytes())
            for label, digest, bound in [('wrong-digest', '0' * 64, 17),
                                          ('oversize', expected, 16)]:
                target = root / label
                with self.assertRaises(ValueError):
                    publication.copy_opaque_index(source, target, digest, max_bytes=bound)
                self.assertFalse(target.exists())

    def test_remote_update_uses_expected_old_value_and_preserves_a_racing_peer(self):
        for race in [False, True]:
            remote = ['parent']
            def invoke(args):
                if args[0] == 'ls-remote':
                    return (remote[0] + '\trefs/heads/research\n').encode()
                self.assertEqual(args[0], 'push')
                if race:
                    remote[0] = 'peer'
                leases = [arg for arg in args if arg.startswith('--force-with-lease=')]
                if leases and leases != ['--force-with-lease=refs/heads/research:' + remote[0]]:
                    raise RuntimeError('remote compare-and-swap refused')
                remote[0] = 'ours'
                return b''
            if race:
                with self.assertRaises(RuntimeError):
                    publication.push_snapshot('ours', 'parent', 'refs/heads/research', invoke)
                self.assertEqual(remote[0], 'peer')
            else:
                publication.push_snapshot('ours', 'parent', 'refs/heads/research', invoke)
                self.assertEqual(remote[0], 'ours')

    def test_complete_data_reserve_covers_measured087_failure(self):
        budget=dict(filesystem_rounded_bytes=286720,additional_commit_ref_allowance_bytes=131072)
        wanted=950272 # bounded512KiB pack + two filesystem blocks + measured trees/ref reserve
        self.assertEqual(publication.publication_data_growth(budget,4096),wanted)
        self.assertGreater(wanted,512*1024)
        self.assertLess(430421+budget['filesystem_rounded_bytes']+budget['additional_commit_ref_allowance_bytes'],wanted)

    def test_invalid_budget_coordinates_reject(self):
        good=dict(filesystem_rounded_bytes=286720,additional_commit_ref_allowance_bytes=131072)
        cases=[(dict(good,filesystem_rounded_bytes=True),4096),(dict(good,additional_commit_ref_allowance_bytes=-1),4096),(good,0),(good,True)]
        for budget,block in cases:
            with self.subTest(budget=budget,block=block),self.assertRaises(ValueError):
                publication.publication_data_growth(budget,block)


class PackBoundTests(unittest.TestCase):
    def test_retry_reserves_pack_and_index_together_without_changing_original(self):
        from publication_pack084 import PACK_LIMIT as original
        from publication_pack096 import PACK_LIMIT, validate_pack_size
        self.assertEqual(original, 512 * 1024)
        self.assertEqual(PACK_LIMIT, 512 * 1024)
        validate_pack_size(512000, 6000)
        from publication_pack093 import PACK_LIMIT as prior
        self.assertEqual(prior, 1536 * 1024)
        from publication_pack094 import PACK_LIMIT as immediate_prior
        self.assertEqual(immediate_prior, 768 * 1024)
        from publication_pack095 import PACK_LIMIT as last
        self.assertEqual(last, 512 * 1024)
        validate_pack_size(PACK_LIMIT - 1, 1)
        for left, right in [(PACK_LIMIT, 1), (-1, 1), (True, 1), (1, False), (1, 0.1)]:
            with self.subTest(left=left,right=right), self.assertRaises(ValueError):
                validate_pack_size(left, right)

    def test_retry_reuses_only_an_unchanged_unstaged_snapshot(self):
        from publication096 import validate_retry_seed
        validate_retry_seed('seed', 'seed', b'')
        for seed, actual, differences in [('seed','changed',b''), ('seed','seed',b'changed')]:
            with self.assertRaises(ValueError):
                validate_retry_seed(seed, actual, differences)

if __name__ == '__main__':
    unittest.main()
