import copy
import unittest
from reclaim_policy import admit_readonly_reclaim
class ReclaimTests(unittest.TestCase):
 def setUp(self):
  self.limits=dict(cache_bytes=100,temporary_bytes=10,evidence_bytes=20,combined_bytes=130,root_admission_bytes=50,data_admission_bytes=50)
  self.usage=dict(cache=80,temporary=2,artifacts=10,shared_store=0)
  self.free=dict(root=100,data=40)
 def test_no_data_writes_until_qualified_reclaim_restores_the_original_floor(self):
  original=copy.deepcopy((self.limits,self.usage,self.free))
  admit_readonly_reclaim(self.limits,self.usage,self.free,cache_growth=10,planned_reclaim=20,post_reclaim_data_growth=4)
  self.assertEqual(original,(self.limits,self.usage,self.free))
  with self.assertRaises(ValueError):
   admit_readonly_reclaim(self.limits,self.usage,self.free,cache_growth=10,planned_reclaim=10,post_reclaim_data_growth=4)
 def test_cache_combined_and_root_caps_still_apply(self):
  for change in ['cache','root','combined']:
   limits=copy.deepcopy(self.limits);free=copy.deepcopy(self.free)
   if change=='cache':limits['cache_bytes']=85
   if change=='root':free['root']=55
   if change=='combined':limits['combined_bytes']=95
   with self.assertRaises(ValueError):admit_readonly_reclaim(limits,self.usage,free,cache_growth=10,planned_reclaim=20,post_reclaim_data_growth=4)
 def test_forged_or_unproductive_growth_is_rejected(self):
  for growth,reclaim,later in [(True,20,4),(10,0,4),(10,20,True),(10,20,-1)]:
   with self.assertRaises(ValueError):admit_readonly_reclaim(self.limits,self.usage,self.free,cache_growth=growth,planned_reclaim=reclaim,post_reclaim_data_growth=later)
if __name__=='__main__':unittest.main()
