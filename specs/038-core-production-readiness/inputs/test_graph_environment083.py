"""Exercise the actual driver expression with colliding inherited build keys."""
import ast
import os
from pathlib import Path
import unittest
from runner import read


class Environment(unittest.TestCase):
    def test_explicit_owned_paths_override_inherited_analysis_paths(self):
        source = read(Path(__file__).with_name('graph_extract083.py')).decode()
        tree = ast.parse(source)
        assignments = [node for node in ast.walk(tree) if isinstance(node,ast.Assign)
            and any(isinstance(target,ast.Name) and target.id=='env' for target in node.targets)]
        self.assertEqual(len(assignments),1)
        expression = ast.Expression(assignments[0].value)
        tools = {'analysis_environment':{'CARGO_HOME':'old-home','CARGO_TARGET_DIR':'old-target',
            'CHARON_CACHE_DIR':'old-cache','PATH':'recorded-path','RUSTFLAGS':'recorded-flags'}}
        env = eval(compile(expression,'actual-driver-environment','eval'),
                   {'os':os,'tools':tools,'P':Path('/owned')})
        self.assertEqual(env['CARGO_HOME'],'/owned/cargo-home')
        self.assertEqual(env['CARGO_TARGET_DIR'],'/owned/typing-target')
        self.assertEqual(env['CHARON_CACHE_DIR'],'/owned/typing-charon-cache')
        self.assertEqual(env['PATH'],'recorded-path')
        self.assertEqual(env['RUSTFLAGS'],'recorded-flags')
        self.assertEqual(env['CARGO_PROFILE_DEV_DEBUG_ASSERTIONS'],'true')
        self.assertEqual(env['CARGO_PROFILE_DEV_OVERFLOW_CHECKS'],'true')


if __name__ == '__main__': unittest.main()
