"""Complete artifact member identities and safe bounded archive domains."""
import unittest
from research_packet089 import bundle,verify_bundle
class Packet(unittest.TestCase):
 def test_complete_named_bytes_roundtrip(self):
  rows=[('088/source.rs',b'one\0two\n'),('089/subject.json',b'{"v":3}\n')]
  encoded=bundle(rows);self.assertEqual(verify_bundle(encoded,rows),2)
 def test_changed_payload_or_domain_rejects(self):
  rows=[('actual.rs',b'complete bytes')];encoded=bundle(rows)
  for wrong in [[('actual.rs',b'changed bytes')],[('other.rs',b'complete bytes')],[]]:
   with self.subTest(wrong=wrong),self.assertRaises(ValueError):verify_bundle(encoded,wrong)
 def test_unsafe_duplicate_and_oversize_inputs_reject(self):
  for rows in [[('../escape',b'x')],[('/absolute',b'x')],[('parameters.bin',b'x')],[('x',b'a'),('x',b'b')],[('x',b'x'*(4*1024**2+1))]]:
   with self.subTest(names=[n for n,_ in rows]),self.assertRaises(ValueError):bundle(rows)
if __name__=='__main__':unittest.main()
