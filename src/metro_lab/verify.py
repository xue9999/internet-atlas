#!/usr/bin/env python3
"""Replay structural, route, application and measurement checks on the archived guest output."""
import argparse
from hashlib import sha256
from ipaddress import ip_address
from itertools import groupby
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from design_v6 import SITES, AS, SERVER, LO, OOB, WIRES, CLIENTS, BACKENDS, PROVIDERS, verify, links

def require(test,*message):
    if not test:raise ValueError(message)

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def one(log,label):
    found=[row.split(' ',1)[1]for row in log.splitlines() if row.startswith(label+' ')]
    require(len(found)==1,label,len(found))
    return found[0]

def transcript(path,ipv4=False):
    log=path.read_text()
    require(log.count('=== Atlas guest start ===')==1 and log.count('=== Atlas guest exit 0 ===')==1,'Incomplete guest',path)
    require('Traceback (most recent call last)'not in log,'Guest exception',path)
    require(len(re.findall(r'^lo +DOWN +00:00:00:00:00:00',log,re.M))==2,'Unexpected loopback sample')
    files=json.loads(one(log,'MANIFEST'))
    for key,h in files.items():
        loc=(ROOT.parent/'lab' if ipv4 and key not in ('run_qemu.py','packages.json') else ROOT)/key
        require(loc.is_file()and digest(loc)==h,'Exercise input drift',key)
    require(len(files)==(10 if ipv4 else 24),'Inputs',len(files))
    return log,dict(sha256=digest(path),host=one(log,'Host'),kernel=one(log,'Linux SHA-256').split()[-1],
                    initramfs=one(log,'Initramfs SHA-256').split()[-1],inputs=files)

def ipv4_run(path):
    log,stamp=transcript(path,True)
    points=[]
    for group in re.split(r'^\d+\. ',log,flags=re.M)[1:]:
        points.append(dict(title=group.splitlines()[0],path=one(group,'reg selected AS_PATH').split()[2:],
                           trace=[list(t) for t in re.findall(r'^\s*\d+\s+([0-9.]+)\s+([0-9.]+) ms',group,re.M)]))
    require([len(v['trace'])for v in points]==[4,6,4],'IPv4 hop counts')
    require([v['path'] for v in points]==[['65020','65040'],['65020','65030','65040'],['65020','65040']],'IPv4 AS paths')
    require(log.count('DNS www.atlas.test A 203.0.113.10  ·  HTTP 200  ·  body verified')==3 and 'PASS  All three paths verified'in log,'IPv4 DNS, HTTP or routing')
    return dict(stamp=stamp,states=points)

def direction(row,src,dst,failed):
    hops=['h'+src,*row['sites'],'h'+dst]
    require(hops[1]==src and hops[-2]==dst and len(hops)==len(set(hops)),'Endpoints or loop',hops)
    for k in ['wires','lookup']:
        order=row[k]
        require(len(order)==len(hops)-1 and not failed.intersection(order),'Wrong link count or failed link',hops,order)
        for a,b,w in zip(hops,hops[1:],order):
            require({a,b}=={WIRES[w][0],WIRES[w][3]},'Link endpoints',a,b,w)
    require(len(row['hop_limits'])==len(hops)-1 and all(a-b==1 for a,b in zip(row['hop_limits'],row['hop_limits'][1:])),'SYN hop limits')
    require(row['flags']==('SYN' if src in CLIENTS else 'SYN-ACK'),'TCP direction')
    selected=[v for v,_ in groupby(AS[r]for r in row['sites'])]
    require(row['asn']==selected[1:]and len(set(selected))==len(selected),'AS path',selected,row['asn'])
    require(len(row['trace'])==len(hops)-1,'Trace count')
    for hop,(ip,ms) in zip(hops[1:],row['trace']):
        valid={ip_address(x.partition('/')[0])for _,_,x,*_ in links(hop)}
        if hop in LO:valid.add(ip_address(LO[hop]))
        require(ip_address(ip)in valid and 0<=ms<10000,'Trace hop mismatch',hop,ip)
    require(row['trace'][-1][0]==SERVER[dst],'Destination reply')

def ipv6_run(path):
    log,stamp=transcript(path)
    require('PASS 52 network cases plus 48 restores.'in log,'No completed matrix')
    def many(tag):return [json.loads(x[len(tag)+1:]) for x in log.splitlines()if x.startswith(tag+' ')]
    start=json.loads(one(log,'START'))
    require(start['name']=='www.metro.test','Test identity')
    pmtu=json.loads(one(log,'PMTU'))
    require([pmtu[k]for k in ('attempted','reported','retry')]==[1500,1400,1400],'PTB control')
    fixtures=json.loads(one(log,'ROV_FIXTURES'))
    require([v[2]for v in fixtures]==['Valid','Invalid','Invalid','NotFound'],'Policy fixtures')
    rtr=many('RTR')
    require([v['stopped']for v in rtr]==[10,11],'Cache failures')
    for v in rtr:
        other=OOB[11-v['stopped']]
        require(v['vrps']==4 and v['web']and v['active']==dict.fromkeys(SITES,other),'Cache failover')
    states=many('STATE')
    pairs=many('PAIR')
    ids=[k for k in WIRES if not k.startswith('host')]+list(PROVIDERS)
    require([s['name']for s in states]==['normal']+[m+k for k in ids for m in ['down-','up-']],'Fault coverage')
    require(len(pairs)==100,'Pair coverage')
    for s in states:
        name=s['name']
        require(0<=s['applied_ms']<=s['adjacencies_ms']<=s['verified_ms'],'Event order',name)
        key=name.split('-')[-1] if name.startswith('down-')else ''
        failed={k for k,*_ in links(key)} if key and key in PROVIDERS else {key}
        s['pairs']={v['pair']:v for v in pairs if v['name']==name}
        require(set(s['pairs'])=={a+b for a in CLIENTS for b in BACKENDS},'Missing pair',name)
        for (src,dst),v in s['pairs'].items():
            for a,b,k in [(src,dst,'out'),(dst,src,'back')]:
                direction(v[k],a,b,failed)
            require(v['out']['client_port']==v['back']['client_port'] and 0<v['out']['client_port']<65536,'TCP tuple mismatch')
            require(v['status']==200 and v['tls']=='TLSv1.3' and v['dnssec'] and v['mtu_bytes']==1500 and
                    v['body_sha256']==start['expected_sha256'],'Endpoint failure',name,src,dst)
            ping=v['ping']
            require(ping['sent']>=ping['received']>=2 and ping['gap_ms']>0,'Missing monitor data')
    loads=many('UDP')
    require([q['name']for q in loads]==['normal','down-x','down-y'],'Payload checks')
    require(all(v['bps']>0 and v['packets']>0 and 0<=v['lost']<=v['packets']for v in loads),'UDP output')
    return dict(stamp=stamp,start=start,pmtu=pmtu,fixtures=fixtures,rtr=rtr,states=states,udp=loads)

def compile_results(directory):
    verify()
    s=ipv6_run(directory/'ipv6.txt')
    s['ipv4']=ipv4_run(directory/'ipv4.txt')
    return s

if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--results',type=Path,default=ROOT/'results')
    args.add_argument('--write',action='store_true',help='Write the derived summary after verifying both transcripts.')
    ns=args.parse_args()
    result=compile_results(ns.results)
    path=ns.results/'verified.json'
    if ns.write:path.write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
    elif path.exists():require(result==json.loads(path.read_bytes()),'Summary differs from verified logs')
    states=result['states']
    print('IPv4 4 → 6 → 4. IPv6 25 states × 4 pairs × 2 directions.')
    print('Longest sampled batch to application verification, ms',max(v['verified_ms']for v in states))
    print('Largest observed echo reply gap, ms',max(p['ping']['gap_ms']for v in states for p in v['pairs'].values()))
    print('All checks passed.')
