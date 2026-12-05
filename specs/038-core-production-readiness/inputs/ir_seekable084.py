"""One bounded sealed in-process raw representation; persistent bytes stay compressed."""
from contextlib import contextmanager
import fcntl
import mmap
import os
from pathlib import Path
from runner import guarded
from ir_stream084 import checked_reference,decompress_ir

ROOT=Path('/var/tmp/behavior-ir-core036-v2/w039/typing-extractions')
_LEASES={}


@contextmanager
def seekable_ir(compressed,reference):
    compressed=Path(compressed)
    if ({'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'} & set(compressed.parts)
            or '..' in compressed.parts or not compressed.is_absolute() or not compressed.is_relative_to(ROOT)):
        raise ValueError('IRSeekablePath')
    checked_reference(reference)
    size=reference['raw_bytes']
    if size==0:
        raise ValueError('IRSeekableEmpty')
    compressed=guarded(compressed)
    descriptor=os.memfd_create('core038-behavior_core.llbc',os.MFD_ALLOW_SEALING|os.MFD_CLOEXEC)
    resident=None
    try:
        os.ftruncate(descriptor,size)
        with mmap.mmap(descriptor,size,access=mmap.ACCESS_WRITE) as output,compressed.open('rb') as source:
            decompress_ir(source,output,reference)
        seals=fcntl.F_SEAL_WRITE|fcntl.F_SEAL_GROW|fcntl.F_SEAL_SHRINK|fcntl.F_SEAL_SEAL
        fcntl.fcntl(descriptor,fcntl.F_ADD_SEALS,seals)
        if fcntl.fcntl(descriptor,fcntl.F_GET_SEALS)&seals!=seals or os.fstat(descriptor).st_size!=size:
            raise ValueError('IRSeekableIdentity')
        resident=mmap.mmap(descriptor,size,access=mmap.ACCESS_READ)
        # Touch every page, keeping the raw representation visible in the
        # monitored worker's RSS and within its unchanged address-space limit.
        for offset in range(0,size,mmap.PAGESIZE):
            resident[offset]
        info=os.fstat(descriptor)
        _LEASES[descriptor]=(info.st_dev,info.st_ino,size)
        yield descriptor
    finally:
        _LEASES.pop(descriptor,None)
        if resident is not None:resident.close()
        os.close(descriptor)


@contextmanager
def named_input(work,descriptor):
    work=Path(work)
    if ({'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'} & set(work.parts)
            or '..' in work.parts or not work.is_absolute() or not work.is_relative_to(ROOT)
            or type(descriptor) is not int or descriptor not in _LEASES):
        raise ValueError('IRNamedLeaseScope')
    work=guarded(work)
    info=os.fstat(descriptor)
    if (info.st_dev,info.st_ino,info.st_size)!=_LEASES[descriptor]:
        raise ValueError('IRNamedLeaseIdentity')
    alias=work/'behavior_core.llbc'
    target='/proc/self/fd/'+str(descriptor)
    # The only alias is a new owned input name for this live sealed descriptor.
    # Generic source/artifact guards remain unchanged and still reject links.
    os.symlink(target,alias)
    try:
        if os.readlink(alias)!=target:
            raise ValueError('IRNamedLeaseTarget')
        yield alias
    finally:
        if os.readlink(alias)!=target:
            raise ValueError('IRNamedLeaseChanged')
        alias.unlink()
