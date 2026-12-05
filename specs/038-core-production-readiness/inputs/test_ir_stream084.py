"""Full bytes and strict bounds for compressed transport, not proof acceptance."""
import copy
import gzip
import hashlib
import io
import unittest
from ir_stream084 import compress_ir,decompress_ir

class IRStream(unittest.TestCase):
 def encode(self,raw,raw_limit=1024**2,compressed_limit=32768):
  out=io.BytesIO();ref=compress_ir(io.BytesIO(raw),out,raw_limit=raw_limit,compressed_limit=compressed_limit)
  return ref,out.getvalue()
 def test_complete_binary_roundtrip_and_independent_digests(self):
  raw=bytes(range(256))*2048;ref,encoded=self.encode(raw)
  self.assertEqual(gzip.decompress(encoded),raw)
  self.assertEqual((ref['raw_bytes'],ref['raw_sha256']),(len(raw),hashlib.sha256(raw).hexdigest()))
  self.assertEqual((ref['compressed_bytes'],ref['compressed_sha256']),(len(encoded),hashlib.sha256(encoded).hexdigest()))
  restored=io.BytesIO();decompress_ir(io.BytesIO(encoded),restored,ref);self.assertEqual(restored.getvalue(),raw)
 def test_raw_and_compressed_overflow_refuse_without_exceeding_output_bound(self):
  for raw,raw_limit,compressed_limit in [(b'x'*4097,4096,4096),(bytes(range(256))*100,65536,24)]:
   out=io.BytesIO()
   with self.assertRaises(ValueError):compress_ir(io.BytesIO(raw),out,raw_limit=raw_limit,compressed_limit=compressed_limit)
   self.assertLessEqual(len(out.getvalue()),compressed_limit)
 def test_changed_transport_rejected_before_any_decoded_output(self):
  ref,encoded=self.encode(b'original')
  out=io.BytesIO()
  with self.assertRaises(ValueError):decompress_ir(io.BytesIO(encoded+b'changed'),out,ref)
  self.assertEqual(out.getvalue(),b'')
 def test_wrong_raw_identity_and_invalid_boolean_bounds_refuse(self):
  ref,encoded=self.encode(b'original');wrong=dict(ref,raw_sha256='0'*64)
  with self.assertRaises(ValueError):decompress_ir(io.BytesIO(encoded),io.BytesIO(),wrong)
  for key in ['raw_max_bytes','compressed_max_bytes','raw_bytes','compressed_bytes']:
   wrong=dict(ref);wrong[key]=True
   with self.subTest(key=key),self.assertRaises(ValueError):decompress_ir(io.BytesIO(encoded),io.BytesIO(),wrong)
  for raw_limit,compressed_limit in [(True,1024),(1024,True),(256*1024**2+1,1024),(1024,32*1024**2+1)]:
   out=io.BytesIO()
   with self.assertRaises(ValueError):compress_ir(io.BytesIO(b'x'),out,raw_limit=raw_limit,compressed_limit=compressed_limit)
   self.assertEqual(out.getvalue(),b'')
 def test_performed_short_write_and_flush_failure_cannot_return_a_reference(self):
  class Short(io.BytesIO):
   def write(self,raw):return super().write(raw[:-1])
  class BadFlush(io.BytesIO):
   def flush(self):raise OSError('performed flush failure')
  for output in [Short(),BadFlush()]:
   with self.subTest(output=type(output).__name__),self.assertRaises(OSError):compress_ir(io.BytesIO(b'payload'),output,raw_limit=1024,compressed_limit=1024)
if __name__=='__main__':unittest.main()
