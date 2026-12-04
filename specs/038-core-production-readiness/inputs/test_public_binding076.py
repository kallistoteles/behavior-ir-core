"""Check actual public-package metadata binding without mutating retained artifacts."""
import copy,json,sys,unittest
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read
from borrowed_public_check076 import validate_public_package
class PublicBinding(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result=json.loads(read(E/'complete-original-endpoint-076.json'))
        cls.root=E/'complete-original-endpoint-076'
    def test_complete_unmodified_public_package_passes(self):
        report=validate_public_package(self.root,self.result)
        self.assertEqual(report['full_original_pairs'],546)
        self.assertEqual(report['measured_operations'],512)
    def test_changed_published_lifecycle_cost_is_rejected(self):
        changed=copy.deepcopy(self.result)
        changed['cohorts'][0]['establishment_ns']+=1
        with self.assertRaisesRegex(AssertionError,'PublishedResultArchiveMismatch'):
            validate_public_package(self.root,changed)
    def test_boolean_metadata_cannot_be_substituted_by_equal_integer(self):
        changed=copy.deepcopy(self.result)
        self.assertIs(changed['cohorts'][0]['resources']['exact_aggregate_peak_available'],False)
        changed['cohorts'][0]['resources']['exact_aggregate_peak_available']=0
        with self.assertRaisesRegex(AssertionError,'PublishedResultArchiveMismatch'):
            validate_public_package(self.root,changed)
if __name__=='__main__':unittest.main()
