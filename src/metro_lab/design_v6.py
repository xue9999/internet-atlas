"""One ordered patch schedule drives the Linux and Junos configurations."""
from pathlib import Path
import ipaddress
import json

ROOT=Path(__file__).resolve().parent
SITES='abcdxy'
CLIENTS='ab'
BACKENDS='cd'
TENANTS=CLIENTS+BACKENDS
PROVIDERS='xy'
NAMES = dict(zip(SITES, ['access','access','hosting','hosting','transit-x','transit-y']))
AS = dict(zip(SITES,[64499,64499,64502,64502,64500,64501]))
LO = {r:f"2001:db8:{(AS[r]-64498)*10}::{2 if r in 'bd' else 1}" for r in SITES}
RID = {r:f'192.0.2.{i}' for i,r in enumerate(SITES,101)}
ORIGINS = {n:f'2001:db8:{10*(n-64498)}::/48'for n in sorted(set(AS.values()))}
BASE = {r:f"2001:db8:{10 if r in CLIENTS else 40}:{r}::" for r in TENANTS}
SERVER = {r:BASE[r]+'10'for r in TENANTS}
OOB = ['192.0.2.10','192.0.2.11']
PEER = {'a':'b','b':'a','c':'d','d':'c'}
# (site, local port, IPv6 address/prefix, remote site, remote port, remote address/prefix).
# h* denotes an endpoint rather than a router.
WIRES={}
for i,(a,p,b,q) in enumerate(['a0b0','a1b1','c0d0','c1d1','x0y0','x1y1','a2x2','b2y2','c2x3','d2y3'],1):
    net=f'2001:db8:ff:{i:x}::'
    WIRES[f'{i:x}']=(a,'p'+p,net+'2/127',b,'p'+q,net+'3/127')
for h in TENANTS:
    WIRES['host-'+h]=(h,'p3',BASE[h]+'1/64','h'+h,'lan',SERVER[h]+'/64')

def links(r):
    for k,(a,p,x,b,q,y)in WIRES.items():
        if r==a: yield k,p,x,b,q,y
        if r==b: yield k,q,y,a,p,x

def external(r):
    for k,p,x,b,q,y in links(r):
        if b in AS and AS[r]!=AS[b]:
            yield k,p,x.split('/')[0],b,y.split('/')[0]

def preferences(r,b):
    # Limit export in both directions. A route learned from X is never exported
    # to Y by an endpoint. Transit routers prefer a directly attached customer.
    if r in TENANTS:
        return set(ORIGINS)-{AS[r]}, {AS[r]},100
    if b in TENANTS:
        return {AS[b]},set(ORIGINS)-{AS[b]},200
    return set(ORIGINS)-{AS[r]},set(ORIGINS)-{AS[b]},100

def net_id(r):
    return f'49.{1 if r in CLIENTS else 2:04d}.0000.0000.{SITES.index(r)+1:04d}.00'

def isis(r):
    lines=['hostname metro-'+r,'router isis METRO',' net '+net_id(r),
           ' is-type level-2-only',' metric-style wide',' lsp-gen-interval 1',' spf-interval 1','exit']
    for port in ['lo','p0','p1','p3']:
        lines+=['interface '+port,' ipv6 router isis METRO']
        if port in ['lo','p3']:lines+=[' isis passive']
        else:lines+=[' isis network point-to-point',' isis hello-interval 1',
                     ' isis hello-multiplier 3',' isis metric 10']
        lines+=['exit']
    return '\n'.join(lines)+'\n'

def bgp(r):
    servers=OOB if SITES.index(r)%2==0 else OOB[::-1]
    lines=['hostname metro-'+r,'rpki',' rpki retry_interval 3',
           *[f' rpki cache {ip} 3323 preference {i}' for i,ip in enumerate(servers,1)],'exit']
    peers=[]
    for k,port,local,b,peer in external(r):
        received,sent,pref=preferences(r,b)
        tag=k.upper()
        for direction,prefs in [('IN',received),('OUT',sent)]:
            for n in sorted(prefs):
                lines+=['ipv6 prefix-list '+direction+tag+' permit '+ORIGINS[n]]
        lines+=['route-map IN'+tag+' deny 5',' match rpki invalid','exit']
        if r in PROVIDERS and b in TENANTS:
            lines+=['bgp as-path access-list CLIENT'+tag+' permit ^'+str(AS[b])+'$']
        lines+=['route-map IN'+tag+' permit 10',' match ipv6 address prefix-list IN'+tag]
        if r in PROVIDERS and b in TENANTS:lines+=[' match as-path CLIENT'+tag]
        lines+=[' set local-preference '+str(pref),'exit']
        peers.append((peer,AS[b],tag))
    if r in PEER:peers.append((LO[PEER[r]],AS[r],None))
    lines+=['router bgp '+str(AS[r]),' bgp router-id '+RID[r],
            ' bgp ebgp-requires-policy',' bgp network import-check',
            ' no bgp default ipv4-unicast',' timers bgp 2 6']
    af=[' address-family ipv6 unicast','  network '+ORIGINS[AS[r]]]
    for peer,asn,tag in peers:
        line=' neighbor '+peer+' '
        lines += [line+'remote-as '+str(asn),line+'timers connect 2',line+'shutdown']
        af += [' '+line+'activate',' '+line+'maximum-prefix 4']
        if tag is None:
            lines += [line+'update-source lo']
            af += [' '+line+'next-hop-self']
        else:
            af+=[' '+line+'route-map IN'+tag+' in',
                 ' '+line+'prefix-list OUT'+tag+' out',
                 ' '+line+'soft-reconfiguration inbound']
    lines+=af+[' exit-address-family','exit']
    return '\n'.join(lines)+'\n'

def files():
    data={'zebra.conf':'! Linux configures links, loopbacks and discard routes.\n',
          'roas.txt':''.join(f'A: {v} => {k}\n'for k,v in ORIGINS.items()),
          'topology.json':json.dumps({'routers':{r:{'name':NAMES[r],'router_id':RID[r],
                              'loopback':LO[r],'asn':AS[r],'origin':ORIGINS[AS[r]]}
                             for r in SITES},'wires':WIRES,'rtr':OOB},indent=2)+'\n'}
    for r in SITES:
        data[f'frr/{r}-bgpd.conf']=bgp(r)
        if r in TENANTS:data[f'frr/{r}-isisd.conf']=isis(r)
    return data

def verify(write=False):
    ports=set()
    networks=[]
    for k,(a,p,x,b,q,y)in WIRES.items():
        left,right=map(ipaddress.ip_interface,(x,y))
        if left.network!=right.network or left.ip==right.ip:raise ValueError(k)
        if any(left.network.overlaps(net) for net in networks):raise ValueError(k)
        networks.append(left.network)
        for tag in [(a,p),(b,q)]:
            if tag in ports:raise ValueError(tag)
            ports.add(tag)
    if {p for p in ports if p[0]in AS}!={(r,'p'+str(i))for r in SITES for i in range(4)}:raise ValueError('Port map')
    for path,s in files().items():
        target=ROOT/path
        if write:
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(s.encode())
        if target.read_bytes()!=s.encode():raise ValueError('Configuration mismatch in '+path)
    print('Configuration check passed. Six routers, four origins, 14 links and two RTR endpoints.',flush=True)

if __name__=='__main__':
    import sys
    verify(sys.argv[1:]==['generate'])
