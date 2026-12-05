import unittest
from pathlib import Path
from runner import read
from trim_shapes090 import reshape,restore
C=Path('/var/tmp/behavior-ir-core036-v2/w039/source-candidates/admission089callbacks001')
NAMES=['crates/behavior-core/src/decimal.rs','crates/behavior-core/src/exact.rs']
class Frames(unittest.TestCase):
 def before(self):return {n:read(C/n).decode() for n in NAMES}
 def test_exact_inverse_and_calls(self):
  b=self.before();a,p=reshape(b);self.assertEqual(restore(a,p),b);self.assertEqual(len(p),4)
  self.assertIn('significant_len(&all)',a[NAMES[0]]);self.assertIn('frac.split_at(fraction_end(frac)).0',a[NAMES[1]])
 def test_wrong_old_suffix_rejects(self):
  b=self.before();b[NAMES[1]]=b[NAMES[1]].replace("frac.trim_end_matches('0')","frac.trim_end_matches('1')")
  with self.assertRaises(ValueError):reshape(b)
 def test_missing_source_rejects(self):
  with self.assertRaises(ValueError):reshape({})
if __name__=='__main__':unittest.main()
