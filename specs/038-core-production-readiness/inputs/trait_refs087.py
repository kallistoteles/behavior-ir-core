"""Typed IR reference inspection only; unknown forms never become resolved facts."""
import json

def display_name(name):
    parts=[]
    for part in name:
        if isinstance(part,dict) and 'Ident' in part:
            parts.append(part['Ident'][0])
        elif isinstance(part,dict) and isinstance(part.get('Impl'),dict):
            parts.append('<impl:'+str(part['Impl'].get('Trait','type'))+'>')
        else:
            parts.append('<'+json.dumps(part,sort_keys=True,separators=(',',':'))+'>')
    return '::'.join(parts)

def nodes(value):
    pending=[value]
    while pending:
        value=pending.pop()
        yield value
        if isinstance(value,dict):pending.extend(value.values())
        elif isinstance(value,list):pending.extend(value)

def is_trait(value):
    return isinstance(value,dict) and set(value)=={'kind','trait_decl_ref'}

def trait_table(value):
    result={}
    for node in nodes(value):
        if not isinstance(node,dict) or set(node)!={'Value'}:continue
        pair=node['Value']
        if not isinstance(pair,list) or len(pair)!=2 or not is_trait(pair[1]):continue
        index,payload=pair
        if type(index) is not int or index<0:raise ValueError('TraitReferenceIndex')
        if index in result and result[index]!=payload:raise ValueError('TraitReferenceConflict')
        result[index]=payload
    return result

def impl_refs(refs,table):
    found,unknown=set(),[]
    pending=list(refs)
    while pending:
        ref=pending.pop()
        if not isinstance(ref,dict) or 'skip_binder' not in ref:
            unknown.append(dict(reason='binder shape',value=ref));continue
        encoded=ref['skip_binder'];payload=None
        if isinstance(encoded,dict) and set(encoded)=={'Value'}:
            pair=encoded['Value']
            if isinstance(pair,list) and len(pair)==2 and is_trait(pair[1]):payload=pair[1]
        elif isinstance(encoded,dict) and set(encoded)=={'Deduplicated'}:
            index=encoded['Deduplicated']
            if type(index) is int:payload=table.get(index)
        elif is_trait(encoded):payload=encoded
        if payload is None:
            unknown.append(dict(reason='unresolved typed reference',value=encoded));continue
        kind=payload['kind']
        if isinstance(kind,dict) and set(kind)=={'TraitImpl'}:
            item=kind['TraitImpl']
            if not isinstance(item,dict) or type(item.get('id')) is not int:
                unknown.append(dict(reason='implementation shape',value=item));continue
            found.add(item['id']);pending.extend(item.get('generics',{}).get('trait_refs',[]))
        else:
            unknown.append(dict(reason='nonconcrete trait kind',value=kind))
    return found,unknown

def regular_calls(body):
    result=[]
    for node in nodes(body):
        if not isinstance(node,dict) or 'Call' not in node:continue
        record=node['Call']
        if not isinstance(record,dict) or not isinstance(record.get('call'),dict):continue
        func=record['call'].get('func')
        if isinstance(func,dict) and isinstance(func.get('Regular'),dict):result.append(func['Regular'])
    return result
