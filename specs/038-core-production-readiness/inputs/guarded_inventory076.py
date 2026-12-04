"""Enumerate regular files with protected names rejected before classification."""
import os
from pathlib import Path
import stat
import sys
R=Path(__file__).absolute().parents[3]
sys.path.insert(0,str(R/'experiments/kernel037'))
from runner import guarded
PROTECTED=frozenset({'parameters.bin','compression_prover_key.bin','core.mir'})

def walk_regular_files(root,*,skip_protected=False,ignored_names=frozenset()):
    with os.scandir(guarded(root)) as entries:
        children=sorted(entries,key=lambda entry:entry.name)
    for entry in children:
        if entry.name in PROTECTED:
            if skip_protected:continue
            raise ValueError('ProtectedInventoryPath')
        if entry.name in ignored_names:continue
        path=guarded(Path(entry.path))
        info=entry.stat(follow_symlinks=False)
        if stat.S_ISDIR(info.st_mode):
            yield from walk_regular_files(path,skip_protected=skip_protected,ignored_names=ignored_names)
        elif stat.S_ISREG(info.st_mode):
            yield path
        else:
            raise ValueError('UnexpectedInventoryEntry')
