"""Share only owned immutable source bytes, refusing mismatches before linking."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from shared_source084 import share

ROOT=Path('/var/tmp/behavior-ir-core036-v2/w039/source-candidates')
class SharedSource(unittest.TestCase):
 def test_actual_link_preserves_all_bytes_and_metadata(self):
  with tempfile.TemporaryDirectory(dir=ROOT,prefix='share084-control-') as name:
   root=Path(name);source=root/'source.rs';target=root/'target.rs'
   raw=b'owned immutable source\n';source.write_bytes(raw);source.chmod(0o640)
   before=source.stat();share(source,target,hashlib.sha256(raw).hexdigest())
   self.assertEqual(source.read_bytes(),raw);self.assertEqual(target.read_bytes(),raw)
   self.assertEqual(source.stat().st_ino,target.stat().st_ino)
   self.assertEqual(source.stat().st_mode,before.st_mode)
   self.assertEqual(source.stat().st_mtime_ns,before.st_mtime_ns)
   self.assertEqual(source.stat().st_nlink,before.st_nlink+1)
 def test_wrong_hash_refuses_before_creating_destination(self):
  with tempfile.TemporaryDirectory(dir=ROOT,prefix='share084-control-') as name:
   root=Path(name);source=root/'source.rs';target=root/'target.rs';source.write_bytes(b'unchanged')
   with self.assertRaises(ValueError):share(source,target,'0'*64)
   self.assertFalse(target.exists());self.assertEqual(source.stat().st_nlink,1)
 def test_protected_and_out_of_scope_paths_refuse_before_metadata(self):
  for path in [Path('/never/access/parameters.bin'),Path('/never/access/compression_prover_key.bin'),ROOT/'core.mir',ROOT/'feature-before038.json',Path('/not-owned/no-file')]:
   with self.subTest(path=path),self.assertRaises(ValueError):share(path,ROOT/'unused-target','0'*64)
if __name__=='__main__':unittest.main()
