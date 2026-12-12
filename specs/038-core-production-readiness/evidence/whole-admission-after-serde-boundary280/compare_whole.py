"""Compare high-scope admission diagnostics against the last strict whole replay."""

from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import sys

ROOT=Path(__file__).absolute().parent
LAB=ROOT.parent
sys.path.insert(0,str(LAB/'integrated269'))
import summarize


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open('rb') as file:
        return {'bytes':path.stat().st_size,'sha256':file_digest(file,'sha256').hexdigest()}


def signatures(diagnostics):
    return Counter((row['message'],tuple(row['owners'])) for row in diagnostics['primary_diagnostics'])


def rows(bag):
    return [{'diagnostic':message,'owners':list(owners),'count':count} for (message,owners),count in sorted(bag.items())]


def main():
    scope=load(ROOT/'scope.json')
    result=load(ROOT/'result.json')
    acquisition=load(ROOT/'whole-acquisition-receipt.json')
    translation=load(ROOT/'whole280-receipt.json')
    source=scope['source']
    assert result['source']==source and acquisition['input_tree']==source['tree']
    assert load(ROOT/'source-after.json')=={**source,'unchanged':True}
    assert (acquisition['exit'],acquisition['stop'],translation['exit'],translation['stop'])==(0,None,result['exit'],None)
    assert result['input']==acquisition['intermediate']==digest(ROOT/'whole280.llbc')
    assert result['products']=={item.name:digest(item) for item in (ROOT/'generated').iterdir()}
    assert all(translation[k]==digest(ROOT/f'whole280.{k}') for k in ('stdout','stderr'))
    prior=load(LAB/'integrated274/publication/audit.json')
    current_proof=load(LAB/'integrated279/publication/audit.json')
    assert scope['translator']==prior['scope']['translator']==digest(ROOT/'translator')
    assert scope['opaque_native_serde_wrappers']=='crate::wire::admission_json::leaf'
    assert current_proof['source']['tree']==source['tree']
    summarize.ROOT=ROOT
    d=summarize.diagnostics(summarize.clean('whole280.stdout'),summarize.clean('whole280.stderr'))
    original=signatures(prior['diagnostics']); final=signatures(d)
    summary={'source':source,'translation':translation,'scope':scope,'outcome':result,
             'old_owners':prior['diagnostics']['owner_families'],'new_owners':d['owner_families'],
             'old_count':sum(original.values()),'new_count':sum(final.values()),'added':rows(final-original),
             'removed':rows(original-final),'common':rows(original&final),'diagnostics':d}
    (ROOT/'whole-comparison.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({'exit':result['exit'],'products':len(result['products']),'prior_errors':summary['old_count'],
                     'this_errors':summary['new_count'],'removed':sum((original-final).values()),
                     'added':sum((final-original).values()),'progress':d['progress'],'terminal':d['terminal_exception']}))


if __name__=='__main__':
    main()
