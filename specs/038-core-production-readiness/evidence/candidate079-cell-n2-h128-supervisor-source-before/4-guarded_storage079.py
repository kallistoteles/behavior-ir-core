"""Name-first storage accounting; immutable forbidden bytes use a declared reserve."""
import os
import stat
import sys
from pathlib import Path

R=Path(__file__).absolute().parents[3]
sys.path.insert(0,str(R/'experiments/kernel037'))
from runner import guarded

PROTECTED=frozenset({'parameters.bin','compression_prover_key.bin'})
# Historical immutable artifact length from retained evidence, never refreshed by stat.
RESERVED={'/var/tmp/behavior-ir-core036-v2/w039/native-typing-mir/core.mir': 50023034}


def footprints(roots, *, seen=None, scan=os.scandir, guard=guarded, reserved=RESERVED):
    roots={name: Path(path).absolute() for name,path in roots.items()}
    if len(set(roots.values()))!=len(roots): raise ValueError('DuplicateInventoryRoot')
    seen=set() if seen is None else seen
    totals={name: 0 for name in roots}
    for role in sorted(roots,key=lambda n:(-len(roots[n].parts),n)):
        root=roots[role]
        excluded={str(other) for other in roots.values() if other!=root and root in other.parents}
        pending=[root]
        while pending:
            directory=pending.pop()
            try:
                with scan(guard(directory)) as entries:
                    children=sorted(entries,key=lambda e:e.name)
            except FileNotFoundError:
                # Registered roots must remain present. A child classified on
                # the previous iteration may disappear during normal worker
                # cleanup; it contributes no remaining bytes to this sample.
                if directory==root:raise
                continue
            for entry in children:
                if entry.path in excluded: continue
                if entry.name in PROTECTED or entry.path in reserved:
                    if entry.path not in reserved: raise ValueError('ProtectedInventoryPath:'+entry.path)
                    marker=('opaque-reserve',entry.path)
                    if marker not in seen:
                        totals[role]+=reserved[entry.path];seen.add(marker)
                    continue
                # The containing directory was guarded; inspect the entry itself
                # without following symlinks, whose own bytes must also count.
                path=Path(entry.path)
                try: info=entry.stat(follow_symlinks=False)
                except FileNotFoundError: continue
                if stat.S_ISDIR(info.st_mode): pending.append(path)
                else:
                    key=(info.st_dev,info.st_ino)
                    if key not in seen: totals[role]+=info.st_size;seen.add(key)
    return totals


def observe(gate):
    roots={k:gate.roots[k] for k in ('cache','temporary','artifacts')}
    seen=set();usage=footprints(roots,seen=seen)
    for path in gate.control_paths:
        if any(path==root or root in path.parents for root in roots.values()): continue
        path=guarded(path)
        info=path.lstat()
        if stat.S_ISDIR(info.st_mode):
            usage['artifacts']+=footprints({'control':path},seen=seen)['control']
        elif (info.st_dev,info.st_ino) not in seen:
            seen.add((info.st_dev,info.st_ino));usage['artifacts']+=info.st_size
    if gate.shared_paths: raise ValueError('UnadmittedSharedStorage')
    usage['shared_store']=0
    return usage,gate._free()


def admit(limits,usage,free,*,cache_growth=0,temporary_growth=0,evidence_growth=0,data_growth=0):
    growth={'cache':cache_growth,'temporary':temporary_growth,'artifacts':evidence_growth}
    if any(type(n) is not int or n<0 for n in [*growth.values(),data_growth]):
        raise ValueError('InvalidProspectiveGrowth')
    for role,key in [('cache','cache_bytes'),('temporary','temporary_bytes'),('artifacts','evidence_bytes')]:
        if usage[role]+growth[role]>limits[key]: raise ValueError('ProspectiveLimit:'+role)
    if sum(usage.values())+sum(growth.values())>limits['combined_bytes']:
        raise ValueError('ProspectiveCombinedLimit')
    if free['root']-cache_growth-temporary_growth<limits['root_admission_bytes']:
        raise ValueError('ProspectiveRootFloor')
    if free['data']-max(data_growth,evidence_growth)<limits['data_admission_bytes']:
        raise ValueError('ProspectiveDataFloor')
