import unittest
from trait_refs087 import display_name
class IRNames(unittest.TestCase):
 def test_identifier_and_trait_impl_names(self):
  self.assertEqual(display_name([{'Ident':['core',0]},{'Impl':{'Trait':10}},{'Ident':['find',0]}]),'core::<impl:10>::find')
 def test_other_encoded_name_parts_are_preserved(self):
  for part in [{'Closure':3},{'Monomorphized':[1,2]},'unrecognized']:
   text=display_name([{'Ident':['a',0]},part]);self.assertTrue(text.startswith('a::'));self.assertNotEqual(text,'a::')
if __name__=='__main__':unittest.main()
