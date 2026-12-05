import unittest
from pathlib import Path
import admission_stream085 as driver
import admission_stream_inspect085 as inspector
class StreamSetup(unittest.TestCase):
 def test_locked_transport_modules_are_reused(self):
  self.assertIn('ir_stream084.py',driver.NAMES)
  self.assertNotIn('ir_stream085.py',driver.NAMES)
  self.assertEqual(driver.checked_reference.__module__,'ir_stream084')
  self.assertEqual(inspector.decompress_ir.__module__,'ir_stream084')
 def test_all_bound_sources_exist_and_full_root_stays_selected(self):
  self.assertEqual(driver.ROOT,'crate::admit::admit_wire')
  self.assertEqual(driver.W.name,'admission085stream001')
  for name in driver.NAMES:self.assertTrue((driver.F/'inputs'/name).is_file())
if __name__=='__main__':unittest.main()
