"""Qualify the completed generic replay build; never promote its failed proof producer."""
import hashlib,json,os,stat,sys
from datetime import datetime
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');PRODUCER=P/'stdmap091-proof-checked001'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
from admission_native081 import checked_file,checked_tool
from kernel_literal_replay_v2 import SOURCE
from replay_window091 import require_build_window
sha=lambda b:hashlib.sha256(b).hexdigest()
def qualify(sdk):
 sdk=Path(sdk);config=json.loads(read(F/'inputs/semantic-model-tools.json'))
 if str(sdk)!=config['sdk']:raise ValueError('ReplaySDKPin')
 receipt=read(E/'stdmap091-proof-checked001/receipt.json');after=read(E/'stdmap091-proof-checked001-source-after.json');require_closed(json.loads(receipt),json.loads(after),{1})
 source=PRODUCER/'project/KernelLiteralReplay.lean';c_source=PRODUCER/'project/KernelLiteralReplay.c';binary=PRODUCER/'compiled/kernel-literal-replay'
 closed=json.loads(receipt);start=int(datetime.fromisoformat(closed['started_at_utc']).timestamp()*10**9);finish=int(datetime.fromisoformat(closed['finished_at_utc']).timestamp()*10**9)
 for path in [source,c_source,binary]:require_build_window(guarded(path).lstat().st_mtime_ns,start,finish)
 if read(source)!=SOURCE.encode():raise ValueError('ReplaySourcePin')
 commands=[]
 expected=[('compile-kernel-replay',[str(sdk/'bin/lean'),'-j1','-M4096','-R',str(PRODUCER/'project'),'-c',str(c_source),str(source)]),('link-kernel-replay',[str(sdk/'bin/leanc'),str(c_source),'-o',str(binary),'-L'+str(sdk/'lib'),'-lLeanExport'])]
 for label,argv in expected:
  raw=read(PRODUCER/'check'/label/'result.json');row=json.loads(raw)
  if type(row.get('exit_code')) is not int or row['exit_code']!=0 or row['argv']!=argv:raise ValueError('ReplayBuildRecord')
  commands.append(dict(label=label,sha256=sha(raw),exit_code=0))
 compiler=json.loads(read(R/'experiments/transition-study036/native-environment-inputs-v2.json'))['tools']['cc'];checked_tool(compiler)
 info=guarded(binary).lstat()
 if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or not (0<info.st_size<=512*1024**2):raise ValueError('ReplayBinaryKind')
 with guarded(binary).open('rb') as raw:
  if raw.read(4)!=b'\x7fELF':raise ValueError('ReplayBinaryKind')
 return dict(format='core038.replay-tool091.v1',sdk=str(sdk),sdk_archive_sha256=config['archive_sha256'],source=dict(path=str(source),bytes=len(SOURCE.encode()),sha256=sha(SOURCE.encode())),c_source=checked_file(c_source,32*1024**2),binary=checked_file(binary,512*1024**2),compiler=compiler,build_commands=commands,producer_receipt_sha256=sha(receipt),producer_source_after_sha256=sha(after),producer_worker_exit_code=1,scope='Reuse the completed source/compiler-bound generic tool build only. Its producer remains a failed proof run. Every actual proof starts a new process and default kernel; input type/axiom/export checks and wrong-proof rejection remain required.',whole_product_complete=False)
def validate(reference,sdk):
 if not isinstance(reference,dict) or reference!=qualify(sdk):raise ValueError('ReplayToolChanged')
 return reference
