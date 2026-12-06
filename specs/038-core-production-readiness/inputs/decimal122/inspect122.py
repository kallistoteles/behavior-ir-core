"""Read-only inventory of exact decoder instance arguments and syntactic calls."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).absolute().parent
P = HERE.parents[4]
ROOT = P / 'tmp/decimal-decoder122-primitive'
REF = ROOT / 'result.json'
IR = ROOT / 'specialized.llbc'

def nodes(term):
    if isinstance(term, dict):
        for key, value in term.items():
            yield key, value
            yield from nodes(value)
    elif isinstance(term, list):
        for value in term:
            yield from nodes(value)

def item_name(item):
    return '::'.join(component['Ident'][0] for component in item if 'Ident' in component)

def constant_ids(crate):
    """The constant generic deduplication table, independent of other Value tables."""
    table = {}
    for entry in crate['item_names']:
        for component in entry['value']:
            if 'Instantiated' not in component:
                continue
            for arg in component['Instantiated']['skip_binder']['const_generics']:
                if 'Value' not in arg:
                    continue
                ident, (value, _) = arg['Value']
                assert ident not in table or table[ident] == value
                table[ident] = value
    return table

def literal_bool(arg, table):
    if 'Value' in arg:
        value = arg['Value'][1][0]
    else:
        value = table[arg['Deduplicated']]
    assert set(value) == {'Bool'} and type(value['Bool']) is bool
    return value['Bool']

def calls(body):
    return [callee['Fun'] for name, row in nodes(body)
            if name == 'Call'
            for callee in [row['call']['func'].get('Regular', {}).get('kind', {})]
            if 'Fun' in callee]

def inspect(crate):
    table = constant_ids(crate)
    functions = crate['fun_decls']
    expected_configs = {'parse_str_radix_10_dispatch': 2, 'handle_digit_64': 8, 'handle_full_128': 4}
    prefix = 'rust_decimal::str::'
    targets = {prefix + k for k in expected_configs}
    rows = {k: [] for k in expected_configs}
    round_count = 0
    exact = []
    for ident, function in enumerate(functions):
        if not function:
            continue
        name = function['item_meta']['name']
        path = item_name(name)
        if path == prefix + 'maybe_round':
            round_count += 1
        if path == prefix + 'parse_str_radix_10_exact':
            exact.append(ident)
        if path not in targets or any('Builtin' in component for component in name):
            continue
        assert 'Structured' in function['body'] and not function['generics']['const_generics']
        args = [component['Instantiated']['skip_binder']['const_generics']
                for component in name if 'Instantiated' in component]
        assert len(args) == 1
        actual = [literal_bool(arg, table) for arg in args[0]]
        if actual[-1] is not False:
            raise ValueError('RoundingEnabled')
        row = dict(id=ident,arguments=actual,syntactic_calls=calls(function['body']))
        rows[path.rsplit('::',1)[1]].append(row)
    assert len(exact) == round_count == 1
    assert {key: len(found) for key,found in rows.items()} == expected_configs
    root_targets = set(calls(functions[exact[0]]['body']))
    assert {r['id'] for r in rows['parse_str_radix_10_dispatch']} <= root_targets
    assert {tuple(r['arguments']) for r in rows['parse_str_radix_10_dispatch']} == {
        (False,False),(True,False)
    }
    assert len({tuple(r['arguments']) for r in rows['handle_digit_64']}) == 8
    assert len({tuple(r['arguments']) for r in rows['handle_full_128']}) == 4
    round_funcs = {idx for idx,row in enumerate(functions)
                   if row and item_name(row['item_meta']['name']) == prefix + 'maybe_round'}
    mentions = sum(sum(callee in round_funcs for callee in r['syntactic_calls'])
                   for cases in rows.values() for r in cases)
    return dict(entry_id=exact[0],entry_direct_calls=sorted(root_targets),instances=rows,
                syntactic_rounding_mentions_from_listed_instances=mentions,
                reachability_claim=False)

def main():
    receipt = json.loads(REF.read_bytes())
    raw = IR.read_bytes()
    assert len(raw) == receipt['ir']['bytes'] and len(raw) <= 8*1024**2
    assert hashlib.sha256(raw).hexdigest() == receipt['ir']['sha256']
    whole = json.loads(raw)
    assert whole['has_errors'] is False
    crate = whole['translated']
    good = inspect(crate)
    bad = deepcopy(crate)
    subject = good['instances']['handle_full_128'][0]['id']
    owner = bad['fun_decls'][subject]['item_meta']['name']
    target = next(part['Instantiated'] for part in owner if 'Instantiated' in part)
    flags = target['skip_binder']['const_generics']
    flip = next(key for key,val in constant_ids(crate).items() if val == {'Bool':True})
    flags[-1] = {'Deduplicated':flip}
    try:
        inspect(bad)
    except ValueError as exc:
        assert str(exc) == 'RoundingEnabled'
    else:
        raise AssertionError('The synthetically changed round flag unexpectedly passed')
    print(json.dumps(dict(format='core038.exact-decoder122-instance-inspection.v1',
            input=receipt['ir'],source_unchanged=hashlib.sha256(IR.read_bytes()).hexdigest()==receipt['ir']['sha256'],
            synthetic_round_flag_control='RoundingEnabled',**good),indent=2))

if __name__ == '__main__':
    main()
