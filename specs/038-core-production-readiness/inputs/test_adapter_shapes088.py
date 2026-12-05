"""Finite exact source-frame controls, not a Rust or lifetime equivalence theorem."""
import unittest
from pathlib import Path
from runner import read
from adapter_shapes088 import reshape,restore
C=Path('/var/tmp/behavior-ir-core036-v2/w039/source-candidates/admission087iter001')
NAMES=['crates/behavior-core/src/admit/typecheck.rs','crates/behavior-core/src/semantic/module.rs','crates/behavior-core/src/exact.rs']
class AdapterFrames(unittest.TestCase):
 def original(self):return {n:read(C/n).decode() for n in NAMES}
 def test_two_adapters_and_four_parentheses_frames(self):
  before=self.original();after,patches=reshape(before)
  self.assertEqual(sum(p[3] for p in patches),6)
  self.assertEqual(restore(after,patches),before)
  self.assertTrue(all('String::as_str' not in s for s in after.values()))
  self.assertEqual(sum(s.count('.map(|value| value.as_str())') for s in after.values()),2)
 def test_missing_adapter_frame_rejects(self):
  before=self.original();before[NAMES[0]]=before[NAMES[0]].replace('.map(String::as_str)','.map(str::to_string)',1)
  with self.assertRaises(ValueError):reshape(before)
 def test_wrong_warning_frame_rejects(self):
  before=self.original();before[NAMES[1]]=before[NAMES[1]].replace('found = Some(t);','found = None;')
  with self.assertRaises(ValueError):reshape(before)
if __name__=='__main__':unittest.main()
