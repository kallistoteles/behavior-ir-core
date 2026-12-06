"""Record Linux CPU-clock leaf IP, PID/TID and realtime from one owned child."""

import ctypes
import json
import mmap
import os
from pathlib import Path
import platform
import signal
import struct
import sys

ROOT = Path('/var/tmp/behavior-ir-core036-v2/w039')
SUBJECT = ROOT/'target/release/candidate-endpoint079'
SYS_PERF_EVENT_OPEN_X86_64 = 298
PERF_TYPE_SOFTWARE = 1
PERF_COUNT_SW_CPU_CLOCK = 0
PERF_SAMPLE_IP_TID_TIME = (1 << 0) | (1 << 1) | (1 << 2)
PERF_FLAGS = (1 << 0) | (1 << 5) | (1 << 6) | (1 << 8) | (1 << 12) | (1 << 25)
PERIOD_NS = 1_000_000


def event_open(pid):
    # perf_event_attr through clockid, from the pinned architecture's Linux UAPI.
    attr = bytearray(96)
    struct.pack_into('=IIQQQQQ', attr, 0, PERF_TYPE_SOFTWARE, len(attr),
                     PERF_COUNT_SW_CPU_CLOCK, PERIOD_NS, PERF_SAMPLE_IP_TID_TIME,
                     0, PERF_FLAGS)
    struct.pack_into('=i', attr, 92, 0)  # CLOCK_REALTIME for alignment with strace -ttt.
    libc = ctypes.CDLL(None, use_errno=True)
    arg = (ctypes.c_char * len(attr)).from_buffer(attr)
    fd = libc.syscall(SYS_PERF_EVENT_OPEN_X86_64, ctypes.byref(arg), pid, -1, -1, 8)
    if fd < 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))
    return fd


def run(root, raw, receipt):
    assert platform.machine() == 'x86_64'
    assert root == ROOT/'tmp/endpoint128-profile-filtered/products'
    assert (raw, receipt) == (root.parent/'cpu-records.raw', root.parent/'perf-worker.json')
    read_end, write_end = os.pipe()
    pid = os.fork()
    if pid == 0:
        os.close(write_end)
        try:
            if os.read(read_end, 1) != b'1':
                os._exit(125)
            os.close(read_end)
            os.execv(SUBJECT, [str(SUBJECT),'run',str(root),'256','8','0','2'])
        finally:
            os._exit(126)
    assert pid > 1 and pid != 2217256
    os.close(read_end)
    finished = False
    fd = None
    try:
        fd = event_open(pid)
        page = os.sysconf('SC_PAGE_SIZE')
        with mmap.mmap(fd, 129*page, mmap.MAP_SHARED, mmap.PROT_READ | mmap.PROT_WRITE) as ring:
            os.write(write_end,b'1')
            os.close(write_end)
            write_end = None
            _, status = os.waitpid(pid, 0)
            finished = True
            # The sampled process has exited. No producer can advance the ring.
            head, tail, offset, size = struct.unpack_from('=QQQQ', ring, 1024)
            assert offset == page and size == 128*page and tail == 0 and 0 < head < size
            with raw.open('xb') as stream:
                stream.write(ring[offset:offset+head])
                stream.flush()
                os.fsync(stream.fileno())
        exit_code = os.waitstatus_to_exitcode(status)
        with receipt.open('x') as stream:
            json.dump(dict(pid=pid, exit_code=exit_code, byte_count=head, period_ns=PERIOD_NS,
                           ring_bytes=size, child_finished=True, clock='CLOCK_REALTIME'),stream)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        if exit_code:
            raise SystemExit(1)
    finally:
        if write_end is not None:
            os.close(write_end)
        if not finished:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            os.waitpid(pid, 0)
        if fd is not None:
            os.close(fd)


if __name__ == '__main__':
    run(*(Path(arg) for arg in sys.argv[1:]))
