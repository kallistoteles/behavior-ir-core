"""Publish the complete admission rerun and distinguish interleaved diagnostics."""

from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess
import sys

import compare_whole as compare

ROOT=Path(__file__).absolute().parent
OUT=ROOT/'publication'
SPEC='specs/038-core-production-readiness/'
REPORT='status-280-whole-admission-after-serde-boundary.md'
EVIDENCE='evidence/whole-admission-after-serde-boundary280'


def named(diagnostics):
    return Counter((row['message'],owner) for row in diagnostics['primary_diagnostics'] for owner in row['owners'])


def main(base):
    compare.main()
    r=compare.load(ROOT/'whole-comparison.json')
    prev=compare.load(ROOT.parent/'integrated274/publication/audit.json')
    a,b=named(prev['diagnostics']),named(r['diagnostics'])
    removed=a-b
    assert not b-a and sum(removed.values())==13
    assert all('::wire::admission_json::' in owner for _,owner in removed)
    assert (r['old_count'],r['new_count'],r['outcome']['exit'])==(61,48,2) and not r['outcome']['products']
    assert r['diagnostics']['terminal_exception']==['exception Aeneas.Errors.CFailure(_)']
    assert not r['diagnostics']['loop_owners'] and not r['diagnostics']['mixed_groups']
    r['named_diagnostics_removed']=[{'message':msg,'owner':owner,'count':n} for (msg,owner),n in sorted(removed.items())]
    r['named_diagnostics_added']=[]
    OUT.mkdir(mode=0o700)
    names=('compare_whole.py','packet.py','run_whole.py','scope.json','result.json','source-before.json','source-after.json',
           'whole-acquisition-receipt.json','whole-acquisition.stderr','whole280.stdout','whole280.stderr','whole280-receipt.json')
    for name in names:
        shutil.copyfile(ROOT/name,OUT/name)
    (OUT/'audit.json').write_text(json.dumps(r,indent=2)+'\n')
    (OUT/REPORT).write_text(f'''# Stage 280 — Whole admission after the Serde boundary

The complete `admit_wire` root is captured from the staged native tree `{r['source']['tree']}` with explicit opacity for the 19 concrete Serde wrappers already acquired transparently in Stage 279. The unchanged translator reaches 365 of 571 transparent functions in {r['translation']['wall_seconds']:.1f} seconds, exits 2 with `CFailure`, and emits zero Lean files. [Run and audit]({EVIDENCE}/audit.json) · [Raw diagnostics]({EVIDENCE}/whole280.stdout)

The 13 named wire JSON collection diagnostics from Stage 274 are absent. The multiset of all other named diagnostic-and-owner pairs matches that run. Two messages are grouped differently in the parallel log: one block carries both names and the other is unnamed. The primary count drops from 61 to 48. No loop-return or mixed declaration-group failures appear. The diagnostics still identify expression typing and hashing, plus the distinct recursive wire length checker. [Previous full run](status-274-whole-admission-after-namespace.md) · [Checked scoped projection](status-279-compiled-serde-boundary.md)

The scope isolates a checked front-end dependency and locates the remaining whole-admission failure. The full admission theorem, integrated source qualification and intended deployment checks remain open. [Production-readiness ledger](readiness.md)
''')
    ledger=subprocess.check_output(['git','-C',ROOT.parent/'git','cat-file','blob',f'{base}:{SPEC}readiness.md'],timeout=30).decode()
    marker='\n## Immediate implementation boundary\n'
    assert ledger.count(marker)==1
    note=('Stage 280 removes the 13 named wire JSON collections diagnostics from complete admission translation. '
          f'The other 48 persist and complete translation remains open. [Whole admission replay]({REPORT})\n')
    (OUT/'readiness.md').write_text(ledger.replace(marker,'\n'+note+marker))


if __name__=='__main__':
    main(sys.argv[1])
