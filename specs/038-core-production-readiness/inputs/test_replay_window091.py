import unittest
from replay_window091 import require_build_window
class BuildWindow(unittest.TestCase):
 def test_inside_recorded_build_window(self):require_build_window(150,100,200)
 def test_newer_or_older_binary_rejects(self):
  for stamp in [99,201]:
   with self.assertRaisesRegex(ValueError,'ReplayBuildWindow'):require_build_window(stamp,100,200)
 def test_bool_and_reversed_window_reject(self):
  for row in [(True,0,200),(150,True,200),(150,100,False),(150,200,100)]:
   with self.assertRaisesRegex(ValueError,'ReplayBuildWindow'):require_build_window(*row)
if __name__=='__main__':unittest.main()
