"""Real FIFO/child closure tests for full-byte transport endpoints."""
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from ir_endpoint084 import with_endpoint
from ir_stream084 import compress_ir

ROOT=Path('/var/tmp/behavior-ir-core036-v2/w039/typing-extractions')
class Endpoint(unittest.TestCase):
 def setup_case(self,name):
  context=tempfile.TemporaryDirectory(dir=ROOT,prefix='endpoint084-'+name+'-')
  self.addCleanup(context.cleanup);work=Path(context.name);fifo=work/'behavior_core.llbc';os.mkfifo(fifo,0o600)
  return work,fifo,work/'behavior_core.llbc.gz',work/'artifact.json'
 def test_actual_encode_decode_streams_identical_complete_bytes(self):
  work,fifo,encoded,metadata=self.setup_case('roundtrip');raw=bytes(range(256))*1024
  def produce():
   with fifo.open('wb') as output:output.write(raw)
   return 'producer-complete'
  self.assertEqual(with_endpoint(work,'encode','encode',fifo,encoded,metadata,dict(os.environ),produce), 'producer-complete')
  def consume():
   with fifo.open('rb') as source:return source.read()
  self.assertEqual(with_endpoint(work,'decode','decode',fifo,encoded,metadata,dict(os.environ),consume),raw)
  self.assertTrue(json.loads((work/'decode.endpoint.json').read_text())['child_waited'])
 def test_action_failure_closes_blocked_child_and_preserves_original_exception(self):
  work,fifo,encoded,metadata=self.setup_case('action-fail')
  def fail():raise OSError('performed action failure')
  with self.assertRaisesRegex(OSError,'performed action failure'):
   with_endpoint(work,'action-fail','encode',fifo,encoded,metadata,dict(os.environ),fail)
  record=json.loads((work/'action-fail.endpoint.json').read_text())
  self.assertFalse(record['action_completed']);self.assertTrue(record['child_waited']);self.assertNotEqual(record['exit_code'],0)
 def test_child_failure_cannot_be_promoted_by_a_successful_consumer(self):
  work,fifo,encoded,metadata=self.setup_case('corrupt')
  out=io.BytesIO();ref=compress_ir(io.BytesIO(b'original'),out,raw_limit=1024,compressed_limit=1024)
  encoded.write_bytes(out.getvalue()+b'changed');metadata.write_text(json.dumps(ref))
  def consume():
   with fifo.open('rb') as source:return source.read()
  with self.assertRaises(ValueError):
   with_endpoint(work,'corrupt','decode',fifo,encoded,metadata,dict(os.environ),consume)
  record=json.loads((work/'corrupt.endpoint.json').read_text())
  self.assertTrue(record['action_completed']);self.assertTrue(record['child_waited']);self.assertNotEqual(record['exit_code'],0)
  self.assertIn('IRTransportCompressedIdentity',(work/'corrupt.stderr.txt').read_text())
 def test_timeout_closes_child_blocked_before_fifo_open(self):
  work,fifo,encoded,metadata=self.setup_case('timeout')
  with self.assertRaises(ValueError):
   with_endpoint(work,'timeout','encode',fifo,encoded,metadata,dict(os.environ),lambda:None,timeout=0.1)
  record=json.loads((work/'timeout.endpoint.json').read_text())
  self.assertTrue(record['timeout']);self.assertTrue(record['child_waited']);self.assertNotEqual(record['exit_code'],0)
if __name__=='__main__':unittest.main()
