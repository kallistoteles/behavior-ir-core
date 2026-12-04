"""Use the retained actual complete-endpoint trace as a parser regression."""
import sys,unittest
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read
OLD=len(sys.argv)>1 and sys.argv.pop(1)=='old'
if OLD:from phase_profile_logic import parse_io_trace as parse
else:from trace_parse077 import parse_io_trace as parse
ROOT=P/'tmp/feedback077-trace256'
class TraceTests(unittest.TestCase):
 def test_complete_trace_accepts_observation_directory_barriers(self):
  syncs,renames,groups=parse(read(P/'feedback077001/syscalls.txt').decode(),ROOT,8)
  self.assertTrue(any('/observations>' in row['raw_line'] for row in syncs))
  self.assertTrue(any('/observations/' in row['raw_line'] for row in syncs));self.assertEqual(len([r for r in renames if r['role']=='commit_transition']),2)
 def test_read_resync_is_distinct_from_event_publication(self):
  # This control isolates classification using a fixture without observation calls.
  fixture='\n'.join(line for line in read(P/'feedback077001/syscalls.txt').decode().splitlines() if '/observations' not in line)+'\n'
  syncs,renames,groups=parse(fixture,ROOT,8);by={r['role']:r for r in groups}
  self.assertEqual(by['commit_transition']['calls'],4)
  self.assertEqual(by['record_read_sync']['calls'],4)
  self.assertEqual(by['commit_support']['calls'],4);self.assertEqual(by['delivery']['calls'],4)
if __name__=='__main__':unittest.main()
