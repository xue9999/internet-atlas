"""Draw proposed hardware, measured guest sessions and independent management links."""
def add_metro(s,bom):
    s['boxes'] += [
        [0,2,2,2,'AS64499   /   Client access','as'],
        [2,2,1,1,'AS64500   /   X','as'],
        [2,3,1,1,'AS64501   /   Y','as'],
        [3,2,2,2,'AS64502   /   Service hosting','as'],
        [5,2,3,2,'Management, time & trust services','group']]
    def add(id,x,y,icon,t,u,body,r,model=None,ev='example'):
        n=['metro_'+id,x,y,t,u,icon,ev,body,r]
        if model:n.append(model)
        s['nodes'].append(n)
    def edge(a,b,k,t,body,r):
        s['edges'].append(['metro_'+a,'metro_'+b,k,'example',t,body,r])
    info={
        'a':(1,2,64499,'10',1,101),'b':(1,3,64499,'10',2,102),
        'x':(2,2,64500,'20',1,105),'y':(2,3,64501,'30',1,106),
        'c':(3,2,64502,'40',1,103),'d':(3,3,64502,'40',2,104)}
    ports={id:[]for id in info}
    for l,a,b,m in bom['wires']:
        A=a[0].lower()
        if 'Host' in l:
            B='host'+A
            prefix='2001:db8:'+info[A][3]+':'+A+'::'
            ports[A].append(a+' ⇄ '+b+'   ·   '+prefix+'1/64')
            desc=f'{a} ↔ {b}  ·  {m}. The router at {prefix}1/64 is the IPv6 default gateway for the Linux host at {prefix}10/64. This is the host’s only data link. Losing the cable isolates the host even when both transit carriers are available.'
            edge(A,B,'physical','DAC '+a,desc,['build_router','build_nic',103,351])
        else:
            B=b[0].lower()
            prefix='2001:db8:ff:'+l+'::'
            ports[A].append(a+' ⇄ '+b+'   ·   '+prefix+'2/127')
            ports[B].append(b+' ⇄ '+a+'   ·   '+prefix+'3/127')
            unlike=info[A][2]!=info[B][2]
            text=('Establish IPv6 eBGP between AS%d and AS%d. '%(info[A][2],info[B][2]) + ('Export only own and eligible customer routes to the peer.' if l in ('5','6') else 'The client advertises its assigned aggregate. Apply exact prefix and origin filters on the transit side.')) if unlike else 'Run IS-IS level 2 with metric 10 on both equal-cost spans. Peers establish iBGP over their loopbacks.'
            desc=f'Span {l}   ·   {a} ↔ {b}   ·   {m}.\n\n{a}   {prefix}2/127\n{b}   {prefix}3/127\n\n{text}\n\nTerminate two strands on matched LR4 optics. Limit each engineered route to the qualified loss budget and reach. Record panel, core, attenuation, shared risks and test results. Labels use logical socket numbers. Map them to actual interface names before activation.'
            edge(A,B,'physical',a+'–'+b,desc,['build_127','build_router','build_optic','build_jisis',305,324])
    for h,(x,y,asn,net,lo,rid) in info.items():
        assert len(ports[h])==4
        host=h.upper()
        addr=f'2001:db8:{net}::{lo}'
        if h in 'xy':
            role='Transit'
            access,service,peer=('A','C','Y') if h=='x' else ('B','D','X')
            note=f'{host} carries traffic between access router {access} and hosting router {service}. It prefers routes learned directly from these customers and can reach them through carrier {peer} over two parallel eBGP links.'
        else:
            role='Access' if h in 'ab' else 'Hosting'
            local='client' if h in 'ab' else 'server'
            peer,carrier={'a':('B','X'),'b':('A','Y'),'c':('D','X'),'d':('C','Y')}[h]
            note=f'{host} connects {local} {host} to carrier {carrier}. If that uplink fails, traffic can cross either of two equal-cost links to router {peer} and leave through the other carrier. The pair exchanges routes over iBGP and uses IS-IS to reach each other’s loopbacks.'
        body=(note+f'\n\nAS{asn}   ·   Router ID 192.0.2.{rid}\nLoopback {addr}/128\n\n'+'\n'.join(sorted(ports[h]))+
              f'\n\nFRRouting runs in Linux namespace m6-{h} in the IPv6 lab. Ports p0–p3 correspond to sockets {host}0–{host}3. The separate mgmt interface uses 192.0.2.{rid}/24.')
        add(h,x,y,'border',role+' router '+host,addr+'/128',body,
            ['build_router','build_rid','build_127','build_jisis',305,'metro_frr','metro_netns'],
            'Proposed Juniper MX204 · Junos OS · 4 × 100GbE')
        if h not in 'xy':
            pref=f'2001:db8:{net}:{h}::'
            role='Test client' if h in 'ab' else 'DNS & web server'
            desc=(f'Client {host} uses Unbound to validate DNSSEC answers from the private DNS hierarchy. It resolves www.metro.test. and checks the TLS certificate and HTTP response from servers C and D separately.'
                  if h in 'ab' else
                  f'Server {host} serves www.metro.test. over HTTPS at {pref}10. Three BIND 9 instances answer for the private root at {pref}53, test. at {pref}54 and metro.test. at {pref}55.')
            add('host'+h,x+(-1 if h in 'ab' else 1),y,'compute',role+' '+host,pref+'10/64',
                desc+f'\n\nUse {pref}1 as the gateway. The proposed Linux host connects to router {host} through one ConnectX-5 EN MCX515A-CCAT adapter in a PCIe Gen 3 x16 slot and a QSFP28 direct-attach cable.',
                ['build_nic','build_names','build_unbound',351,375],'Proposed NVIDIA ConnectX-5 EN · 100GbE')
    for row in [
        ('console',5,2,'lan','Console network','Out-of-band access · 6 sites','Each site has a separate management link for serial console access and power control. If a routing change cuts off the service network, the operator can still reach the router and restore its previous configuration.',['build_nc','build_metrics']),
        ('control',6,2,'noc','Router management','NETCONF · rollback','The management station compares a router’s running configuration with the intended version. On devices that support confirmed commits, a change automatically rolls back if the operator loses contact and cannot confirm it before the timeout.',['build_nc']),
        ('time',7,2,'assure','Time servers','NTP · independent clocks','NTP synchronises router logs, route validators and DNS signers. A clock error can make a valid signature appear expired and can reverse the apparent order of events during an outage. Compare offsets against independent time sources.',[391]),
        ('origin',5,3,'rpki','Route validators','RPKI to routers · RTR','Two Routinator processes validate four /48 origin authorisations and serve the results to all six routers over RTR. They listen on TCP port 3323 at 192.0.2.10 and 192.0.2.11. Each uses its own repository copy in the same Linux guest. When either process stops, the routers use the surviving validator.',['build_tal','build_rt',332,'metro_rtr','metro_netns'],'Routinator 0.16.2 · two instances','observed'),
        ('ca',6,3,'rir','RPKI publisher','4 authorised /48 origins','Krill issues one route origin authorisation for each of the four networks. Each permits a specific AS to originate its exact /48. The validators retrieve the signed objects over HTTPS using RRDP inside the m6-oob management namespace. The lab has its own private trust anchor.',['build_krill','build_tal',329,'metro_rtr','metro_netns'],'Krill 0.16.2 · private CA','observed'),
        ('keys',7,3,'ca','DNS & TLS trust','Root DNSKEY  /  local TLS CA','The private root DNSKEY lets Unbound validate the delegations to test. and metro.test. A separate certificate authority issues the HTTPS server certificates. The clients accept www.metro.test. and reject a mismatched host name. The guest generates fresh keys at boot.',['build_names','build_unbound',370,380,'metro_rtr','metro_netns'],None,'observed')]:
        add(*row)
    edge('control','console','admin','Recovery','Manage the physical routers via an independent administrative network. This dependency is separate from the 14 test links.',['build_nc'])
    edge('time','control','control','NTP','Establish time before interpreting the logs and testing authentication windows.',[391])
    edge('time','keys','control','Time','Check certificate and DNSSEC validity against a known clock.',[391,370,380])
    edge('ca','origin','control','RPKI','Repository objects are fetched and verified independently by the two relying parties.',['build_rt','build_krill'])
    edge('control','ca','admin','Bootstrap','Ensure the private repository and trust anchors can be reached over the management network.',['build_tal','build_nc'])
    s['edges'].append(['build_paths','metro_a','admin','example','Patch list','Router A uses A0 and A1 for the two links to B, A2 for carrier X and A3 for the local client.', ['build_router','build_optic']])
    control_map(s,bom,info)
    s['routes'] += [
        ['Metro · primary path','metro_hosta metro_a metro_x metro_c metro_hostc','Router A learns the hosting /48 from X. Traffic for server C leaves A on port A2 and crosses X to C over two fibre spans. Each host attaches to its local router by direct-attach cable.',{1:'A2–X2',2:'C2–X3'}],
        ['Metro · carrier X unavailable','metro_hosta metro_a metro_b metro_y metro_d metro_c metro_hostc','After convergence, use B and carrier Y. The internal A–B and D–C pairs each have an alternate link. Check both directions. The highlighted route fixes spans 1 and 3. Compare the captured flow in the fault explorer. Parallel links may hash differently.',{1:'A0–B0',2:'B2–Y2',3:'D2–Y3',4:'C0–D0'}]]


def control_map(s,bom,info):
    s['sources'].update({
     'metro_frr':['FRRouting','BGP and RPKI · FRR 8.4','https://docs.frrouting.org/en/stable-8.4/bgp.html','Policy, cache preference, maximum prefix counts, address families, soft reconfiguration and RPKI inspection. The console logs establish the exercise results.'],
     'metro_igp':['FRRouting','IS-IS · FRR 8.4','https://docs.frrouting.org/en/stable-8.4/isisd.html','Point-to-point level 2 adjacency, wide metrics, passive interfaces and timer controls.'],
     'metro_rtr':['NLnet Labs','Routinator · command reference','https://routinator.docs.nlnetlabs.nl/en/stable/manual-page.html','Private TALs, separate stores, local RRDP trust, server mode, RTR listeners and retry timers.'],
     'metro_netem':['Linux man-pages','tc-netem · network emulation','https://man7.org/linux/man-pages/man8/tc-netem.8.html','Netem can emulate loss in the guest. The selected test sets 100% loss on both outgoing interfaces of each disabled span.'],
     'metro_netns':['Linux man-pages','Network namespaces','https://man7.org/linux/man-pages/man7/network_namespaces.7.html','Separate device, protocol, socket and routing state on one Linux kernel. These remain one hardware failure domain.'],
     'metro_tcp':['tcpdump','tcpdump · packet capture','https://www.tcpdump.org/manpages/tcpdump.1.html','Snap length, interface selection, immediate delivery and reported kernel losses. Only synthetic local exercise traffic is inspected.'],
     'metro_veth':['Linux man-pages','veth · paired virtual devices','https://man7.org/linux/man-pages/man4/veth.4.html','Virtual devices connect isolated network namespaces. The lab records TCP handshake headers on both client and service paths.'],
     'metro_payload':['ESnet','iperf3 invocation','https://software.es.net/iperf/invoking.html','The two-second, 10 Mb/s UDP run is a virtual forwarding check. It cannot certify 60 Gb/s service.']})
    def observed(a,b,title,msg,refs,key):
        s['edges'].append(['metro_'+a,'metro_'+b,'control','observed',title,msg,refs,
                           dict(id='v6.'+key,both=True,capture='ipv6',scope='Isolated IPv6 guest · logical sessions')])
    for e in s['edges']:
        if e[:2]==['metro_ca','metro_origin']:
            e[3]='observed'
            e[4]='HTTPS RRDP'
            e[5]='Both validators fetch the private trust anchor and repository through the management namespace. A local hosts entry resolves rpki.metro.test. This request runs on loopback and does not use a data carrier.'
            e[6]+=['metro_rtr']
            e.append(dict(id='v6.rrdp',both=True,capture='ipv6',scope='Isolated IPv6 guest · HTTPS on localhost'))
    for i,r in enumerate('abcdxy'):
        ip='192.0.2.'+str(info[r][5])
        first,second=(10,11) if i%2==0 else (11,10)
        observed(r,'origin','RTR '+r.upper(),f'The FRR client at {ip} connects to the private cache pair on TCP 3323. Prefer 192.0.2.{first}, with 192.0.2.{second} second. A management bridge connects the six mgmt interfaces. Verify the four distinct /48 records before bringing up any BGP peer.',[332,'metro_frr','metro_rtr','metro_netns'],'rtr.'+r)
        s['edges'].append(['metro_console','metro_'+r,'admin','example','Admin '+r.upper(),'Dedicated console and IP management for site '+r.upper()+'. Provide independent power, authenticated access and a tested serial recovery path. The virtual exercise uses a local namespace and Unix management sockets. It does not test the physical console circuit.',['build_nc','build_router'],dict(id='mgmt.console.'+r)])
    for number,left,right,_ in bom['wires'][:10]:
        a,b=left[0].lower(),right[0].lower()
        msg=f'Logical span {number}. The IPv6 guest connects {left} and {right} under 2001:db8:ff:{number}::2/127. '
        if info[a][2]==info[b][2]:
            observed(a,b,'IS-IS '+number,msg+'Each independent point-to-point adjacency uses level 2 with metric 10. The exercise checks both adjacency state and the set of installed loopback next-hop interfaces after each cut and restoration.',['build_isis','metro_igp','metro_netem'],'isis.'+number)
        else:
            observed(a,b,'eBGP '+number,msg+'The two ASes exchange filtered IPv6 unicast routes. Validated origin records load first. The guest compares the set of established peers with the expected live sessions for every state.',[305,'metro_frr','build_127'],'ebgp.'+number)
    for a,b in [('a','b'),('c','d')]:
        observed(a,b,'iBGP '+a.upper()+b.upper(),'An internal session joins the two loopback addresses. Next-hop-self anchors the selected external next hop in the local AS. IS-IS resolves the remote loopback independently of BGP.',[305,'metro_frr','metro_igp'],'ibgp.'+a+b)
    for h in 'abcd':
        observed('keys','host'+h,'Trust '+h.upper(),('Unbound receives the private root DNSKEY and the test client receives the TLS trust anchor.' if h in 'ab' else 'BIND receives the signed zone files. The HTTPS server loads its own private test certificate and key.')+' This is local provisioning through the ephemeral filesystem. No network service transfers private keys.',[358,370,380,'build_names','build_unbound'],'keys.'+h)
    s['routes']+=[
        ['Metro · validators to router A','metro_ca metro_origin metro_a','The validators retrieve signed objects locally from the private repository. The router consumes validated prefix-origin information over a separate management network. Neither service forwards subscriber packets.'],
        ['Metro · distribute hosting reach','metro_c metro_x metro_a metro_b','Router C advertises 2001:db8:40::/48 to carrier X. X can export it to A over eBGP. If A selects that route, it can share it with B over iBGP. B resolves the next hop through IS-IS.',dict(via={0:'v6.ebgp.9',1:'v6.ebgp.7',2:'v6.ibgp.ab'})],
        ['Metro · console recovery','metro_control metro_console metro_x','In the proposed hardware layout, the operator can reach router X through its serial console even when all four data ports are down.']]
