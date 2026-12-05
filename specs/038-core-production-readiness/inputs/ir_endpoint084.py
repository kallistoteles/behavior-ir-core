"""Wait or close the one owned Python FIFO endpoint on every action outcome."""
import json
from pathlib import Path
import resource
import subprocess
import sys

R=Path('/data/repos/behavior-ir-core-033')
F=R/'specs/038-core-production-readiness'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import guarded
from admission_native081 import checked_file


def with_endpoint(work,label,mode,fifo,compressed,metadata,env,action,*,timeout=10):
    work=Path(work)
    if (not work.is_relative_to(Path('/var/tmp/behavior-ir-core036-v2/w039/typing-extractions'))
            or not label.replace('-','').replace('_','').isalnum() or mode not in ['encode','decode']
            or type(timeout) not in [int,float] or not 0<timeout<=30):
        raise ValueError('IREndpointArguments')
    work=guarded(work)
    argv=[sys.executable,'-B',str(F/'inputs/ir_stream084.py'),mode,str(fifo),str(compressed),str(metadata)]
    process=None;completed=False;expired=False;waited=False
    stdout=guarded(work/(label+'.stdout.txt'));stderr=guarded(work/(label+'.stderr.txt'))
    def restrict():
        resource.setrlimit(resource.RLIMIT_CORE,(0,0))
        resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,)*2)
        resource.setrlimit(resource.RLIMIT_FSIZE,(32*1024**2,)*2)
    try:
        with stdout.open('xb') as out,stderr.open('xb') as err:
            process=subprocess.Popen(argv,cwd=work,env=env,stdout=out,stderr=err,preexec_fn=restrict)
            result=action();completed=True
    finally:
        if process is not None:
            if completed:
                try:process.wait(timeout=timeout);waited=True
                except subprocess.TimeoutExpired:expired=True
            if not waited:
                if process.poll() is None:process.terminate()
                try:process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill();process.wait(timeout=5)
                waited=True
        record=dict(argv=argv,exit_code=None if process is None else process.returncode,
            action_completed=completed,timeout=expired,child_waited=waited,
            stdout=checked_file(stdout,32*1024**2),stderr=checked_file(stderr,32*1024**2))
        guarded(work/(label+'.endpoint.json')).write_text(json.dumps(record)+'\n')
    if expired or process is None or type(process.returncode) is not int or process.returncode!=0:
        raise ValueError('IREndpointFailed:'+label)
    return result
