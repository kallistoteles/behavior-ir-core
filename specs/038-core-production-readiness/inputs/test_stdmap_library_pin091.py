"""Actual previous guard must reject a self-consistent but unapproved library table."""
import copy,json,os,sys,unittest
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read
if os.environ.get('STDMAP_PIN_OLD')=='1':from stdmap_proof091 import manifest_rows
else:from stdmap_proof_checked091 import manifest_rows
class LibraryPin(unittest.TestCase):
 def raw(self):return read(P/'dispatch071-library002/manifest.json')
 def test_exact_published_context_passes(self):self.assertEqual(len(manifest_rows(self.raw())['entries']),3600)
 def test_changed_member_hash_with_same_count_and_bytes_rejects(self):
  m=json.loads(self.raw());m['entries'][0]['sha256']='0'*64
  with self.assertRaisesRegex(ValueError,'LibraryManifestPin'):manifest_rows(json.dumps(m).encode())
 def test_unapproved_metadata_also_rejects(self):
  m=json.loads(self.raw());m['hidden_context']='unapproved'
  with self.assertRaisesRegex(ValueError,'LibraryManifestPin'):manifest_rows(json.dumps(m).encode())
if __name__=='__main__':unittest.main()
