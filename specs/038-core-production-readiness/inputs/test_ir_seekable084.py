"""Real sealed/seekable memory leases preserve bytes and close after failure."""
import hashlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from ir_seekable084 import seekable_ir
from ir_stream084 import compress_ir

ROOT=Path('/var/tmp/behavior-ir-core036-v2/w039/typing-extractions')
class Seekable(unittest.TestCase):
 def make(self):
  context=tempfile.TemporaryDirectory(dir=ROOT,prefix='seekable084-control-');self.addCleanup(context.cleanup)
  root=Path(context.name);path=root/'input.gz';raw=bytes(range(256))*1024
  with path.open('xb') as output:ref=compress_ir(io.BytesIO(raw),output,raw_limit=1024**2,compressed_limit=32768)
  return root,path,ref,raw
 def test_actual_child_reads_seeks_and_cannot_modify_sealed_bytes(self):
  root,path,ref,raw=self.make();before=set(root.iterdir())
  with seekable_ir(path,ref) as fd:
   self.assertEqual(os.pread(fd,len(raw),0),raw)
   self.assertEqual(os.lseek(fd,0,os.SEEK_END),len(raw))
   with self.assertRaises(OSError):os.write(fd,b'changed')
   with self.assertRaises(OSError):os.ftruncate(fd,len(raw)+1)
   script='import os,sys,hashlib; fd=int(sys.argv[1]); os.lseek(fd,0,0); raw=os.read(fd,2**20); print(hashlib.sha256(raw).hexdigest()); print(os.lseek(fd,0,os.SEEK_END))'
   child=subprocess.run([sys.executable,'-B','-c',script,str(fd)],pass_fds=(fd,),capture_output=True,timeout=10)
   self.assertEqual(child.returncode,0);self.assertEqual(child.stdout.decode().splitlines(),[hashlib.sha256(raw).hexdigest(),str(len(raw))])
  with self.assertRaises(OSError):os.fstat(fd)
  self.assertEqual(set(root.iterdir()),before)
 def test_lease_closes_after_consumer_exception(self):
  root,path,ref,raw=self.make()
  with self.assertRaisesRegex(OSError,'performed consumer failure'):
   with seekable_ir(path,ref) as fd:raise OSError('performed consumer failure')
  with self.assertRaises(OSError):os.fstat(fd)
 def test_corrupt_bytes_and_protected_paths_refuse_without_yielding(self):
  root,path,ref,raw=self.make();path.write_bytes(path.read_bytes()+b'changed')
  with self.assertRaises(ValueError):
   with seekable_ir(path,ref):self.fail('corrupt data yielded')
  for path in [Path('/never/access/parameters.bin'),Path('/never/access/compression_prover_key.bin'),ROOT/'core.mir',Path('/not-owned/no-file')]:
   with self.subTest(path=path),self.assertRaises(ValueError):
    with seekable_ir(path,ref):self.fail('protected/out-of-scope data yielded')
if __name__=='__main__':unittest.main()
