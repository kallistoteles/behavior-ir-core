import unittest
from trait_refs087 import trait_table,impl_refs,regular_calls
class TypedTraitReferences(unittest.TestCase):
 def payload(self,n):return {'kind':{'TraitImpl':{'id':n,'generics':{'trait_refs':[]}}},'trait_decl_ref':{'id':7,'generics':{}}}
 def test_explicit_and_deduplicated_refs_resolve_by_typed_context(self):
  p=self.payload(10);table=trait_table({'somewhere':{'Value':[4,p]}})
  refs=[{'regions':[],'outlives':[],'skip_binder':{'Deduplicated':4}}]
  self.assertEqual(impl_refs(refs,table),({10},[]))
  self.assertEqual(impl_refs([{'skip_binder':{'Value':[4,p]}}],table),({10},[]))
 def test_unrelated_value_index_is_not_a_trait_reference(self):
  table=trait_table({'Value':[4,{'kind':{'Local':10},'ty':'T'}]})
  found,unknown=impl_refs([{'skip_binder':{'Deduplicated':4}}],table)
  self.assertEqual(found,set());self.assertTrue(unknown)
 def test_conflicting_typed_index_is_rejected(self):
  with self.assertRaises(ValueError):trait_table([{'Value':[4,self.payload(10)]},{'Value':[4,self.payload(11)]}])
 def test_only_real_call_records_are_classified(self):
  body=[{'kind':{'Fun':144}},{'kind':{'Call':{'call':{'func':{'Regular':{'kind':{'Fun':144},'generics':{'trait_refs':[]}}},'args':[]},'dest':{}}}}]
  calls=regular_calls(body);self.assertEqual(len(calls),1);self.assertEqual(calls[0]['kind'],{'Fun':144})
if __name__=='__main__':unittest.main()
