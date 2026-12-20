"""Verify the frozen Core candidate's fresh canonical quality receipt."""

from hashlib import sha256
import json
from pathlib import Path
import re
import sys

SOURCE = {'commit': '42003d56d72d38ef83177634b52a956372626cd4',
          'tree': '919aa091db78e3a2331f121c0ccd27f77c0e8010'}
GATES = ('cargo fmt', 'clippy', 'cargo test', 'prepared state work', 'incremental validation work',
         'cargo build', 'determinism check', 'boundary', 'public surface', 'external consumer',
         'workflows', 'terms', 'script tests')
COUNTS = {'cargo test': (1797, 29), 'prepared state work': (15, 0),
          'incremental validation work': (55, 5), 'external consumer': (143, 0)}
RAW_RESULT = re.compile(r'^test result: ok\. (\d+) passed; 0 failed; (\d+) ignored;', re.M)


def canonical_counts(log):
    assert log.splitlines()[0] == f"source tree {SOURCE['tree']}"
    headers = list(re.finditer(r'^gates: ([^\n]+)$', log, re.M))
    assert tuple(header[1] for header in headers) == (*GATES, 'OK')
    assert log[headers[-1].end():].strip() == ''
    sections = {}
    for header, following in zip(headers[:-1], headers[1:], strict=True):
        body = log[header.end():following.start()]
        rows = RAW_RESULT.findall(body)
        assert len(rows) == len(re.findall(r'^test result:', body, re.M))
        counts = tuple(sum(int(row[i]) for row in rows) for i in range(2))
        assert counts == COUNTS.get(header[1], (0, 0)), (header[1], counts)
        sections[header[1]] = dict(zip(('passed', 'ignored'), counts, strict=True))
    return sections


def verify(receipt, raw):
    assert receipt['source'] == SOURCE
    assert receipt['status'] == 'passed' and receipt['exit'] == 0 and receipt['stop'] is None
    assert receipt['unchanged_source'] is True and receipt['cargo_target_started_absent'] is True
    assert receipt['cargo_registry'] == 'copied locked archive cache and index'
    assert set(receipt['inputs']) == {'Cargo.lock', 'consumer/Cargo.lock', 'scripts/gates.sh'}
    assert 0 < receipt['max_scope_bytes'] <= receipt['limits']['scope_bytes']
    assert 0 < receipt['elapsed_seconds'] <= receipt['limits']['wall_seconds']
    assert receipt['log'] == {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}
    gates = canonical_counts(raw.decode())
    assert gates == receipt['gates']
    return {'source': SOURCE, 'gates_passed': len(gates), 'counts': {key: gates[key] for key in COUNTS},
            'seconds': round(receipt['elapsed_seconds'], 1)}


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit('usage: python3 verify-quality.py RECEIPT LOG (with assertions enabled)')
    print(json.dumps(verify(json.loads(Path(sys.argv[1]).read_bytes()), Path(sys.argv[2]).read_bytes()), indent=2))
