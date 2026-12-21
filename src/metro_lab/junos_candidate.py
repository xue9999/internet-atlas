#!/usr/bin/env python3
"""Generate isolated MX204 planning inputs from the tested IPv6 topology.

This program neither contacts hardware nor verifies Junos compatibility.
A platform engineer must verify the target release and commission each site.
"""
from pathlib import Path
import argparse
import csv
import io
import json
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from design_v6 import (SITES, AS, LO, RID, ORIGINS, WIRES, OOB, TENANTS, PROVIDERS, PEER,
                       SERVER, links, net_id, external, preferences, verify)

def port(p):
    return 'et-0/0/'+p[1:] if p.startswith('p') else p

def config(r):
    lines=[]
    def put(*args):
        lines.append('set '+' '.join(str(v) for v in args))
    put('system host-name metro-'+r)
    put('chassis fpc 0 pic 0 pic-mode 100G')
    put('chassis fpc 0 pic 0 number-of-ports 4')
    put('chassis fpc 0 pic 1 number-of-ports 0')
    put('interfaces fxp0 unit 0 family inet address',RID[r]+'/24')
    put('routing-options router-id',RID[r])
    put('routing-options autonomous-system',AS[r])
    put('interfaces lo0 unit 0 family inet6 address',LO[r]+'/128')
    put('routing-options rib inet6.0 static route',ORIGINS[AS[r]],'discard')
    put('routing-options validation group LAB max-sessions 1')
    for ep in OOB:
        put('routing-options validation group LAB session',ep,'port 3323')
    for w,p,ip,b,q,_ in sorted(links(r),key=lambda wire:wire[1]):
        name=port(p)
        put('interfaces',name,'description','"Atlas '+w+' to '+b.upper()+' '+port(q)+'"')
        put('interfaces',name,'unit 0 family inet6 address',ip)
        put('interfaces',name,'unit 0 family inet6 mtu 1500')
        if b in AS and AS[r]==AS[b]:
            put('interfaces',name,'unit 0 family iso')
            stem='protocols isis interface '+name+'.0'
            put(stem,'point-to-point')
            for tail in ('metric 10','hello-interval 1','hello-multiplier 3'):
                put(stem,'level 2',tail)
    if r in TENANTS:
        put('interfaces lo0 unit 0 family iso address',net_id(r))
        put('protocols isis level 1 disable')
        put('protocols isis level 2 wide-metrics-only')
        for sub in ('lo0.0',port('p3')+'.0'):
            put('protocols isis interface',sub,'passive')
        put('policy-options policy-statement LAB-ECMP then load-balance per-packet')
        put('routing-options forwarding-table export LAB-ECMP')

    def group(tag,remote,peer,internal=False):
        head='protocols bgp group '+tag
        put(head,'type', 'internal' if internal else 'external')
        if internal:
            put(head,'local-address',LO[r])
        else:
            put(head,'peer-as',AS[remote])
        put(head,'hold-time 6')
        put(head,'family inet6 unicast prefix-limit maximum 4')
        put(head,'family inet6 unicast prefix-limit teardown 100')
        put(head,'import IN-'+tag)
        put(head,'export OUT-'+tag)
        put(head,'neighbor',peer)

    def policy(name,numbers,protocols,match=None,pref=None,self_next=False,validate=False):
        head='policy-options policy-statement '+name
        if validate:
            put(head,'term INVALID from validation-database invalid')
            put(head,'term INVALID then reject')
        for protocol in protocols:
            term=head+' term ALLOW-'+protocol.upper()
            put(term,'from protocol',protocol)
            for n in sorted(numbers):
                put(term,'from route-filter',ORIGINS[n],'exact')
            if match:
                put(term,'from as-path',match)
            if pref is not None:
                put(term,'then local-preference',pref)
            if self_next:
                put(term,'then next-hop self')
            put(term,'then accept')
        put(head,'term ELSE then reject')

    if r in PEER:
        b=PEER[r]
        group('LAN',b,LO[b],True)
        remote=set(ORIGINS)-{AS[r]}
        policy('IN-LAN',remote,['bgp'])
        policy('OUT-LAN',remote,['bgp'],self_next=True)
    for k,_,_,b,peer in external(r):
        tag='WIRE-'+k.upper()
        group(tag,b,peer)
        received,sent,pref=preferences(r,b)
        match=None
        if r in PROVIDERS and b in TENANTS:
            match='CUSTOMER-'+b.upper()
            put('policy-options as-path',match,'"^'+str(AS[b])+'$"')
        policy('IN-'+tag,received,['bgp'],match=match,pref=pref,validate=True)
        policy('OUT-'+tag,sent,['static','bgp'] if r in PROVIDERS else ['static'])
    lines.append('deactivate protocols bgp')
    return '\n'.join(lines)+'\n'

def table(header,rows):
    s=io.StringIO()
    w=csv.writer(s,lineterminator='\n')
    w.writerow(header)
    w.writerows(rows)
    return s.getvalue()

def offered(states):
    """Project a demand matrix on the wires used in individual sampled handshakes."""
    rows=[]
    for state in states:
        loads={(w,i):0 for w in WIRES for i in [0,1]}
        for (src,dst),pair in state['pairs'].items():
            for a,b,key in [(src,dst,'out'),(dst,src,'back')]:
                d=pair[key]
                path=['h'+a,*d['sites'],'h'+b]
                if len(d['wires'])!=len(path)-1:raise ValueError(path)
                for u,v,w in zip(path,path[1:],d['wires']):
                    left,_,_,right,_,_=WIRES[w]
                    if {u,v}!={left,right}:raise ValueError((w,path))
                    loads[w,int(u==right)]+=15
        for (w,rev),rate in loads.items():
            a,_,_,b,_,_=WIRES[w]
            if rev:a,b=b,a
            rows.append([state['name'],w,a,b,rate,100,rate,70-rate])
    return rows

def files():
    for r in SITES:
        yield 'junos/'+r+'.set',config(r)
    ports=[[k,a,port(p),x,b,port(q),y,'DAC' if k.startswith('host') else 'LR4']
           for k,(a,p,x,b,q,y)in WIRES.items()]
    yield 'operations/patch.csv',table(['ID','Left','Port A','Address A','Right','Port B','Address B','Proposal'],ports)
    states=json.loads((ROOT/'results/verified.json').read_text())['states']
    load=offered(states)
    if len(load)!=700 or max(v[4]for v in load)>70:raise ValueError('Projected load exceeds plan')
    yield 'operations/projected-load.csv',table(
        ['Captured state','Wire','From','To','Model Gb/s','Nominal Gb/s','Model %','Until 70% in Gb/s'],load)
    rates=[]
    for size in (128,512,1518):
        for a in 'ab':
            for b in 'cd':
                for u,v in [(a,b),(b,a)]:
                    rates.append([size,SERVER[u],SERVER[v],size-66,15,f'{15e9/(8*(size+20)):.6f}'])
    yield 'operations/streams.csv',table(
        ['Ethernet bytes incl FCS','Source','Destination','UDP data bytes','Wire Gb/s','Frames per second'],rates)
    evidence=[]
    for name in ['normal']+[m+k for k in [x for x in WIRES if not x.startswith('host')]+['x','y']for m in ['down-','up-']]:
        for size in (128,512,1518):
            evidence.append([name,size,60,60,'UNTESTED']+['']*10)
    yield 'operations/field-results.csv',table(
        ['State','L2 bytes','Target A+B to C+D Gb/s','Target C+D to A+B Gb/s','Verdict','Run UTC','Duration s',
         'Offered and received by stream','Lost during change','Lost after settling','Largest gap ms','All HTTPS pass ms',
         'Max port percent','Trace and counter archive','Operator'],evidence)

if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--write',action='store_true',help='Replace generated planning files in a clean working copy.')
    write=args.parse_args().write
    verify()
    for name,data in files():
        path=ROOT/name
        if write:
            path.parent.mkdir(exist_ok=True)
            if path.name=='field-results.csv' and path.exists() and path.read_bytes()!=data.encode():
                raise ValueError('Preserve field evidence before regenerating')
            path.write_bytes(data.encode())
        if path.read_bytes()!=data.encode():raise ValueError('Plan differs from inputs in '+name)
    print('Six candidate configurations, 14 patches, 700 directed load estimates and 75 untested field cases agree.')
