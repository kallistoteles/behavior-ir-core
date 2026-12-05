"""Exact scoped callback frame/inverse checks; no Rust semantic theorem."""
import unittest
from pathlib import Path
from runner import read
from callback_shapes089 import reshape,restore
C=Path('/var/tmp/behavior-ir-core036-v2/w039/source-candidates/admission088adapter001')
NAMES=['crates/behavior-core/src/admit/mod.rs','crates/behavior-core/src/admit/bounds.rs','crates/behavior-core/src/decimal.rs']
class CallbackFrames(unittest.TestCase):
 def before(self):return {n:read(C/n).decode() for n in NAMES}
 def test_exact_three_reachable_callback_frames(self):
  before=self.before();after,patches=reshape(before)
  self.assertEqual(len(patches),3);self.assertEqual(restore(after,patches),before)
  self.assertEqual(after[NAMES[0]].count('.map_err(decode_failure)'),1)
  self.assertEqual(after[NAMES[2]].count('.map(Dec)'),4)
  self.assertNotIn('.and_then(literal_parts)',after[NAMES[1]])
 def test_wrong_bound_function_rejects(self):
  b=self.before();b[NAMES[1]]=b[NAMES[1]].replace('.and_then(literal_parts)','.and_then(literal)')
  with self.assertRaises(ValueError):reshape(b)
 def test_wrong_numeric_frame_rejects(self):
  b=self.before();b[NAMES[2]]=b[NAMES[2]].replace('Decimal::from_str_exact(s)','Decimal::from_str(s)')
  with self.assertRaises(ValueError):reshape(b)
if __name__=='__main__':unittest.main()
