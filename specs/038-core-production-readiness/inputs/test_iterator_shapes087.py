"""Exact source-frame controls; they do not prove Rust semantic equivalence."""
import unittest
from pathlib import Path
from runner import read
from iterator_shapes087 import reshape, restore
P=Path('/var/tmp/behavior-ir-core036-v2/w039/source-candidates/admission086json001')
NAMES=['crates/behavior-core/src/semantic/module.rs','crates/behavior-core/src/admit/typecheck.rs','crates/behavior-core/src/exact.rs']
class IteratorShapeControls(unittest.TestCase):
 def test_exact_frames_and_inverse(self):
  before={name:read(P/name).decode() for name in NAMES}
  after,patches=reshape(before)
  self.assertEqual(len(patches),8)
  self.assertEqual(restore(after,patches),before)
  self.assertEqual(sum(text.count('.find(') for text in after.values()),0)
 def test_wrong_frame_rejects(self):
  before={name:read(P/name).decode() for name in NAMES}
  before[NAMES[0]]=before[NAMES[0]].replace('self.fields.iter().find','self.fields.iter().filter')
  with self.assertRaises(ValueError):reshape(before)
 def test_missing_source_rejects(self):
  with self.assertRaises(ValueError):reshape({})
if __name__=='__main__':unittest.main()
