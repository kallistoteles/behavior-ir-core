"""Check the frozen Nix shell manifest and witnessed offline toolchain."""

from hashlib import sha256
import json
from pathlib import Path
import re
import sys

SOURCE = {'commit': '42003d56d72d38ef83177634b52a956372626cd4',
          'tree': '919aa091db78e3a2331f121c0ccd27f77c0e8010'}


def binding(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def verify(receipt, toolchain, store):
    assert receipt['source'] == SOURCE
    assert receipt['exit'] == {'offline_toolchain': 0, 'store_verify': 0, 'offline_profile_rehearsal': 0}
    assert receipt['logs'] == {'offline-toolchain.log': binding(toolchain), 'store-verify.log': binding(store)}
    profile = receipt['active_profile']
    paths = receipt['paths']
    assert len(paths) == 99 and profile in paths
    seen = set()
    todo = [profile]
    while todo:
        path = todo.pop()
        if path not in seen:
            obj = paths[path]
            assert obj['narSize'] > 0 and obj['narHash'].startswith('sha256-')
            seen.add(path)
            todo.extend(obj['references'])
    assert seen == paths.keys()
    checked = re.findall(r"^checking '([^']+)'[.][.][.]$", store.decode(), re.M)
    assert len(checked) == len(seen) and set(checked) == seen
    observed = toolchain.decode()
    for prefix in ('rustc 1.98.1 ', 'cargo 1.98.1 ', 'Python 3.13.15', 'Z3 version 4.16.0 ',
                   '0.16.0', 'ripgrep 15.2.0'):
        assert any(line.startswith(prefix) for line in observed.splitlines()), prefix
    assert any(line.startswith(path + '/') for path in paths if path.endswith('-cargo-zigbuild-0.23.4')
               for line in observed.splitlines())
    assert len(receipt['flake_lock']['object']) == 40
    return {'source': SOURCE, 'paths_verified': len(seen), 'offline_shell': 'passed',
            'active_profile': profile}


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 4:
        raise SystemExit('usage: python3 verify-closure.py MANIFEST TOOLCHAIN_LOG STORE_LOG')
    manifest, toolchain_log, store_log = (Path(arg).read_bytes() for arg in sys.argv[1:])
    print(json.dumps(verify(json.loads(manifest), toolchain_log, store_log), indent=2))
