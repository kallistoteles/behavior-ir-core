"""Recompute the original action and migration candidate identities independently."""
from hashlib import sha256
import json
from pathlib import Path

here = Path(__file__).absolute().parent
fixtures = here/'fixtures'
refs = json.loads((here/'fixtures.json').read_bytes())
prefix = b'behavior.candidate_transition.v2\0'
fields = ('store','evaluated_history','behavior_version','record',
          'entity_declarations','read_set','read_facts','write_set','write_lifecycle')

def load(name):
    body = (fixtures/name).read_bytes()
    ref = refs[name]
    assert (len(body),sha256(body).hexdigest())==(ref['bytes'],ref['sha256'])
    return json.loads(body)

def identity(value):
    clean = value.copy()
    clean.pop('hash',None)
    raw = json.dumps(clean,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
    return 'sha256:'+sha256(prefix+raw).hexdigest(),len(raw)

rows=[]
for operation in ('finish','activate','migration'):
    if operation=='migration':
        envelope=load('migration-candidate.json')
        content=envelope['content']
        expected=envelope['transition_hash']
    else:
        bundle=load(f'{operation}-support.json')['bundle']
        content={'kind':'action',**{key:bundle.get(key) for key in fields if key!='write_lifecycle'},
                 'write_lifecycle':bundle.get('write_lifecycle',[])}
        if content['read_facts'] is None:
            content['read_facts']={}
        expected=bundle['transition_hash']
    digest, size=identity(content)
    assert digest==expected,operation
    rows.append(dict(operation=operation,identity=digest,canonical_content_bytes=size))
assert len({r['identity'] for r in rows})==3
print(json.dumps(dict(format='core038.endpoint147-fixture-check.v1',
                      confirms_recorded_fixture_identities=True,
                      executes_staged_rust=False,rows=rows),indent=2))
