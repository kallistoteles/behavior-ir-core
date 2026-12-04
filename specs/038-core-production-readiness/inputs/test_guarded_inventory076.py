"""Exercise actual candidate/comparator traversal without touching protected artifacts."""
import ast
import contextlib
import importlib
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest import mock
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
import borrowed_candidate076 as candidate
class MetadataProbe(RuntimeError):pass
class Sentinel:
    def __init__(self,name):self.name=name;self.path='/synthetic-only/'+name;self.calls=0
    def forbidden(self,*args,**kwargs):
        self.calls+=1
        raise MetadataProbe('synthetic metadata access before protected-name rejection')
    is_dir=forbidden
    is_file=forbidden
    is_symlink=forbidden
    stat=forbidden

@contextlib.contextmanager
def inject(root,sentinel):
    original=os.scandir
    class Scan:
        def __init__(self,path):
            self.entries=original(path)
            self.iterator=iter([sentinel,*self.entries]) if Path(path)==root else iter(self.entries)
        def __iter__(self):return self
        def __next__(self):return next(self.iterator)
        def __enter__(self):return self
        def __exit__(self,*args):self.entries.close()
        def close(self):self.entries.close()
    def scan(path):return Scan(path)
    with mock.patch.object(os,'scandir',scan):yield

def comparator_inventory():
    # Wrap the actual unchanged top-level inventory statements in a callable;
    # no replacement traversal is supplied by the test.
    tree=ast.parse(read(F/'inputs/borrowed_compare076.py').decode())
    start=next(i for i,node in enumerate(tree.body) if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='actual' for t in node.targets))
    end=next(i for i,node in enumerate(tree.body[start+1:],start+1) if isinstance(node,ast.Assert) and isinstance(node.test,ast.Compare) and isinstance(node.test.left,ast.Name) and node.test.left.id=='actual')
    function=ast.parse('def inventory(root):\n    pass\n').body[0]
    function.body=tree.body[start:end]+[ast.Return(value=ast.Name(id='actual',ctx=ast.Load()))]
    namespace=dict(os=os,Path=Path,stat=stat,guarded=guarded)
    try:namespace['walk_regular_files']=importlib.import_module('guarded_inventory076').walk_regular_files
    except ModuleNotFoundError:pass
    exec(compile(ast.fix_missing_locations(ast.Module(body=[function],type_ignores=[])),'<actual-comparator-inventory>','exec'),namespace)
    return namespace['inventory']

class GuardedInventory(unittest.TestCase):
    def test_actual_model_source_capture_never_classifies_protected_names(self):
        baseline=candidate.freeze_model_sources()
        for name in ['parameters.bin','compression_prover_key.bin']:
            sentinel=Sentinel(name)
            with inject(candidate.models,sentinel):actual=candidate.freeze_model_sources()
            self.assertEqual(actual,baseline)
            self.assertEqual(sentinel.calls,0)

    def test_actual_comparator_rejects_protected_name_before_metadata(self):
        inventory=comparator_inventory()
        with tempfile.TemporaryDirectory(prefix='inventory076-controls-',dir=guarded(P/'tmp')) as directory:
            root=Path(directory);guarded(root/'ordinary.txt').write_text('complete original')
            self.assertEqual(inventory(root),{'ordinary.txt'})
            for name in ['parameters.bin','compression_prover_key.bin']:
                sentinel=Sentinel(name)
                with inject(root,sentinel):
                    with self.assertRaisesRegex(ValueError,'ProtectedInventoryPath'):inventory(root)
                self.assertEqual(sentinel.calls,0)

    def test_comparator_inventory_keeps_complete_nested_file_set(self):
        inventory=comparator_inventory()
        with tempfile.TemporaryDirectory(prefix='inventory076-complete-',dir=guarded(P/'tmp')) as directory:
            root=Path(directory);guarded(root/'nested').mkdir()
            for name in ['.hidden','ordinary.txt','nested/deep.json','result.json','restart-result.json']:
                guarded(root/name).write_text(name)
            self.assertEqual(inventory(root),{'.hidden','ordinary.txt','nested/deep.json'})

    def test_comparator_inventory_refuses_symlink_entries(self):
        inventory=comparator_inventory()
        with tempfile.TemporaryDirectory(prefix='inventory076-link-',dir=guarded(P/'tmp')) as directory:
            root=Path(directory);guarded(root/'ordinary.txt').write_text('ordinary')
            (root/'alias').symlink_to('ordinary.txt')
            with self.assertRaises(ValueError):inventory(root)

if __name__=='__main__':unittest.main()
