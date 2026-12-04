"""Bounded ELF symbol-table lookup for the closed actual abort trace."""
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import struct
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded, allocation_check, GateRunner37
from run import select_profile, select_allocation
from guarded_storage079 import observe, admit
from phase_profile_logic import require_closed
from retention_io068 import sync_retained
from admission_symbolize080 import bounded_tool


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    assert not guarded(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (120, 120))
    resource.setrlimit(resource.RLIMIT_AS, (1024**3, 1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (32 * 1024**2, 32 * 1024**2))
    stage = guarded(P / 'admission080-elf001')
    stage.mkdir(mode=0o700, exist_ok=False)
    source = read(Path(__file__))
    dependency = read(F / 'inputs/admission_symbolize080.py')
    guarded(stage / 'controller.py').write_bytes(source)
    guarded(stage / 'tool-guard-before.py').write_bytes(dependency)
    allocation = select_allocation(F, 'phase56')
    allocation_check(allocation)
    profile, profile_sha = select_profile(F, 'data-reserve3824')
    gate = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
    gate.control_paths = (F,)
    usage, free = observe(gate)
    growth = dict(cache_growth=1024**2, temporary_growth=0,
                  evidence_growth=64 * 1024, data_growth=64 * 1024)
    admit(gate.limits, usage, free, **growth)
    guarded(stage / 'preflight.json').write_text(json.dumps(dict(usage=usage,
        free=free, prospective_growth=growth, controller_sha256=sha(source))) + '\n')
    receipt_raw = read(E / 'admission080-stack002/receipt.json')
    after_raw = read(E / 'admission080-stack002-source-after.json')
    require_closed(json.loads(receipt_raw), json.loads(after_raw), {1})
    work = P / 'typing-extractions/admission080stack002'
    command = json.loads(read(work / 'result.json'))['commands'][0]
    stderr = read(work / 'charon.stderr.txt')
    assert (len(stderr), sha(stderr)) == (command['stderr_bytes'], command['stderr_sha256'])
    assert stderr.count(b'[CORE038-STACK080-BEGIN]') == stderr.count(b'[CORE038-STACK080-END]') == 1
    trace = stderr.split(b'[CORE038-STACK080-BEGIN]', 1)[1].split(b'[CORE038-STACK080-END]', 1)[0].decode()
    driver = json.loads(read(F / 'inputs/tools.json'))['analysis']['charon-driver']
    identity = bounded_tool(Path(driver['path']))
    assert identity['sha256'] == driver['sha256']
    pattern = re.compile(re.escape(driver['path']) + r'\(\+(0x[0-9a-f]+)\) \[0x[0-9a-f]+\]')
    offsets = [int(match[1], 16) for line in trace.splitlines() if (match := pattern.fullmatch(line))]
    assert 1 <= len(offsets) <= 64
    targets = sorted(set(offset - 1 for offset in offsets))
    path = guarded(Path(driver['path']))
    size = path.stat().st_size
    with path.open('rb') as stream:
        def segment(offset, length):
            assert 0 <= offset <= size and 0 <= length <= 32 * 1024**2
            assert offset + length <= size
            stream.seek(offset)
            raw = stream.read(length)
            assert len(raw) == length
            return raw

        header_raw = segment(0, 64)
        header = struct.unpack('<16sHHIQQQIHHHHHH', header_raw)
        assert header[0][:6] == b'\x7fELF\x02\x01' and header[1] == 3
        assert header[9] == 56 and 0 < header[10] < 256
        programs_raw = segment(header[5], header[9] * header[10])
        programs = [struct.unpack_from('<IIQQQQQQ', programs_raw, i * 56) for i in range(header[10])]
        assert min(row[3] for row in programs if row[0] == 1) == 0
        assert header[11] == 64 and 0 < header[12] < 4096
        sections_raw = segment(header[6], header[11] * header[12])
        sections = [struct.unpack_from('<IIQQQQIIQQ', sections_raw, i * 64) for i in range(header[12])]
        tables = [row for row in sections if row[1] == 2]
        assert len(tables) == 1
        table = tables[0]
        assert table[9] == 24 and table[5] % 24 == 0 and table[6] < len(sections)
        symbols_raw = segment(table[4], table[5])
        strings = sections[table[6]]
        assert strings[1] == 3
        strings_raw = segment(strings[4], strings[5])
    matches = {target: [] for target in targets}
    for offset in range(0, len(symbols_raw), 24):
        name, info, other, section, address, length = struct.unpack_from('<IBBHQQ', symbols_raw, offset)
        if info & 15 != 2 or not section or not length:
            continue
        covered = [target for target in targets if address <= target < address + length]
        if not covered:
            continue
        assert name < len(strings_raw)
        end = strings_raw.find(b'\0', name)
        assert name <= end < len(strings_raw)
        value = strings_raw[name:end].decode()
        for target in covered:
            matches[target].append(dict(symbol=value, begin=address, bytes=length))
    assert all(1 <= len(values) <= 16 for values in matches.values())
    mangled = sorted({row['symbol'] for values in matches.values() for row in values})
    demangler = bounded_tool(Path('/nix/store/0fdc105g1896ganr8916rsjxhvr9qv5b-binutils-wrapper-2.46/bin/c++filt'))
    argv = [demangler['path'], '--format=rust', '--no-strip-underscore']
    child = subprocess.run(argv, input=('\n'.join(mangled) + '\n').encode(), capture_output=True, timeout=30)
    guarded(stage / 'demangle.stdout.txt').write_bytes(child.stdout)
    guarded(stage / 'demangle.stderr.txt').write_bytes(child.stderr)
    assert child.returncode == 0
    demangled = child.stdout.decode().splitlines()
    assert len(demangled) == len(mangled)
    meanings = dict(zip(mangled, demangled))
    rows = [dict(captured_return_pc=hex(value), call_site_pc=hex(value - 1),
        symbols=[dict(**row, demangled=meanings[row['symbol']]) for row in matches[value - 1]]) for value in offsets]
    assert bounded_tool(Path(driver['path'])) == identity
    assert read(F / 'inputs/admission_symbolize080.py') == dependency
    report = dict(format='core038.admission080-elf-symbolization.v1', run='admission080-stack002',
        driver=identity, demangler=demangler, command=argv, controller_sha256=sha(source),
        dependency_sha256=sha(dependency), receipt_sha256=sha(receipt_raw),
        source_after_sha256=sha(after_raw), charon_stderr_sha256=sha(stderr),
        elf_type='ET_DYN', minimum_load_virtual_address=0,
        symbol_table_bytes=len(symbols_raw), string_table_bytes=len(strings_raw),
        frames=rows, captured_driver_frames=len(rows), resolved_driver_frames=len(rows),
        scope='Actual capped allocation-abort trace. Exact ELF STT_FUNC symbol intervals cover each adjusted return PC; GNU c++filt supplies Rust names. This identifies the active stack, not accumulated byte attribution, the current user Rust body, a general bound, native semantic correspondence or proof validity. The earlier GNU addr2line attempt remains unresolved.',
        whole_product_complete=False)
    target = guarded(E / 'admission080-elf-symbolization001.json')
    with target.open('x') as out:
        out.write(json.dumps(report, indent=2) + '\n')
    guarded(stage / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    sync_retained([stage / name for name in ['controller.py', 'tool-guard-before.py', 'preflight.json',
        'demangle.stdout.txt', 'demangle.stderr.txt', 'result.json']] + [target], [stage, E])
    print(json.dumps(dict(run=report['run'], captured_driver_frames=len(rows),
        resolved_driver_frames=len(rows), result=str(target), whole_product_complete=False)))


if __name__ == '__main__':
    main()
