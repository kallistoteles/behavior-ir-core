import unittest
from retire_links085 import retire_checked
class HardlinkRetirement(unittest.TestCase):
 def test_all_aliases_are_checked_before_first_unlink(self):
  links={'a':2,'b':2};events=[]
  def check(row):
   events.append('check '+row)
   if links[row]!=2:raise ValueError('linkcount changed')
  def remove(row):
   events.append('unlink '+row)
   for name in links:links[name]-=1
  retire_checked(['a','b'],check,remove)
  self.assertEqual(events,['check a','check b','unlink a','unlink b'])
 def test_later_bad_alias_prevents_every_unlink(self):
  removed=[]
  def check(row):
   if row=='bad':raise ValueError('changed')
  with self.assertRaises(ValueError):retire_checked(['ok','bad'],check,removed.append)
  self.assertEqual(removed,[])
 def test_duplicate_names_rejected_before_callbacks(self):
  events=[]
  with self.assertRaises(ValueError):retire_checked(['a','a'],events.append,events.append)
  self.assertEqual(events,[])
if __name__=='__main__':unittest.main()
