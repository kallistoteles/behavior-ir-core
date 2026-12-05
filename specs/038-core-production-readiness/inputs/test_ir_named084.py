"""Only a live sealed lease can receive the owned .llbc input name."""
import io
import os
import tempfile
import unittest
from pathlib import Path
from ir_seekable084 import seekable_ir,named_input
from ir_stream084 import compress_ir

ROOT=Path('/var/tmp/behavior-ir-core036-v2/w039/typing-extractions')
class NamedInput(unittest.TestCase):
 def make(self):
  context=tempfile.TemporaryDirectory(dir=ROOT,prefix='named084-control-');self.addCleanup(context.cleanup)
  root=Path(context.name);path=root/'input.gz';raw=b'complete seekable input'
  with path.open('xb') as output:ref=compress_ir(io.BytesIO(raw),output,raw_limit=1024,compressed_limit=1024)
  return root,path,ref,raw
 def test_owned_name_resolves_to_identical_sealed_bytes_and_is_removed(self):
  root,path,ref,raw=self.make()
  with seekable_ir(path,ref) as fd:
   with named_input(root,fd) as alias:
    self.assertEqual(alias.name,'behavior_core.llbc');self.assertEqual(os.readlink(alias),'/proc/self/fd/'+str(fd))
    with alias.open('rb') as source:self.assertEqual(source.read(),raw)
   self.assertFalse(os.path.lexists(alias));self.assertEqual(os.fstat(fd).st_size,len(raw))
 def test_no_overwrite_and_nonleased_or_out_of_scope_refusal(self):
  root,path,ref,raw=self.make();alias=root/'behavior_core.llbc';alias.write_bytes(b'owned preexisting bytes')
  with seekable_ir(path,ref) as fd:
   with self.assertRaises(FileExistsError):
    with named_input(root,fd):self.fail('overwritten')
  self.assertEqual(alias.read_bytes(),b'owned preexisting bytes')
  for directory,fd in [(root,-1),(Path('/never/access/parameters.bin'),3),(Path('/not-owned'),3)]:
   with self.assertRaises(ValueError):
    with named_input(directory,fd):self.fail('unleased/outofscope')
 def test_alias_removed_after_consumer_exception(self):
  root,path,ref,raw=self.make()
  with seekable_ir(path,ref) as fd:
   with self.assertRaisesRegex(OSError,'performed consumer failure'):
    with named_input(root,fd) as alias:raise OSError('performed consumer failure')
   self.assertFalse(os.path.lexists(alias))
if __name__=='__main__':unittest.main()
