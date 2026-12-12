"""Verify the bounded Aeneas projector diagnostic and the unchanged-input controls."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile


def binding(data):
    return {'bytes':len(data),'sha256':sha256(data).hexdigest()}


def unpack(root):
    index = json.loads((root/'archive-index.json').read_bytes())
    assert index['format']=='core038.projector-trial323.v1'
    archive = bytearray()
    for number,row in enumerate(index['parts'],1):
        name = f'stage323.tar.xz.part{number:02}'
        assert row['name']==name
        part = (root/name).read_bytes()
        assert 0<len(part)<=45_000 and binding(part)==row['binding']
        archive.extend(part)
    assert binding(archive)==index['archive'] and len(archive)<3*1024**2
    files = {}
    with tarfile.open(fileobj=BytesIO(archive),mode='r:xz') as tar:
        for entry in tar:
            path = PurePosixPath(entry.name)
            assert entry.isfile() and entry.size<=16*1024**2 and not path.is_absolute()
            assert '..' not in path.parts and entry.name in index['files'] and entry.name not in files
            data = tar.extractfile(entry).read()
            assert binding(data)==index['files'][entry.name]
            files[entry.name]=data
    assert files.keys()==index['files'].keys()
    return files


def clean(raw):
    return re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',raw.decode())


def verify(root):
    files = unpack(root)
    def read(name):
        return json.loads(files[name])
    baseline = read('pinned/constructor320-result.json')
    emit = read('pinned/constructor-trace322-result.json')
    assert baseline['source']==emit['source'] and baseline['input']==emit['input']
    assert emit['exit']==baseline['exit']==2 and not emit['products'] and not baseline['products']
    pinned_log = clean(files['pinned/constructor-trace322.stdout'])
    assert '[Error] Unreachable' in pinned_log and 'Compiler source: aeneas/interp/InterpExpansion.ml, line 125' in pinned_log
    sole_trial = read('pinned/constructor321-result.json')
    native = read('pinned/constructor321-native.json')
    assert sole_trial['exit']==2 and not sole_trial['products'] and native['composition']['tree']==sole_trial['source']['tree']
    assert native['cases']==52 and native['accepted']==16 and native['baseline']['log']==native['variant']['log']
    assert 'Unreachable' in clean(files['pinned/constructor321.stdout'])
    constructor_native = read('pinned/constructor320-native.json')
    assert constructor_native['composition']['tree']==baseline['source']['tree']
    assert (constructor_native['cases'],constructor_native['accepted'])==(52,16)
    assert constructor_native['variant']['log']==constructor_native['baseline']['log']==native['baseline']['log']
    assert native['variant']['log']==binding(files['pinned/constructor321-native.log'])
    assert files['source/projector-guard.patch']==(root/'projector-guard.patch').read_bytes()

    original = files['source/projector-original.ml'].decode()
    start = original.index('        | AProjBorrows { proj; loans }, BorrowProj ->')
    stop = original.index('        | AProjLoans _, BorrowProj',start)
    branch = original[start:stop]
    needle = '            [%cassert] span (loans = []) "Unreachable";'
    assert branch.count(needle)==1 and branch.count('if proj.sv_id = original_sv.sv_id then')==1
    control = '''            [%cassert] span (loans = [])
              (if proj.sv_id = original_sv.sv_id then "Selected borrow projection has retained loans"
               else "Unrelated borrow projection has retained loans");'''
    guard = '''            [%cassert] span
              (proj.sv_id <> original_sv.sv_id || loans = [])
              "Selected borrow projection has retained loans";'''
    assert files['source/projector-diagnostic.ml'].decode()==original[:start]+branch.replace(needle,control)+original[stop:]
    assert files['source/projector-guarded.ml'].decode()==original[:start]+branch.replace(needle,guard)+original[stop:]
    packages = {}
    for arm in ('diagnostic','guarded'):
        compile_run = read(f'compiler/{arm}-compiler.json')
        replay = read(f'{arm}/result.json')
        assert compile_run['build']['exit']==0 and compile_run['build']['stop'] is None
        assert compile_run['source']==binding(files[f'source/projector-{arm}.ml'])
        assert compile_run['compiler']==replay['compiler']
        assert '-strict-joins' in replay['options'] and '-print-error-emitters' in replay['options']
        for label in ('field318','operand319','constructor320'):
            check = replay['checks'][label]
            receipt = read(f'{arm}/{label}-receipt.json')
            assert receipt['exit']==check['exit'] and receipt['stop'] is None
            for channel in ('stdout','stderr'):
                assert receipt[channel]==binding(files[f'{arm}/{label}.{channel}'])
            if label!='constructor320':
                assert check==read(f'pinned/{label}-result.json') and check['exit']==0
            else:
                assert check['source']==baseline['source'] and check['input']==baseline['input']
        packages[arm] = replay
    assert packages['diagnostic']['compiler']!=packages['guarded']['compiler']
    diagnostic = packages['diagnostic']['checks']['constructor320']
    trial = packages['guarded']['checks']['constructor320']
    assert diagnostic['exit']==2 and not diagnostic['products']
    assert 'Unrelated borrow projection has retained loans' in clean(files['diagnostic/constructor320.stdout'])
    assert 'Unrelated borrow projection has retained loans' not in clean(files['guarded/constructor320.stdout'])
    assert trial['exit']==2 and not trial['products']
    assert "could not find the information for item 'zip'" in clean(files['guarded/constructor320.stdout'])
    assert 'Compiler source: aeneas/extract/Extract.ml' in clean(files['guarded/constructor320.stdout'])
    assert re.search(r'Post-processed translated transparent functions:[^\n]+95/95',clean(files['guarded/constructor320.stderr']))
    return {'unchanged_controls':2,'guarded_exit':trial['exit'],'guarded_products':len(trial['products'])}


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).absolute().parent
    print(verify(root))
