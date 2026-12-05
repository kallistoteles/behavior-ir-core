import unittest
from pathlib import Path
from clone_red085 import require_missing_workers
class RedQualification(unittest.TestCase):
 def error(self):
  names=['clone_expr','clone_query','clone_wexpr']
  return ('\n'.join('error[E0425]: cannot find function `'+name+'` in module `x`' for name in names)+'\nerror: aborting due to 3 previous errors\n').encode()
 def test_exact_missing_workers_accept(self):require_missing_workers(1,self.error())
 def test_real_unrelated_harness_errors_reject(self):
  raw=Path('/var/tmp/behavior-ir-core036-v2/w039/clone085-unit-red001/build.stderr.txt').read_bytes()
  with self.assertRaises(ValueError):require_missing_workers(1,raw)
 def test_missing_extra_or_success_reject(self):
  for status,raw in [(0,self.error()),(True,self.error()),(1,b''),(1,self.error()+b'error[E0583]: unrelated')]:
   with self.assertRaises(ValueError):require_missing_workers(status,raw)
if __name__=='__main__':unittest.main()
