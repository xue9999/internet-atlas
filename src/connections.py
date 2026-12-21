"""Stable identifiers and direction checks shared by the atlas and its tests."""
import re
import unicodedata

ARROWS={'control','admin','business'}
PLANES=ARROWS|{'local','data','dns','physical','private'}

def slug(value):
    plain=unicodedata.normalize('NFKD',value.lower()).encode('ascii','ignore').decode()
    return re.sub('[^a-z0-9]+','-',plain).strip('-')

def build(items,nodes,refs):
    table=[]
    keys=set()
    for raw in items:
        a,b,kind,evidence,label,text,cites,*extra=raw
        attr=extra[0] if extra else {}
        if len(extra)>1 or not isinstance(attr,dict):raise ValueError(raw)
        if a not in nodes or b not in nodes or a==b or kind not in PLANES:raise ValueError((a,b,kind))
        if not cites or evidence not in {'example','fact','observed','standard'}:raise ValueError((a,b,evidence))
        key=attr.get('id',a+'.'+b+'.'+kind+'.'+slug(label))
        if key in keys or not re.fullmatch('[a-z0-9._-]+',key):raise ValueError('Bad or duplicate link ID '+key)
        keys.add(key)
        both=kind not in ARROWS or bool(attr.get('both'))
        entry=dict(id=key,a=a,b=b,k=kind,e=evidence,t=label,d=text,r=refs(cites),both=both)
        for tag in ('headers','scope','basis','capture'):
            if tag in attr:entry[tag]=attr[tag]
        table.append(entry)
    return table
