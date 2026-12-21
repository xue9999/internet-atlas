#!/usr/bin/env python3
"""Build a provenance-preserving extract of existing RIPE RIS and Atlas data.

No active tests. Network access is opt-in. The main atlas build always uses
the frozen local extract. See observations.md for reproduction and limits.
"""
import argparse
import collections
from datetime import datetime, timezone
from hashlib import sha256
import ipaddress
import itertools
import json
import lzma
from pathlib import Path
import statistics
import time
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
FROZEN=ROOT/'src/observations.json'
REF='2026-12-19T08:00:00'
ASNS=[5617,29535,21395,12743,33900,43447]
ANCHORS=[4387,1215,4650,4136]
ANCHOR_IDS=[7698,6332,7724,7516]
RIRS='ripencc afrinic apnic arin lacnic'.split()
ROOT_IDS={1:'K',4:'F',5:'I',6:'M',8:'L',**{9+i:k for i,k in enumerate('ABCDEGHJ')}}
SPECIAL=['213.239.192.0/18','2a01:4f8::/32','49.12.0.0/16','88.198.0.0/16','193.0.14.0/24','2001:7fd::/48']
SPECIAL+=['149.156.0.0/16','2001:6d8::/32','134.167.0.0/16','212.191.227.0/24','62.40.96.0/19',
          '1.1.1.0/24','2606:4700:4700::/48','8.8.8.0/24','129.134.0.0/17','45.57.0.0/17','193.59.0.0/16']
COMPARISON=['2026-12-18T08:00:00','2026-12-19T16:00:00','2026-12-19T23:59:59']
STAT='https://stat.ripe.net/data/'
ATLAS='https://atlas.ripe.net/api/v2/'
NAMES='https://ftp.ripe.net/ripe/asnames/asn.txt'
DAY='2026-12-20'  # Attribution date for this archived edition. See individual API request times.
def digest(b):return sha256(b).hexdigest()
def pack(data):return json.dumps(data,separators=(',',':'),ensure_ascii=False,sort_keys=True)
def as_utc(ts):return datetime.fromtimestamp(ts,timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
def network(p):return ipaddress.ip_network(p)

def download(url):
    if not url.startswith((STAT,ATLAS,'https://ftp.ripe.net/')):raise ValueError(url)
    time.sleep(1.25)
    with urllib.request.urlopen(url,timeout=60)as reply:
        if not reply.geturl().startswith('https://'):raise ValueError(reply.geturl())
        return reply.read()

class Source:
    def __init__(self,cache,fetch):
        self.cache=cache
        self.fetch=fetch
        self.queries={}
    def binary(self,name,url):
        p=self.cache/name
        if not p.exists():
            if not self.fetch:raise FileNotFoundError(p)
            p.parent.mkdir(parents=True,exist_ok=True)
            data=download(url)
            p.write_bytes(data)
        return p.read_bytes()
    def get(self,name,url):
        p=self.cache/'public'/(name+'.json')
        if not p.exists():
            if not self.fetch:raise FileNotFoundError(p)
            p.parent.mkdir(parents=True,exist_ok=True)
            raw=download(url)
            record=dict(url=url,sha256=digest(raw),result=json.loads(raw))
            p.write_text(pack(record))
        rec=json.loads(p.read_bytes())
        if rec['url']!=url:raise ValueError((name,url,rec['url']))
        data=rec['result']
        self.queries[name]=dict(url=url,sha256=rec['sha256'])
        if url.startswith(STAT):
            if data['status']!='ok':raise ValueError(name)
            self.queries[name].update(time=data['time'],version=data['version'])
            return data['data']
        return data

def vrps(source,resources):
    """Retain every VRP covering a selected route, across all five TALs."""
    covering=collections.defaultdict(list)
    by_network=collections.defaultdict(list)
    for p in set(resources):
        n=network(p)
        by_network[str(n)].append(p)
        while n.prefixlen:
            n=n.supernet()
            by_network[str(n)].append(p)
    archives=[]
    for rir in RIRS:
        url='https://ftp.ripe.net/rpki/'+rir+'.tal/2026/12/19/output.json.xz'
        raw=source.binary('vrps/'+rir+'.xz',url)
        if digest(raw)!=source.binary('vrps/'+rir+'.sha256',url+'.sha256').decode().split()[0]:
            raise ValueError('Archive checksum '+rir)
        data=json.loads(lzma.decompress(raw))
        archives.append(dict(url=url,sha256=digest(raw),ta=rir,time=data['metadata']['generatedTime'],count=len(data['roas'])))
        for v in data['roas']:
            if v['ta']!=rir:raise ValueError(v)
            for p in by_network.get(v['prefix'],[]):
                covering[p].append(dict(asn=int(v['asn'][2:]),prefix=v['prefix'],maxLength=v['maxLength'],ta=rir))
    for k in covering:covering[k].sort(key=lambda v:(v['asn'],v['prefix'],v['maxLength']))
    return archives,dict(covering)

def origin_state(asn,prefix,covering):
    valid=any(v['asn']==asn and asn!=0 and network(prefix).prefixlen<=v['maxLength']for v in covering)
    if valid:return 'Valid'
    return 'Invalid' if covering else 'NotFound'

def aliases(source,wanted):
    data=source.binary('asn.txt',NAMES)
    names={}
    for line in data.decode('utf-8','replace').splitlines():
        n,_,label=line.partition(' ')
        if n.isdigit() and int(n)in wanted:names[int(n)]=label.strip()
    return dict(url=NAMES,sha256=digest(data),names=names)

def traces(source):
    anchors={}
    for aid in ANCHORS:
        name='anchor-'+str(aid)
        a=source.get(name,ATLAS+'anchors/'+str(aid)+'/')
        anchors[a['probe']]=dict(key=name,**{k:a[k]for k in ['probe','id','as_v4','as_v6','city','country','fqdn','is_ipv4_only']})
    if set(anchors)!=set(ANCHOR_IDS):raise ValueError('Unexpected anchor identifiers')
    rows=[]
    for af in [4,6]:
        probes='7698,6332,7724,7516'if af==4 else '6332,7724'
        for i,k in ROOT_IDS.items():
            m=(5000 if af==4 else 6000)+i
            name='trace'+str(m)
            url=ATLAS+f'measurements/{m}/results/?probe_ids={probes}&start=1797667200&stop=1797669000'
            d=source.get(name,url)
            for row in sorted(d,key=lambda v:(v['prb_id'],v['timestamp'])):
                if row['prb_id']not in anchors or row['msm_id']!=m or row['af']!=af:raise ValueError(name)
                hops=row['result']
                times=[]
                for h in hops:
                    for reply in h.get('result',[]):
                        if 'from' not in reply:continue
                        if reply['from']==row['dst_addr'] and 'rtt'in reply:times.append(reply['rtt'])
                        if not ipaddress.ip_address(reply['from']).is_global:reply['from']='non-public'
                rows.append(dict(key=name,probe=row['prb_id'],root=k,af=af,dst=row['dst_addr'],protocol=row['proto'],
                                 utc=as_utc(row['timestamp']),measurement=m,paris_id=row.get('paris_id'),size=row['size'],
                                 rtt=round(statistics.median(times),4) if times else None,hops=hops))
    return anchors,rows

def routes(source,resources,wanted):
    # Keep every RRC source, original AS path including prepends and all returned
    # communities. Dictionary encoding shares identical triples across prefixes.
    rows=[]
    records={}
    samples=[(p,REF)for p in resources]+[('83.0.0.0/11',s)for s in COMPARISON]
    for prefix,stamp in samples:
        key='bgp'+(stamp if stamp!=REF else prefix).replace(':','-').replace('/','_')
        d=source.get(key,STAT+'bgp-state/data.json?resource='+prefix+'&timestamp='+stamp)
        if d['timestamp']!=stamp or d['resource']!=prefix:raise ValueError((key,d['timestamp']))
        paths=[]
        origins=set()
        for row in sorted(d['bgp_state'],key=lambda x:(x['source_id'],x['path'],x['community'])):
            if row['target_prefix']!=prefix or not row['path']:raise ValueError(row)
            path=tuple(row['path'])
            origins.add(path[-1])
            wanted.update(path)
            record=row['source_id'],path,tuple(row['community'])
            paths.append(records.setdefault(record,len(records)))
        rows.append(dict(key=key,prefix=prefix,at=stamp,origins=sorted(origins),records=paths))
    return rows,list(records)

def collect(source):
    ases={}
    wanted=set(ASNS)
    resources={'83.0.0.0/11':None}
    for asn in ASNS:
        t='AS'+str(asn)
        k='peers'+t
        p='announced'+t
        a=source.get(k,STAT+'asn-neighbours/data.json?resource='+t+'&query_time='+REF)
        b=source.get(p,STAT+'announced-prefixes/data.json?resource='+t+'&starttime=2026-12-19T00:00:00&endtime=2026-12-19T16:00:00')
        if a['query_starttime']!=REF or a['query_endtime']!=REF:raise ValueError(t)
        neighbours=sorted(a['neighbours'],key=lambda n:(-n['power'],n['asn'],n['type']))
        wanted.update(n['asn']for n in neighbours)
        announced=sorted(b['prefixes'],key=lambda v:(network(v['prefix']).version,network(v['prefix'])))
        resources.update({v['prefix']:None for v in announced})
        ases[asn]=dict(key=k,prefix_key=p,counts=a['neighbour_counts'],neighbours=neighbours,
                       announced=announced,begin=b['query_starttime'],end=b['query_endtime'])
    resources.update({p:None for p in SPECIAL})
    bgp,records=routes(source,resources,wanted)
    anchors,measurements=traces(source)
    archives,covering=vrps(source,resources)
    for row in bgp:
        if row['at']==REF:
            row['validation']={a:origin_state(a,row['prefix'],covering.get(row['prefix'],[]))for a in row['origins']}
    names=aliases(source,wanted)
    return dict(schema=1,collected=DAY,time=REF,networks=ases,
                lookup=names,queries=source.queries,routes=bgp,records=records,anchors=anchors,traces=measurements,
                archives=archives,covering=covering)

def audit(data):
    q=data['queries']
    for k,item in q.items():
        if not item['url'].startswith((STAT,ATLAS))or len(item['sha256'])!=64:raise ValueError(k)
    total=0
    names=data['lookup']['names']
    controls=collections.Counter()
    for asn,net in data['networks'].items():
        if net['counts']['unique']!=len({x['asn']for x in net['neighbours']}):raise ValueError(asn)
        print(asn,names.get(asn,''),net['counts']['unique'],'distinct neighbours,',len(net['announced']),'prefixes')
    for row in data['routes']:
        p=row['prefix']
        if row['key']not in q:raise ValueError(p)
        records=[data['records'][i]for i in row['records']]
        total+=len(records)
        if sorted({r[1][-1]for r in records})!=row['origins']:raise ValueError(p)
        if row['at']==data['time']:
            for a in row['origins']:
                state=origin_state(a,p,data['covering'].get(p,[]))
                if state!=row['validation'][str(a)]:raise ValueError(p)
                controls[state]+=1
    for v in data['traces']:
        if v['key']not in q or str(v['probe'])not in data['anchors']:raise ValueError(v['key'])
        times=[r['rtt']for h in v['hops']for r in h.get('result',[]) if r.get('from')==v['dst'] and 'rtt'in r]
        if (round(statistics.median(times),4) if times else None)!=v['rtt']:raise ValueError(v['key'])
    print(total,'RIS records,',len(data['routes']),'snapshots.',dict(controls))
    print(len(data['traces']),'Atlas traces,',sum(t['rtt']is not None for t in data['traces']),'with a target reply')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache',type=Path,help='Public RIPE data folder. Required for a fresh import.')
    parser.add_argument('--fetch',action='store_true',help='Fetch missing public responses into --cache.')
    parser.add_argument('--output',type=Path,help='Write a new extract. Default operation is a read-only audit.')
    args=parser.parse_args()
    if args.output:
        if not args.cache:parser.error('An import requires --cache')
        data=collect(Source(args.cache,args.fetch))
        content=pack(data)
        frozen=json.loads(content)
        audit(frozen)
        args.output.write_bytes((content+'\n').encode())
        print('Saved',args.output,digest(args.output.read_bytes()))
    elif args.fetch or args.cache:
        parser.error('Choose an explicit --output when importing.')
    else:audit(json.loads(FROZEN.read_bytes()))

if __name__=='__main__':main()
