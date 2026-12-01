"""Discriminate unsafe restoration, ambiguous traces and filesystem-order drift."""
import copy,hashlib,json,sys,unittest
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed,check_inverse_frame,expected_variant_inputs,restore_payload,ordered_payload_index,parse_io_trace
sha=lambda b:hashlib.sha256(b).hexdigest()
class ProfileLogic(unittest.TestCase):
 def test_closed_success_and_expected_compile_failure(self):
  r={'exit_code':0,'stop_reason':None,'tree_empty':True,'group_empty':True,'leftovers_killed':False};a={'source_unchanged':True}
  require_closed(r,a,{0});r['exit_code']=101;require_closed(r,a,{101})
 def test_each_closure_gate_is_required(self):
  r={'exit_code':0,'stop_reason':None,'tree_empty':True,'group_empty':True,'leftovers_killed':False};a={'source_unchanged':True}
  for key,value in [('exit_code',1),('stop_reason','WallLimit'),('tree_empty',False),('group_empty',False),('leftovers_killed',True)]:
   wrong=dict(r);wrong[key]=value
   with self.assertRaises(ValueError):require_closed(wrong,a,{0})
  with self.assertRaises(ValueError):require_closed(r,{'source_unchanged':False},{0})
 def test_exact_inverse_frame(self):
  check_inverse_frame({'a':b'head\nbody\n'},{'a':b'head\ntimer\nbody\nsdk\n'},[{'path':'a','before':'head\n','after':'head\ntimer\n'}],'a',b'sdk\n')
 def test_outside_frame_change_refused(self):
  with self.assertRaises(ValueError):check_inverse_frame({'a':b'head\nbody\n'},{'a':b'head\ntimer\nWRONG\nsdk\n'},[{'path':'a','before':'head\n','after':'head\ntimer\n'}],'a',b'sdk\n')
 def test_ambiguous_patch_refused(self):
  with self.assertRaises(ValueError):check_inverse_frame({'a':b'h\n'},{'a':b'h\nt\nh\nt\nsdk'},[{'path':'a','before':'h\n','after':'h\nt\n'}],'a',b'sdk')
 def test_variant_table_changes_only_named_existing_input(self):
  original=[{'path':'a','bytes':1,'sha256':'old'},{'path':'b','bytes':2,'sha256':'same'}];files=[{'path':'a','after':{'bytes':3,'sha256':'new'}}]
  self.assertEqual(expected_variant_inputs(original,files),[{'path':'a','bytes':3,'sha256':'new'},original[1]])
  with self.assertRaises(ValueError):expected_variant_inputs(original,[{'path':'c','after':{'bytes':3,'sha256':'new'}}])
 def test_exact_restore_payload(self):
  row={'mode':0o644,'before':{'bytes':3,'sha256':sha(b'old')},'after':{'bytes':3,'sha256':sha(b'new')}}
  self.assertEqual(restore_payload(row,b'new',0o644,b'old'),b'old')
 def test_changed_source_mode_or_backup_refuses_restore(self):
  row={'mode':0o644,'before':{'bytes':3,'sha256':sha(b'old')},'after':{'bytes':3,'sha256':sha(b'new')}}
  for current,mode,before in [(b'BAD',0o644,b'old'),(b'new',0o600,b'old'),(b'new',0o644,b'BAD')]:
   with self.assertRaises(ValueError):restore_payload(row,current,mode,before)
 def test_evidence_filename_order_is_deterministic(self):
  a={'z.txt':b'last','a.txt':b'first'};b=dict(reversed(list(a.items())))
  self.assertEqual(ordered_payload_index(a),ordered_payload_index(b))
  self.assertEqual([x['path'] for x in ordered_payload_index(a)],['a.txt','z.txt'])
 def trace(self):return read(guarded(E/'phase-profile-io-001/syscalls.txt')).decode(),Path('/var/tmp/behavior-ir-core036-v2/w039/tmp/endpoint-phase-profile-io-n256-h8')
 def test_recorded_trace_has_complete_attribution(self):
  text,root=self.trace();syncs,renames,groups=parse_io_trace(text,root,8)
  self.assertEqual((len(syncs),len(renames)),(40,13))
  self.assertEqual({x['role']:x['calls'] for x in groups},{'commit_support':4,'commit_transition':4,'delivery':4,'other':28})
 def test_missing_staging_sync_refused(self):
  text,root=self.trace();lines=text.splitlines();index=next(i for i,s in enumerate(lines) if 'fsync(' in s and 'journal-stage-' in s);del lines[index]
  with self.assertRaises(ValueError):parse_io_trace('\n'.join(lines),root,8)
 def test_failed_or_unparsed_sync_refused(self):
  text,root=self.trace();line=next(s for s in text.splitlines() if 'fsync(' in s)
  import re
  wrong=re.sub(r'=\s+0\s+<','= -1 EIO <',line)
  with self.assertRaises(ValueError):parse_io_trace(text.replace(line,wrong,1),root,8)
 def test_lookalike_root_and_parent_traversal_refused(self):
  text,root=self.trace()
  for replacement in [str(root)+'-foreign',str(root)+'/../foreign']:
   with self.assertRaises(ValueError):parse_io_trace(text.replace(str(root),replacement),root,8)
if __name__=='__main__':unittest.main()
