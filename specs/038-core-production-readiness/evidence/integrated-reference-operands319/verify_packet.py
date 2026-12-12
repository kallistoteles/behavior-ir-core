"""Verify the reference admission and field lookup evidence from the published archive."""

from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile


def binding(data):
    return {'bytes':len(data), 'sha256':sha256(data).hexdigest()}


def unpack(root):
    index = json.loads((root/'archive-index.json').read_bytes())
    assert index['format'] == 'core038.reference-operands319.v1'
    archive = bytearray()
    for number,row in enumerate(index['parts'],1):
        name = f'stage319.tar.xz.part{number:02}'
        assert row['name'] == name
        part = (root/name).read_bytes()
        assert 0 < len(part) <= 45_000 and binding(part) == row['binding']
        archive.extend(part)
    assert binding(archive) == index['archive'] and len(archive) <= 2 * 1024**2
    files = {}
    with tarfile.open(fileobj=BytesIO(archive),mode='r:xz') as tar:
        for entry in tar:
            path = PurePosixPath(entry.name)
            assert entry.isfile() and entry.size <= 2 * 1024**2
            assert not path.is_absolute() and '..' not in path.parts
            assert entry.name not in files and entry.name in index['files']
            value = tar.extractfile(entry).read()
            assert binding(value) == index['files'][entry.name]
            files[entry.name] = value
    assert files.keys() == index['files'].keys()
    return files


def diagnostic_keys(raw):
    log = re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',raw.decode())
    entries = [item for item in re.finditer(r'^\[Error\] (.*)$',log,re.M)
               if not item[1].startswith('Could not translate the ')]
    counts = Counter()
    for number, item in enumerate(entries):
        end = entries[number+1].start() if number+1 < len(entries) else len(log)
        owners = tuple(dict.fromkeys(re.findall(r"^Name pattern: '(.*)'$",log[item.end():end],re.M)))
        assert len(owners)==1
        counts[item[1],owners] += 1
    return counts


def verify(root):
    files = unpack(root)
    def read(name):
        return json.loads(files[name])
    scopes = {area:read(area+'/result.json') for area in ('field','operand')}
    for area, namespace, label, negative, theorem in (
        ('field','Field318','FieldLookup','WrongFieldLookup','exactFieldLookup'),
        ('operand','Operand319','OperandAdmission','WrongOperandAdmission','exactReferenceOperand'),
    ):
        result = scopes[area]
        assert result['exit']==0 and len(result['products'])==6
        numbered = namespace.lower()
        assert binding(files[f'{area}/{numbered}.llbc']) == result['input']
        raw = read(f'{area}/{numbered}.llbc')['translated']
        assert raw['options']['opaque'] == raw['options']['exclude'] == []
        for unit in ('Types.lean','Funs.lean'):
            assert binding(files[f'{area}/project/{namespace}/{unit}']) == result['products'][unit]
        for proof, code in ((label,0),(f'{area}-fresh-kernel',0),(f'{area}-invalid-proof',1),(negative,1)):
            receipt = read(f'{area}/logs/{proof}.json')
            assert receipt['exit']==code and receipt['log']==binding(files[f'{area}/logs/{proof}.log'])
        assert b'accepted 1 roots' in files[f'{area}/logs/{area}-fresh-kernel.log']
        assert theorem.encode() in files[f'{area}/logs/{area}-invalid-proof.log']
    field = files['field/project/Field318/Funs.lean']
    before = b'    if b\n    then ok (done (self.fields, index))'
    assert field.count(before)==1
    assert files['field/project/Field318/FunsWrongName.lean'] == field.replace(before,before.replace(b'if b',b'if !b'))
    operand = files['operand/project/Operand319/Funs.lean']
    before = b'      else ok false\n    | semantic.types.Type.Enum'
    assert operand.count(before)==1
    assert files['operand/project/Operand319/FunsAcceptOptional.lean'] == operand.replace(before,before.replace(b'ok false',b'ok true'))
    for path in ('reference-field-checks.patch','reference-operand.patch'):
        assert files[path] == (root/path).read_bytes()
    whole = read('whole/result.json')
    assert whole['source'] == scopes['field']['source'] and whole['exit']==2 and not whole['products']
    compare = read('whole/diagnostic-comparison.json')
    old = diagnostic_keys(files['whole/previous.stdout'])
    new = diagnostic_keys(files['whole/whole317.stdout'])
    assert sum(old.values()) == compare['previous_count'] == 23 and sum(new.values()) == compare['count'] == 22
    assert Counter({(label,tuple(owners)):1 for label,owners in compare['removed']}) == old-new
    assert Counter({(label,tuple(owners)):1 for label,owners in compare['added']}) == new-old
    assert len(compare['removed'])==2 and len(compare['added'])==1
    assert compare['added'][0][0]=='Unreachable' and 'finish_operator' in compare['added'][0][1][0]
    construction = read('constructor-attempt/result.json')
    assert construction['exit']==2 and not construction['products']
    assert read('constructor-attempt/composition.json')['parent_tree'] == scopes['operand']['source']['tree']
    messages = diagnostic_keys(files['constructor-attempt/constructor320.stdout'])
    assert sum(messages.values()) == 1 and all(label=='Unreachable' and 'finish_operator' in owners[0] for label,owners in messages)
    observed = files['native/observations.log']
    previous = read('native/previous.json')
    predecessor = previous['composition']['tree']
    libraries = {previous['library']['sha256']}
    for area in ('field','operand'):
        receipt = read(f'native/{area}.json')
        assert receipt['composition']['tree'] == scopes[area]['source']['tree']
        assert receipt['baseline']['log'] == receipt['variant']['log'] == binding(observed)
        assert (receipt['cases'],receipt['accepted']) == (52,16)
        assert receipt['executables'][0] != receipt['executables'][1]
        assert receipt['composition']['parent_tree'] == predecessor
        assert receipt['build']['log'] == binding(files[f'native/{area}-build.log'])
        libraries.add(receipt['library']['sha256'])
        predecessor = receipt['composition']['tree']
    assert len(libraries) == 3
    rows = [json.loads(line) for line in observed.splitlines()]
    assert len(rows) == 52
    expected_fields = ['asset','owner','optAsset','altOwner','optInt','notifications','memo','cost','id','nonexistent','Asset']
    expected_cases = {(op, reverse, field) for op in ('exists','referenced') for reverse in (False,True)
                      for field in [*expected_fields, 0, 2]}
    assert {(row['op'],row['reverse'],row.get('field',row.get('count'))) for row in rows} == expected_cases
    evaluated = 0
    for row in rows:
        field, operation = row.get('field'),row['op']
        outcome = row['result']
        if field is None:
            assert json.loads(outcome['refused'])['errors'][0]['code']=='DECODE_ERROR'
            assert json.loads(outcome['typed_refusal'])['errors'][0]['code']=='TYPE_MISMATCH'
        elif field in ('asset','owner','id') or (operation=='exists' and field in ('optAsset','altOwner')):
            checks = outcome['evaluations']
            assert len(checks)==2
            for may_exist, check in zip((False,True),checks,strict=True):
                allowed = (may_exist or field not in ('optAsset','altOwner')) if operation=='exists' else field!='id'
                assert check['result']==('ALLOW' if allowed else 'DENY')
                if not allowed:
                    assert check['reasons'][0]['code']=='PRECONDITION_FAILED'
                evaluated += 1
        else:
            expected = 'UNKNOWN_FIELD' if field in ('nonexistent','Asset') else 'TYPE_MISMATCH'
            assert json.loads(outcome['refused'])['errors'][0]['code'] == expected
    assert evaluated == 32
    tests = read('native/full-native-test.json')
    cargo_log = files['native/full-native-test.log']
    assert tests['tree']==whole['source']['tree'] and tests['run']['exit']==0 and tests['run']['log']==binding(cargo_log)
    counts = re.findall(rb'^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;',cargo_log,re.M)
    actual = dict(zip(('passed','failed','ignored'),map(sum,zip(*(map(int,row) for row in counts),strict=True)),strict=True))
    assert len(counts)==tests['suites']==81 and actual==tests['totals']=={'passed':568,'failed':0,'ignored':2}
    return {'native':actual,'evaluations':evaluated,'whole_diagnostics':compare['count']}


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).absolute().parent
    print(verify(root))
