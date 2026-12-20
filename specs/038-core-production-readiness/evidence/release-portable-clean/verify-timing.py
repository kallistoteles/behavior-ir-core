"""Recompute the qualification quantiles from the retained portable-kit samples."""

import json
from pathlib import Path
import sys

SOURCE = {'commit': '42003d56d72d38ef83177634b52a956372626cd4',
          'tree': '919aa091db78e3a2331f121c0ccd27f77c0e8010'}
KIT = '9fec3f6a164e5720bf0be466a0401fa2a96d0702080039497d24ce76b9718701'
LABEL = 'guest-ext4-portable-quiet-recheck'
ORDER = [('n2-h8', 2, 8), ('n256-h8', 256, 8), ('n2-h128', 2, 128),
         ('n256-h128', 256, 128), ('n256-h8', 256, 8)]
LIMIT_NS = 65_000_000


def verify(result):
    actual = result['review']
    launch = result['launch']
    assert actual['source'] == SOURCE and launch['kit_sha256'] == KIT
    assert launch['release_worker_status'] == 'passed' and launch['release_worker_exit'] == 0
    assert actual['host_label'] == LABEL and actual['mount'][1] == 'ext4'
    assert actual['worker_cpu'] == launch['worker_cpu'] == 4
    assert actual['controller_cpus'] == launch['controller_cpus'] == [6, 7]
    assert actual['products'] == 3721 and actual['resident_restarts'] == 6 and actual['prefix_restarts'] == 16
    p50, p95 = [], []
    for (name, population, history), trial in zip(ORDER, result['cells'], strict=True):
        assert (trial['name'], trial['population'], trial['initial_history']) == (name, population, history)
        warmup = trial['warmup_ns']
        valid = trial['complete_ns']
        assert len(warmup) == 8 and len(valid) == 128
        assert all(type(sample) is int and sample > 0 for sample in warmup + valid)
        ordered = sorted(valid)
        p50.append(ordered[(50 * len(valid) + 99) // 100 - 1])
        p95.append(ordered[(95 * len(valid) + 99) // 100 - 1])
        assert (trial['p50_ns'], trial['p95_ns']) == (p50[-1], p95[-1])
    passed = sum(value <= LIMIT_NS for value in p95)
    assert p95 == actual['p95_ns']
    assert actual['latency'] == {'limit_ns': LIMIT_NS, 'passing': passed, 'measured': 5, 'passed': passed == 5}
    return {'source': SOURCE, 'products': actual['products'], 'resident_restarts': actual['resident_restarts'],
            'prefix_restarts': actual['prefix_restarts'], 'p50_ns': p50, 'p95_ns': p95,
            'trials_within_65_ms': passed}


if __name__ == '__main__':
    assert __debug__
    print(json.dumps(verify(json.loads(Path(sys.argv[1]).read_bytes())), indent=2))
