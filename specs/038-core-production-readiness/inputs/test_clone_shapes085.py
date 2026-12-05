"""Exact framing and complete constructor coverage before clone source changes."""
import unittest
from pathlib import Path
from runner import read
from clone_shapes085 import reshape
C=Path('/var/tmp/behavior-ir-core036-v2/w039/source-candidates/admission084loops001')
NAMES=['crates/behavior-core/src/wire.rs','crates/behavior-core/src/semantic/expr.rs']
class CloneShapes(unittest.TestCase):
 def files(self):return {name:read(C/name).decode() for name in NAMES}
 def test_exact_inverse_and_unrelated_source_preservation(self):
  original=self.files();changed,patches=reshape(original);inverse=dict(changed)
  self.assertEqual(len(patches),8)
  for patch in reversed(patches):
   self.assertEqual(inverse[patch['path']].count(patch['after']),1)
   inverse[patch['path']]=inverse[patch['path']].replace(patch['after'],patch['before'],1)
  self.assertEqual(inverse,original)
 def test_trait_wrappers_and_metadata_copy_without_rehash(self):
  changed,_=reshape(self.files())
  for name,types in [(NAMES[0],['WExpr','WExprKind']),(NAMES[1],['Expr','ExprKind','QueryNode','QueryKind'])]:
   for ty in types:self.assertEqual(changed[name].count('impl Clone for '+ty+' {'),1)
  semantic=changed[NAMES[1]].split('// Direct clone workers')[1]
  self.assertNotIn('Expr::new',semantic);self.assertNotIn('QueryNode::new',semantic)
  self.assertEqual(semantic.count('hash: source.hash'),2)
  self.assertEqual(semantic.count('loc: source.loc.clone()'),2)
  self.assertIn('ty: source.ty.clone()',semantic)
  self.assertIn('entity: source.entity.clone()',semantic)
 def test_invalid_missing_duplicate_domain_refuses_before_mutation(self):
  original=self.files()
  for name in NAMES:
   for body in ['',original[name]*2]:
    damaged=dict(original);damaged[name]=body
    with self.assertRaises(ValueError):reshape(damaged)
  with self.assertRaises(ValueError):reshape({})
if __name__=='__main__':unittest.main()
