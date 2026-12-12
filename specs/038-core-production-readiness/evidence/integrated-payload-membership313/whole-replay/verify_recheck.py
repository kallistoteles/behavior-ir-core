"""Verify the bounded whole-admission replay with the preceding raw diagnostic output."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
import tempfile


def binding(data):
    return {'bytes':len(data), 'sha256':sha256(data).hexdigest()}


def unpack(root):
    index = json.loads((root/'archive-index.json').read_bytes())
    assert index['format'] == 'core038.whole-admission-recheck312.v1'
    data = (root/'recheck.tar.xz').read_bytes()
    assert binding(data) == index['archive'] and len(data) < 45_000
    files = {}
    with tarfile.open(fileobj=BytesIO(data), mode='r:xz') as tar:
        for entry in tar:
            assert entry.isfile() and entry.name in index['files'] and entry.name not in files
            assert Path(entry.name).name == entry.name and entry.size < 100_000
            files[entry.name] = tar.extractfile(entry).read()
            assert binding(files[entry.name]) == index['files'][entry.name]
    assert files.keys() == index['files'].keys()
    return files


def verify(root):
    files = unpack(root)
    def read(name):
        return json.loads(files[name])
    previous, first, final = (read(name) for name in ('previous-result.json','first-result.json','recheck-result.json'))
    receipt, baseline_receipt = (read(name) for name in ('receipt.json','previous-receipt.json'))
    settings = read('admission.json')
    assert final['input'] == first['input'] and final['source'] == first['source']
    assert first['source']['tree'] == '0ea0f56e2baee630980ac624ef54f96a68c54ef7'
    assert not final['products'] and final['exit'] == receipt['exit'] == 2 and receipt['stop'] is None
    assert first['exit'] == 137 and settings['prior_result'] == first
    assert previous['exit'] == baseline_receipt['exit'] == 2 and not previous['products']
    assert len(settings['cores']) == 2 and settings['cpu_seconds'] == 640 and settings['wall_seconds'] == 720
    for run, label in ((baseline_receipt,'previous'),(receipt,'recheck')):
        for channel in ('stdout','stderr'):
            assert run[channel] == binding(files[f'{label}.{channel}'])
    assert b'CFailure' in files['recheck.stderr']
    from contextlib import redirect_stdout
    from io import StringIO
    import compare_admission_diagnostics as comparison
    with tempfile.TemporaryDirectory() as work:
        folder = Path(work)
        old, new = (folder/name for name in ('previous.stdout','recheck.stdout'))
        for path in (old,new):
            path.write_bytes(files[path.name])
        capture = StringIO()
        with redirect_stdout(capture):
            comparison.main(old,new)
        actual = json.loads(capture.getvalue())
    assert actual == read('diagnostic-comparison.json')
    assert actual['previous_count'] == 29 and actual['count'] == 27 and not actual['added']
    assert len(actual['removed']) == 2 and actual['families']['behavior_core::admit::typecheck'] == 16
    assert all(len(owners) == 1 and '::typecheck::build_module::' in owners[0] for _, owners in actual['removed'])
    return actual['count']


if __name__ == '__main__':
    folder = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).absolute().parent
    print(f'{verify(folder)} recorded primary diagnostics; two command payload closure diagnostics removed')
