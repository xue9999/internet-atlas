"""Measure failures in the disposable guest. Every measurement is made locally."""
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from ipaddress import ip_interface,ip_address
import json
import re
import signal
import subprocess as sp
import sys
import time
import tempfile
import capture

from design_v6 import (SITES,CLIENTS,BACKENDS,TENANTS,PROVIDERS,ROOT,SERVER,AS,ORIGINS,
                       PEER,LO,WIRES,links,external,BASE,OOB)
from services import BODY,NAME
from hashlib import sha256

PORT={(r,p):(n,b)for r in [*SITES,*['h'+h for h in TENANTS]] for n,p,x,b,q,y in links(r)}
OWNER={ip_interface(x).ip:r for r in SITES for n,p,x,b,q,y in links(r)}
OWNER.update({ip_address(a):r for r,a in LO.items()})
OWNER.update({ip_address(a):'h'+r for r,a in SERVER.items()})
PAIRS=list(product(CLIENTS,BACKENDS))
FAULTS=[k for k in WIRES if not k.startswith('host')]+list(PROVIDERS)

def down(fault):
    if fault in PROVIDERS and fault:return {k for k,*_ in links(fault)}
    return {fault} if fault else set()

def change(env,fault,active):
    for k in sorted(down(fault)):
        a,p,x,b,q,y=WIRES[k]
        for n,i in [(a,p),(b,q)]:
            if active:env.run(n,'tc','qdisc','del','dev',i,'root')
            else:env.run(n,'tc','qdisc','add','dev',i,'root','netem','loss','100%')

def measure(env,h):
    data=json.loads(env.run('h'+h,sys.executable,'-I',ROOT/'services.py','check',env.trust/'ca.crt'))
    return {row['server']:row for row in data}

def services(env):
    with ThreadPoolExecutor(2)as pool:
        return dict(zip(CLIENTS,pool.map(lambda h:measure(env,h),CLIENTS)))

def route(env,r,dst):
    row=json.loads(env.ip(r,'-j','-6','route','get',SERVER[dst]))[0]
    return PORT[(r,row['dev'])]

def fib(env,src,dst,failed):
    hops=['h'+src,src]
    spans=['host-'+src]
    while hops[-1] in AS:
        k,next_site=route(env,hops[-1],dst)
        if k in failed or next_site in hops:raise RuntimeError(('FIB',hops,k,next_site))
        spans.append(k)
        hops.append(next_site)
    if hops[-1]!='h'+dst or hops[-2]!=dst:raise RuntimeError(('Wrong destination',hops))
    return hops,spans

def traceroute(env,src,dst,expected):
    # Router ICMPv6 time-exceeded responses may be rate limited.
    for attempt in range(4):
        out=env.run('h'+src,'traceroute','-6','-n','-I','-q','1','-w','0.5','-m','10',SERVER[dst])
        rows=re.findall(r'^\s*\d+\s+(\S+)\s+([0-9.]+) ms',out,re.MULTILINE)
        seen=[OWNER.get(ip_address(address))for address,_ in rows]
        if seen==expected[1:]:
            return [[addr,float(rtt)]for addr,rtt in rows]
        time.sleep(.45)
    raise RuntimeError(f'Trace mismatch {src} to {dst}, expected {expected}, got {out}')

def control(env,src,dst):
    prefix=ORIGINS[AS[dst]]
    table=json.loads(env.vty(src,'bgpd','show bgp ipv6 unicast '+prefix+' json'))
    best,=[p for p in table['paths'] if p.get('bestpath',{}).get('overall')]
    path=[int(a)for a in best['aspath']['string'].split()]
    if not best['valid'] or best.get('rpkiValidationState')!='valid' or path[-1]!=AS[dst]:
        raise RuntimeError(f'Origin validation or best path failed {src} to {dst}: {best}')
    if not path[:-1] or not set(path[:-1])<={AS[x]for x in PROVIDERS}:
        raise RuntimeError(f'Unexpected transit {path}')
    return path

def direction(env,src,dst,failed,seen):
    hops,lookup=fib(env,src,dst,failed)
    evidence=seen[src+dst]
    spans=evidence['wires']
    if len(spans)!=len(lookup):raise RuntimeError(('Inconsistent captured path',spans,lookup))
    for k,a,b in zip(spans,hops,hops[1:]):
        if k in failed or {a,b}!={WIRES[k][0],WIRES[k][3]}:raise RuntimeError(('Incorrect span',a,b,k))
    route_as=[AS[src]]
    for site in hops[1:-1]:
        if AS[site]!=route_as[-1]:route_as.append(AS[site])
    path=control(env,src,dst)
    if route_as[1:]!=path:raise RuntimeError(('FIB / AS path mismatch',route_as,path))
    trace=traceroute(env,src,dst,hops)
    return dict(sites=hops[1:-1],lookup=lookup,asn=path,trace=trace,**evidence)

def probes(env):
    ps={}
    for s,t in PAIRS:
        log=tempfile.TemporaryFile(mode='w+')
        ps[s+t]=log,sp.Popen(env.wrap('h'+s,'ping','-6','-n','-D','-i','0.05',SERVER[t]),
                         stdout=log,stderr=sp.STDOUT,text=True)
    time.sleep(.3)
    return ps

def finish(ps):
    for _,p in ps.values():p.send_signal(signal.SIGINT)
    results={}
    for key,(log,p) in ps.items():
        p.wait(timeout=4)
        log.seek(0)
        lines=log.read()
        log.close()
        counts=re.search(r'(\d+) packets transmitted, (\d+) received',lines)
        stamps=[float(s)for s in re.findall(r'\[([\d.]+)\] \d+ bytes from .*icmp_seq=',lines)]
        if not counts or len(stamps)<2:raise RuntimeError(key+' ping '+lines[-450:])
        sent,received=map(int,counts.groups())
        if sent<received or sent<=0 or len(stamps)!=received:raise RuntimeError('ping count '+lines[-450:])
        results[key]=dict(sent=sent,received=received,
            gap_ms=round(max(b-a for a,b in zip(stamps,stamps[1:]))*1000,2))
    return results

def mtu(env,src,dst):
    result=env.run('h'+src,'ping','-6','-n','-q','-c1','-W1','-M','do','-s','1452',SERVER[dst])
    if '1 received' not in result:raise RuntimeError(result)

def payload(env):
    # A small offered load to check forwarding, entirely within this guest.
    p=sp.Popen(env.wrap('hc','iperf3','-s','-1','-6','-B',SERVER['c']),
               stdout=env.log,stderr=env.log)
    try:
        time.sleep(.2)
        out=env.run('ha','iperf3','-6','-c',SERVER['c'],'-u','-b','10M','-t','2','-l','1200','-J')
        p.wait(timeout=5)
        d=json.loads(out)
        s=d['end'].get('sum_received',d['end']['sum'])
        if d.get('error') or s['packets']<=0:raise RuntimeError(out[-500:])
        return dict(bps=round(s['bits_per_second']),lost=s['lost_packets'],packets=s['packets'])
    finally:
        if p.poll()is None:p.terminate();p.wait()

def record(prefix,value):
    print(prefix,json.dumps(value,separators=(',',':'),sort_keys=True),flush=True)

def ready(env,failed):
    for r in TENANTS:
        adjacent=env.vty(r,'isisd','show isis neighbor')
        up={k for k,p,*_ in links(r) if re.search(r'\b'+p+r'\s+2\s+Up\b',adjacent)}
        expected={k for k,p,*_ in links(r) if p in ['p0','p1']and k not in failed}
        if up!=expected:return False
        table=json.loads(env.ip(r,'-j','-6','route','show',LO[PEER[r]]+'/128'))
        ports={hop['dev'] for rr in table for hop in rr.get('nexthops',rr.get('multipath',[rr]))}
        if ports!={p for k,p,*_ in links(r) if k in expected}:return False
    for r in SITES:
        peers=json.loads(env.vty(r,'bgpd','show bgp ipv6 unicast summary json'))['peers']
        want={ip for k,p,x,b,ip in external(r)if k not in failed}
        if r in PEER:want.add(LO[PEER[r]])
        if {ip for ip,v in peers.items()if v['state']=='Established'}!=want:return False
        if not failed and not env.has_all(r):return False
        if not failed and r in TENANTS:
            if route(env,r,'c' if r in CLIENTS else 'a')[1]!=('x'if r in 'ac'else 'y'):return False
    return True

def execute(env,fault='',restoring=False):
    failed=down(''if restoring else fault)
    name='normal' if not fault else ('up-'if restoring else 'down-')+fault
    print('Testing',name,flush=True)
    monitors=probes(env)
    begin=time.monotonic()
    def elapsed():return round((time.monotonic()-begin)*1000,1)
    try:
        if fault:change(env,fault,restoring)
        applied=elapsed()
        def routing():
            try:return ready(env,failed)
            except (RuntimeError,KeyError,IndexError):return False
        try:env.wait(routing,'adjacencies and every live IS-IS next hop in '+name,35,delay=.12)
        except TimeoutError:
            for n in TENANTS:
                print(n,env.vty(n,'isisd','show isis interface detail') if n in 'ab' else '',env.vty(n,'isisd','show isis neighbor'),env.ip(n,'-6','route','show',LO[PEER[n]]+'/128'))
                print(n,env.vty(n,'bgpd','show bgp ipv6 unicast summary'))
            print(env.vty('a','isisd','show isis database detail'))
            print(env.vty('a','isisd','show running-config'))
            raise
        routed=elapsed()
        replies={}
        def endpoints():
            try:
                replies.update(services(env))
                return True
            except RuntimeError as err:
                if env.diag:print('Retrying web check',str(err)[-320:],flush=True)
                return False
        env.wait(endpoints,'client DNS and HTTPS in '+name,60,delay=.15)
        checked=elapsed()
        time.sleep(.28)
    finally:
        ping=finish(monitors)
    record('STATE',dict(name=name,applied_ms=applied,adjacencies_ms=routed,verified_ms=checked))
    captured,seen=capture.trace(env,failed,services)
    for src,dst in PAIRS:
        mtu(env,src,dst)
        mtu(env,dst,src)
        out=direction(env,src,dst,failed,seen)
        rev=direction(env,dst,src,failed,seen)
        result=captured[src][dst]
        record('PAIR',dict(name=name,pair=src+dst,out=out,back=rev,ping=ping[src+dst],
                                dnssec=True,tls=result['tls'],status=result['status'],https_ms=result['ms'],
                                body_sha256=result['sha256'],mtu_bytes=1500))
    if not restoring and fault in ('','x','y'):
        record('UDP',dict(name=name,**payload(env)))

def run(env):
    record('START',dict(name=NAME,expected_sha256=sha256(BODY).hexdigest(),
                        utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())))
    preflight(env)
    execute(env)
    for fault in FAULTS:
        execute(env,fault)
        execute(env,fault,True)
    print('PASS 52 network cases plus 48 restores. Bidirectional traces and MTU, validated DNS and HTTPS.',flush=True)

def preflight(env):
    # A temporary /128 avoids priming the PMTU state for the later HTTPS tests.
    address=BASE['c']+'99'
    env.ip('hc','-6','addr','add',address+'/64','dev','lan','nodad')
    try:
        env.ip('c','link','set','dev','p3','mtu','1400')
        def check_size(size):
            return env.run('ha','ping','-6','-n','-c1','-W2','-M','do','-s',str(size-48),address,check=False)
        too_big=check_size(1500)
        if env.diag:print('PMTU example',too_big,flush=True)
        if 'too big' not in too_big.lower() or '1400' not in too_big:raise RuntimeError('No valid ICMPv6 PTB '+too_big)
        if '1 received' not in check_size(1400):raise RuntimeError('PMTU retry failed')
        record('PMTU',dict(at='c.p3',src='a',target=address,attempted=1500,reported=1400,retry=1400))
    finally:
        env.ip('c','link','set','dev','p3','mtu','1500')
        env.ip('hc','-6','addr','del',address+'/64','dev','lan')
    reports={}
    counts={}
    def caches():
        found={}
        for r in SITES:
            v=env.vty(r,'bgpd','show rpki cache-connection')
            selected=re.findall(r'cache ([0-9.]+) 3323 pref [12] \(connected\)',v)
            data=env.vty(r,'bgpd','show rpki prefix-table')
            rows=re.findall(r'^([a-f0-9:.]+)\s+(\d+) -\s+(\d+)\s+(\d+)\s*$',data,re.M)
            counts[r]=len(rows)
            if env.diag and reports.get(r)!=(selected,rows):
                print('Cache check',r,v,data[:1100],flush=True)
                reports[r]=(selected,rows)
            if len(selected)!=1:continue
            # FRR can retain identical records from two caches during an RTR switchover.
            # Reject any additional authorisation, wrong maxLength or unparsed row.
            if {(p+'/'+plen,int(mx),int(n))for p,plen,mx,n in rows}!={(v,48,k) for k,v in ORIGINS.items()}:continue
            if 'Number of IPv4 Prefixes: 0' not in data:continue
            found[r]=selected[0]
        if len(found)!=len(SITES):return None
        return found
    env.wait(caches,'initial cache selection',60)
    initial=caches()
    if set(initial.values())!=set(OOB):raise RuntimeError(('Expected both RTR services in use',initial))
    for last,other in [(10,11),(11,10)]:
        def clock():return round((time.monotonic()-start)*1000,1)
        start=time.monotonic()
        (env.trust/('recycle'+str(last))).touch()
        flag=env.trust/('offline'+str(last))
        env.wait(flag.exists,'validator shutdown',15)
        env.wait(lambda:caches()==dict.fromkeys(SITES,'192.0.2.'+str(other)),'switch all six routers to surviving cache',35,delay=.3)
        elapsed=clock()
        for src,dst in PAIRS:
            control(env,src,dst)
            control(env,dst,src)
        services(env)
        record('RTR',dict(initial=initial,stopped=last,active=caches(),checked_ms=elapsed,vrps=4,web=True,display_rows=counts))
        (env.trust/('restart'+str(last))).touch()
        env.wait(lambda:not flag.exists(),'restart validator process',15)
        # Test that the listener actually reopened before taking down its peer.
        script='import socket;s=socket.create_connection(("192.0.2.'+str(last)+'",3323),2);s.close();print("ok")'
        env.wait(lambda:env.run('a',sys.executable,'-I','-c',script,check=False)=='ok','reopened RTR port',60,delay=.35)
        env.wait(caches,'valid cache on each router after restart',40)
        initial=caches()
    record('RTR_READY',dict(active=initial,vrps=4))
    # Standalone origin policy fixtures using the actual validated /48s.
    # These are data checks only. They are never originated by a BGP speaker.
    import ipaddress
    auth=json.loads((env.trust/'vrps10.json').read_text())['roas']
    def validation(prefix,origin):
        target=ipaddress.ip_network(prefix)
        covering=[v for v in auth if target.subnet_of(ipaddress.ip_network(v['prefix']))]
        if not covering:return 'NotFound'
        if any(v['asn']=='AS'+str(origin) and v['maxLength']>=target.prefixlen for v in covering):return 'Valid'
        return 'Invalid'
    cases=[['2001:db8:10::/48',64499,'Valid'],['2001:db8:10::/48',64500,'Invalid'],
           ['2001:db8:10::/49',64499,'Invalid'],['2001:db8:90::/48',64499,'NotFound']]
    for prefix,origin,expected in cases:
        if validation(prefix,origin)!=expected:raise RuntimeError('Origin fixture mismatch')
    record('ROV_FIXTURES',cases)
