import re,unittest
from pathlib import Path
from runner import read
from admission_json_shapes086 import reshape,validate_schema
C=Path('/var/tmp/behavior-ir-core036-v2/w039/source-candidates/admission085clones001')
WIRE='crates/behavior-core/src/wire.rs';ADMIT='crates/behavior-core/src/admit/mod.rs'
class ExactAdmissionJsonSource(unittest.TestCase):
 def files(self):return {name:read(C/name).decode() for name in [WIRE,ADMIT]}
 def test_exact_inverse_and_public_serializer_is_unchanged(self):
  original=self.files();changed,patches=reshape(original);self.assertEqual(len(patches),2)
  inverse=dict(changed)
  for p in reversed(patches):
   self.assertEqual(inverse[p['path']].count(p['after']),1)
   inverse[p['path']]=inverse[p['path']].replace(p['after'],p['before'],1)
  self.assertEqual(inverse,original)
  self.assertTrue(changed[WIRE].startswith(original[WIRE]))
  self.assertIn('wire::admission_json::module(w).map_err',changed[ADMIT])
  self.assertIn('wire::checked_wire_lengths(&raw, "$").map_err(decode_failure)?;',changed[ADMIT])
 def test_schema_and_all_expression_variants_are_covered(self):
  original=self.files();validate_schema(original[WIRE]);changed,_=reshape(original)
  added=changed[WIRE][len(original[WIRE]):]
  enum=original[WIRE].split('pub enum WExprKind {')[1].split('\n}')[0]
  variants=set(re.findall(r'^    ([A-Z]\w*)(?: \{|\(|,)',enum,re.M))
  self.assertEqual(variants,set(re.findall(r'WExprKind::(\w+)',added)))
  self.assertNotIn('to_value(source)',added)
  self.assertNotIn('to_value(w)',added)
 def test_wrong_schema_frame_and_unexpected_domain_refuse(self):
  original=self.files()
  with self.assertRaises(ValueError):validate_schema(original[WIRE].replace('pub kind: WExprKind,','pub kind: WExprKind,\n    pub future: bool,'))
  for name in original:
   bad=dict(original);bad[name]=''
   with self.assertRaises(ValueError):reshape(bad)
  with self.assertRaises(ValueError):reshape({})
if __name__=='__main__':unittest.main()
