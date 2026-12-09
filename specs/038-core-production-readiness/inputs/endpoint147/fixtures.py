"""Rebind exact closed baseline products and the published migration fixture."""
from hashlib import sha256
import json
from pathlib import Path

here = Path(__file__).absolute().parent
repo = Path('/data/repos/behavior-ir-core-033')
baseline = Path('/dev/shm/core038-endpoint146-baseline/result.json')
r = json.loads(baseline.read_bytes())
assert r['status'] == 'passed'
assert all(c['exit_code']==0 and c['group_empty'] and c['stop_reason'] is None for c in r['commands'].values())
products = r['results']['handoff']['exact_products']
assert len(products)==22
fixtures = here/'fixtures'
fixtures.mkdir(mode=0o700)
records={}
for index,name in enumerate(('finish','activate')):
    row=products[f'journal/operation-operation-{index:04d}.json']
    src=Path(row['path'])
    assert src.name==f'operation-operation-{index:04d}.json'
    body=src.read_bytes()
    assert (len(body),sha256(body).hexdigest())==(row['bytes'],row['sha256'])
    dst=fixtures/f'{name}-support.json'
    dst.write_bytes(body)
    records[dst.name]=row
original = repo/'tests/fixtures/governance-v2/history-verifier-0.10/migration-backend/store.json'
raw = original.read_bytes()
assert len(raw)<2*1024**2
def walk(value):
    if isinstance(value, dict):
        if value.get('format')=='behavior.governance_candidate.v2':
            yield value
        else:
            for element in value.values():
                yield from walk(element)
    elif isinstance(value,list):
        for element in value:
            yield from walk(element)
candidate,=walk(json.loads(raw))
assert candidate['content']['kind']=='migration'
path=fixtures/'migration-candidate.json'
path.write_text(json.dumps(candidate,ensure_ascii=False,separators=(',',':')))
records[path.name]=dict(source=str(original),source_bytes=len(raw),source_sha256=sha256(raw).hexdigest(),
                        bytes=path.stat().st_size,sha256=sha256(path.read_bytes()).hexdigest())
(here/'fixtures.json').write_text(json.dumps(records,indent=2)+'\n')
