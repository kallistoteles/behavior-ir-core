"""Virtual proc entries: no real unrelated-process access in either control."""
import os,sys,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
import runner
import recorder
candidate='--candidate' in sys.argv
if candidate:sys.argv.remove('--candidate');import guarded_process079 as target
else:target=recorder
scan=target.proc_rows if candidate else target._proc_rows
class Entry:
    def __init__(self,name,text=None):self.name=name;self.text=text
    def __truediv__(self,key):
        if self.name=='2217256':raise AssertionError('ProtectedProcessMetadataAccess')
        assert key=='stat';return self
    def read_text(self):
        if isinstance(self.text,BaseException):raise self.text
        return self.text
class Root:
    def __init__(self,entries):self.entries=entries
    def iterdir(self):return iter(self.entries)
def row():
    fields=['0']*24
    for k,v in {0:'S',1:'11',2:'22',11:'20',12:'5',17:'2',19:'1234',20:'10240',21:'3'}.items():fields[k]=v
    return '123 (worker with spaces) '+' '.join(fields)
class ProcessGuard(unittest.TestCase):
    def run_rows(self,entries):
        with patch.object(target,'Path',lambda name:Root(entries)):
            return scan()
    def test_reserved_entry_is_skipped_before_any_stat_path_access(self):
        self.assertEqual(self.run_rows([Entry('2217256')]),{})
    def test_other_complete_process_observations_are_preserved(self):
        ticks=os.sysconf('SC_CLK_TCK');page=os.sysconf('SC_PAGE_SIZE')
        self.assertEqual(self.run_rows([Entry('123',row())]),{123:dict(pid=123,ppid=11,pgrp=22,start_ticks=1234,state='S',virtual_bytes=10240,rss_bytes=3*page,user_cpu_ns=int(20*10**9/ticks),system_cpu_ns=int(5*10**9/ticks),threads=2)})
    def test_vanished_malformed_and_nonnumeric_entries_remain_ignored(self):
        self.assertEqual(self.run_rows([Entry('self'),Entry('124',FileNotFoundError()),Entry('125','malformed'),Entry('126',PermissionError())]),{})
if __name__=='__main__':unittest.main()
