"""Exact source framing before privately removing five unsupported loop returns."""
import unittest
from pathlib import Path
from runner import read
from loop_shapes084 import reshape

C=Path('/var/tmp/behavior-ir-core036-v2/w039/source-candidates/admission083closures001')
NAMES=['crates/behavior-core/src/wire.rs','crates/behavior-core/src/admit/hash.rs',
       'crates/behavior-core/src/admit/typecheck.rs','crates/behavior-core/src/admit/graph.rs']

class LoopShapes(unittest.TestCase):
 def files(self):return {name:read(C/name).decode() for name in NAMES}
 def test_exact_five_frames_and_inverse_preserve_all_unrelated_bytes(self):
  original=self.files();changed,patches=reshape(original)
  self.assertEqual(len(patches),5);inverse=dict(changed)
  for patch in reversed(patches):
   self.assertEqual(inverse[patch['path']].count(patch['after']),1)
   inverse[patch['path']]=inverse[patch['path']].replace(patch['after'],patch['before'],1)
  self.assertEqual(inverse,original)
  self.assertEqual(set(changed),set(NAMES))
  self.assertTrue(all(changed[name]!=original[name] for name in NAMES))
 def test_first_error_checks_and_reverse_dfs_order_are_retained(self):
  original=self.files();changed,patches=reshape(original)
  for patch in patches:
   self.assertIn('break;',patch['after'])
  graph=changed[NAMES[3]]
  self.assertIn('for next in nexts.iter().rev()',graph)
  self.assertIn('!seen.insert(next.clone())',graph)
  for code in ['UNKNOWN_PARAM','TYPE_MISMATCH','INVALID_LITERAL']:
   self.assertEqual(changed[NAMES[2]].count('"'+code+'"'),original[NAMES[2]].count('"'+code+'"'))
  self.assertIn('checked_wire_lengths(v, &format!("{path}[{i}]"))',changed[NAMES[0]])
  self.assertIn('checked_wire_lengths(v, &format!("{path}.{k}"))',changed[NAMES[0]])
 def test_missing_duplicate_or_unexpected_source_domain_refuses(self):
  original=self.files()
  for name in NAMES:
   damaged=dict(original);damaged[name]=''
   with self.assertRaises(ValueError):reshape(damaged)
  duplicate=dict(original);duplicate[NAMES[0]]+=original[NAMES[0]]
  with self.assertRaises(ValueError):reshape(duplicate)
  extra=dict(original);extra['unrelated']='untouched'
  with self.assertRaises(ValueError):reshape(extra)
if __name__=='__main__':unittest.main()
