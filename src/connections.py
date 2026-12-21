"""Stable identifiers and direction checks shared by the atlas and its tests."""
import collections
import re
import unicodedata

ARROWS={'control','admin','business'}
PLANES=ARROWS|{'local','data','dns','physical','private'}

def slug(value):
    plain=unicodedata.normalize('NFKD',value.lower()).encode('ascii','ignore').decode()
    return re.sub('[^a-z0-9]+','-',plain).strip('-')

def build(items,nodes,refs):
    table=[]
    lookup=collections.defaultdict(list)
    keys=set()
    for i,raw in enumerate(items):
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
        lookup[a,b].append(i)
        if both:lookup[b,a].append(i)
    return table,lookup

def walk(section,title,stops,explanation,options,links,lookup):
    """Unambiguous consecutive pairs need no hint. Never pick the first parallel wire."""
    if len(stops)<2:raise ValueError((title,'too short'))
    phases=options.get('phases',[])
    if phases:
        numbers=[p[0]for p in phases]
        if (numbers[0]!=0 or numbers!=sorted(set(numbers))or numbers[-1]>=len(stops)-1 or
            any(len(p)!=3 or not p[1]or not p[2] for p in phases)):
            raise ValueError((title,'invalid phases',numbers))
    chosen=[]
    legs=options.get('via',{}) if any(isinstance(k,str)for k in options)else options
    invalid=set(legs)-set(range(len(stops)-1))
    if invalid:raise ValueError((title,'unused link choice',invalid))
    for j,key in enumerate(zip(stops,stops[1:])):
        matched=lookup.get(key,[])
        if j in legs:
            matched=[i for i in matched if legs[j]in (links[i]['id'],links[i]['t'])]
        if len(matched)!=1:
            raise ValueError((title,j,key,legs.get(j),'legal choices',[links[i]['id'] for i in lookup.get(key,[])]))
        chosen.extend(matched)
    out=dict(g=section,t=title,p=stops,d=explanation,links=chosen,linkIds=[links[i]['id']for i in chosen])
    for name in ('phases','scope','walkthrough'):
        if name in options:out[name]=options[name]
    return out
