"""Publish a role once while retaining the details behind each symbol and wire."""
from collections import defaultdict

import access_groups, carrier_groups, service_groups

# One physical facility, attachment, or function can appear in several lessons.
# Keep the owner first. Its ID, stencil and evidence apply to the overview.
GROUPS = {
    **access_groups.GROUPS, **carrier_groups.GROUPS, **service_groups.GROUPS,
    'fiber_wdh o_hubdc ops_wdh': (
        'Colocation and transport', 'Warsaw Data Hub · Łazy',
        'Orange connects servers in four halls to carriers and cloud providers through local fibre cross-connects. Independent power feeds and diverse fibre routes protect against different failures.',
        'Four 400 m² halls · dark fibre, DWDM, Ethernet, Fibre Channel, IP and MPLS · IG-541 fire suppression'),
    'hosting_wa1 cloud_wa1 transit_wa': (
        'Carrier and cloud hub', 'Equinix WA1 · Warsaw',
        'A tenant can patch its router to a carrier, an exchange or a cloud provider in the same building. Two circuits in separate rooms still depend on the same facility.',
        'Centrum LIM · Open Transit, Arelion and NTT · AWS Direct Connect, Azure ExpressRoute and Google Dedicated Interconnect'),
    'fiber_katowice records_optics': (
        'Optical backbone link', 'Warsaw to Katowice',
        'Two Ethernet signals share one wavelength between Warsaw and Katowice. The routers see two separate interfaces, but a fault on the optical path can interrupt both.',
        '2 × 400GbE client interfaces on one 800 Gb/s wavelength'),
    'ix_cpop o_21395 records_cpop': (
        'Content peering', 'Orange Content PoP · Warsaw',
        'Networks learn routes to Orange’s content platform through TPIX open peering or a dedicated VLAN. The video service chooses a cache to answer each request.',
        'AS21395 · Orange CDN · shared peering LAN or Content VLAN'),
    'ix_lan records_roles': (
        'Peering LAN', 'TPIX · shared Ethernet',
        'Each member learns routes through a route server or a direct BGP session. The exchange switches frames to the chosen next hop without adding an AS hop.',
        'Layer 2 Ethernet · ARP for IPv4 · Neighbor Discovery for IPv6'),
    'ix_mpls o_33900': (
        'Orange peering port', 'MPLS network · TPIX',
        'A member that selects the Orange MPLS network as its next hop sends Ethernet frames to this interface on the shared peering LAN.',
        'TPSA-MPLSNET-AS · AS33900 · 195.149.235.253'),
    'ix_tpnet o_net': (
        'Domestic IP access', 'TPNET · dedicated VLAN',
        'Internet.tpnet provides BGP routes to Orange’s network and its downstream networks. A separate VLAN on the same port can carry TPIX open peering.',
        'AS5617 · Internet.tpnet · separate BGP policy for each service'),
    'access_bsa o_bsa': (
        'Bitstream handoff', 'Partner to Orange · service VLANs',
        'In reverse bitstream access, the partner operates the fibre and electronics up to the home terminal. At the handoff, Orange takes over the subscriber traffic for its retail services.',
        'Orange rBSA · three service VLANs · 10GbE or 100GbE port at the point of interconnection (PSS)'),
    'hosting_oca o_ocache': (
        'Embedded video cache', 'Netflix · playback and cache fill',
        'The appliance fills its storage ahead of demand. It serves eligible viewers from inside the access provider’s network, saving upstream capacity during playback. The Orange journeys illustrate this placement.',
        'Netflix Storage OCA · FreeBSD, NGINX and BIRD · 2U · up to 120 TB raw flash · up to 2 × 100 Gb/s'),
    'ops_soc o_sec': (
        'Security operations', 'Event analysis and response',
        'Analysts correlate event logs with traffic flows and routing changes to investigate an incident. During a flood they can coordinate filtering upstream of the overloaded link.',
        'Orange SOC · HP ArcSight or IBM QRadar for security event management'),
    'records_identities o_43447': (
        'Routing domains', 'Six Orange networks',
        'One operator can use several autonomous systems with independent policies. TPNET, MIX2, Orange CDN and Centertel originate the prefixes shown here.',
        'AS5617 · AS29535 · AS21395 · AS12743 · AS33900 · AS43447'),
    'o_ris transit_rib': (
        'BGP path comparison', 'Routes to TPNET · 23 collectors',
        'After collapsing repeated AS numbers, the last network before TPNET in 329 views was Open Transit in 208, Arelion in 119 and i3D.net in two. The two direct i3D.net feeds alone cannot establish a transit relationship.',
        'RIPE RIS · 83.0.0.0/11 · 329 BGP paths · 258 distinct AS sequences'),
    'transit_lon transit_fra transit_vie transit_pao transit_ams': (
        'BGP route collectors', 'European and US peering sites',
        'Collectors receive BGP updates from participating networks. Compare the paths to TPNET in each city to see how different upstreams and repeated AS numbers affect the advertised route.',
        'RIPE RIS · London RRC01 · Frankfurt RRC12 · Vienna RRC05 · Palo Alto RRC14 · Amsterdam RRC25 (multihop)'),
    'probes_zg transit_anchor o_atlas': (
        'Traceroute probe', 'Zielona Góra · Orange network',
        'A RIPE Atlas probe sends UDP packets with increasing time-to-live (TTL) values to root nameservers. Replies reveal the addresses of successive hops and the time it takes to reach each one and return.',
        'PROGrak · RIPE Atlas anchor 4387 · probe 7698 · AS5617 · IPv4'),
    'probes_k6 transit_kroot': (
        'K-root reply', 'Destination reached at hop 6',
        'The K-root anycast address replied to all three probes from Zielona Góra at hop 6. The round-trip times measure the path to the server. A DNS lookup adds query processing.',
        '193.0.14.129 · 8.385, 8.294 and 8.867 ms · median 8.385 ms'),
    'probes_de probes_fra probes_us': (
        'Comparison probes', 'Germany and the United States',
        'Probes in three other cities measure paths to the same root services. Anycast can direct each probe to a different site even when the destination address is identical.',
        'RIPE Atlas · Nuremberg 6332 · Frankfurt 7724 · Los Angeles 7516'),
}

LABELS = {**access_groups.LABELS, **carrier_groups.LABELS, **service_groups.LABELS,
          'dns_rov':('Route validation router','BGP import · origin checks'),
          'hosting_fra':('Hosting border router','Hetzner · Frankfurt'),
          'sat_box':('Satellite home router','Home LAN to satellite modem'),
          'econ_cloud':('Cloud access charges','AWS · port hours and data'),
          'hosting_waw':('Hosting peer router','Hetzner · TPIX Warsaw'),
          'records_edge':('On-net cache router','Local media delivery'),
          'probes_l8':('L-root reply','Destination reached at hop 8'),
          'probes_d9':('D-root reply','Destination reached at hop 9')}
# Hop numbers teach why these paths fork. The responding IP belongs in detail.
for branch, hops, targets in [('',range(1,4),'K, L and D'), ('',range(4,6),'L and D'),
                              ('k',[4,5],'K'), ('l',[6,7],'L'), ('d',[6,7,8],'D')]:
    for hop in hops:
        LABELS[f'probes_{branch}{hop}'] = (('Shared hop ' if not branch else targets+'-root hop ')+str(hop),
                                            'Towards '+targets if not branch else 'Traceroute · TTL '+str(hop))

families = {ids.split()[0]: (ids.split(), fields) for ids,fields in GROUPS.items()}
owners = {key:owner for owner,(ids,_) in families.items() for key in ids}
assert len(families)==len(GROUPS) and len(owners)==sum(len(ids) for ids,_ in families.values())
def owner(key):
    return owners.get(key,key)

# These equivalent fan-outs can share a wire. Parallel services on a trunk,
# individual lab cables and named transit announcements stay separate.
BUNDLES = {
    'dns_stub dns_public': ('DNS options','The client can query a public recursive service or a local resolver.'),
    'dns_orange dns_kirdan': ('Child NS','The resolver chooses an authoritative server for nask.pl.'),
    'dns_eu dns_uke': ('Regulation','EU and national rules define the regulator’s responsibilities.'),
    'fiber_wdh fiber_lodz': ('Second site','Łódź or Warsaw Natolin can host replicas of a service running in Łazy.'),
    'transit_oti_bgp transit_ntt_lon': ('5511→2914','NTT learns the TPNET route through Open Transit in London and Frankfurt.'),
    'transit_ntt_lon transit_lon': ('BGP feeds','NTT advertises the same AS path to collectors in London and Frankfurt.'),
    'transit_sp_fra transit_lon': ('BGP feeds','Sparkle advertises the TPNET prefix in Frankfurt and Palo Alto.'),
    'transit_arl_bgp transit_lon': ('BGP feeds','Arelion advertises the TPNET prefix in London and over a multihop session in Amsterdam.'),
    'o_rrb o_pe': ('iBGP','The edge router receives updates from both route reflectors.'),
    'o_mgmt records_identities': ('Monitoring','Orange CERT monitors six separate autonomous systems.'),
    'ix_mx ix_ms': ('Members','Microsoft uses bilateral peering and OVHcloud offers open peering. Meta also connects here.'),
    'ix_policy ix_rs1': ('Exports','Both route servers apply export policy before distributing routes.'),
    'ix_access ix_kaz': ('Site links','Members can connect to TPIX in Warsaw or Katowice.'),
    'ix_cpop ix_oca': ('Video','The content platform gives viewers access to Netflix, Google and television services.'),
    'sub_neo sub_bras': ('PPP','The subscriber router uses PPP to carry native dual stack or IPv6 with DS-Lite.'),
    'sub_ipmpls sub_aftr': ('DS-Lite','The backbone routes encapsulated traffic to an active gateway or the standby.'),
    'sub_broadband sub_account': ('RADIUS','The access server reports usage and receives policy changes.'),
    'probes_de probes_v6': ('IPv6','Frankfurt reached K-root over IPv6. Nuremberg received only intermediate replies.'),
    'probes_all probes_de': ('Origins','The comparison includes probes in Nuremberg, Frankfurt and Los Angeles.'),
    'mob_perm mob_lazy': ('Spectrum','Radio permits tie a band to a station and location.'),
    'mob_opl mob_warsaw': ('NSA trials','Orange tested LTE and NR together in Warsaw and Lublin.'),
    'mob_bbu mob_fiber': ('Backhaul','Fibre and microwave are alternative connections between a radio site and the rest of the network.'),
    'cloud_slurm cloud_gh': ('Job allocation','Slurm assigns work to CPU or GPU nodes according to the requested resources.'),
    'cloud_gh cloud_sling': ('Slingshot','CPU and GPU nodes share the cluster network for messages and storage traffic.'),
}
BUNDLES = {frozenset(pair.split()):fields for pair,fields in BUNDLES.items()}

def wire_groups(edges):
    """Keep ordered endpoints and the exact protocol of each route choice."""
    batches = defaultdict(list)
    for edge in edges:
        a,b = owner(edge['a']),owner(edge['b'])
        pair = frozenset((a,b))
        if pair in BUNDLES:
            key = pair if edge['both'] else (a,b)
            title,desc = BUNDLES[pair]
        elif (a in ('records_tp','records_mix','records_cdn') and b.startswith('records_')
              and b!='records_tp' and ' / ' in edge['t']):
            # Only origin counts, never the transit announcements on the same pair.
            key = (a,b)
            title,desc = 'IPv4 / IPv6','Compare how often the neighbouring network appears beside the origin for each address family.'
        else:
            key = edge['id']
            title,desc = None,None
        batches[key,edge['k'],edge['e'],edge['both'],title,desc].append(edge)
    for (*_,title,desc),batch in batches.items():
        yield owner(batch[0]['a']),owner(batch[0]['b']),batch,title,desc

def citations(items):
    return list(dict.fromkeys(i for item in items for i in item['r']))

def publish(nodes,edges,paths):
    """Project after binding references, packet details and exact journey legs."""
    grouped = {}
    assert owners.keys() <= nodes.keys() and LABELS.keys() <= nodes.keys()
    for key,n in nodes.items():
        if key!=owner(key):
            continue
        if key in families:
            ids,(title,subtitle,body,model) = families[key]
            members = [{k:v for k,v in nodes[i].items() if k not in ('x','y')} for i in ids]
            n = {k:n[k] for k in ('id','g','icon','e')}
            n.update(t=title,u=subtitle,d=body,model=model,members=members,r=citations(members))
            if members[0].get('capture'):
                n['capture']=members[0]['capture']
        elif key in LABELS:
            n['alias'] = [n['t'],n['u']]
            n['t'],n['u'] = LABELS[key]
            if key.startswith('probes_') or key in ('records_hetz','o_mup','mob_epdg','mob_aaa','mob_rules','web_quic','web_tls','web_h2','web_h3'):
                n['model'] = n['alias'][1]
        grouped[key]=n

    visible = []
    used = {key for p in paths for key in p['linkIds']}
    for a,b,batch,title,desc in wire_groups(edges):
        active = [v for v in batch if v['id'] in used]
        if a==b:
            assert not active
            node = grouped[a]
            node.setdefault('internal',[]).extend(batch)
            node['r'] = citations([node,*batch])
            continue
        if len(batch)>1:
            assert len(active)<=1 and title, (a,b,active)
            v = (active or batch)[0]
            assert owner(v['a'])==a and owner(v['b'])==b
            wire = {k:v[k] for k in ('id','k','e','both')}
            wire.update(t=title,d=desc,r=citations(batch),cases=batch)
        else:
            v = batch[0]
            wire = dict(v)
            if a in families or b in families:
                wire['ends']=[v['a'],v['b']]
        wire.update(a=a,b=b)
        visible.append(wire)

    index = {v['id']:i for i,v in enumerate(visible)}
    for p in paths:
        raw = p['p']
        p['p'] = list(map(owner,raw))
        if any(k in families for k in p['p']):
            assert len(set(raw))==len(set(p['p'])),p['t']
            p['steps']=raw
        p['links'] = [index[k] for k in p['linkIds']]
    return grouped,visible

# Positions are local grid coordinates. Retire empty enclosures along with
# duplicate symbols, especially AS boxes, which assert administrative ownership.
MOVE = {
    'dns_kirdan':(2,3),'dns_iana':(5,1),'dns_ripe':(6,0),'dns_eu':(5,2),
    'transit_dt':(2,0),'transit_eu':(4,0),'transit_lon':(5,1),
    'transit_ntt_lon':(3,1),'transit_ntt_us':(3,2),'transit_sv':(5,2),
    'transit_sp_fra':(3,3),'transit_arl':(0,2),
    'o_rrb':(2,0),'o_mgmt':(5,5),'o_bng2':(0,4),
    'ix_rs1':(4,0),'ix_oca':(1,3),'ix_kaz':(4,2),'ix_access':(4,3),
    'ix_hardware':(3,4),'ix_ms':(4,5),
    'o_lookup':(0,0),'o_ris':(2,0),'records_identities':(4,0),'records_rov':(6,0),
    'records_cent':(0,1),'records_tp':(1,2),'records_cdn':(3,1),
    'records_mix':(5,2),'records_hetz':(7,1),
    'probes_de':(2,3),'probes_v6':(3,3),'probes_mpls':(5,3),
    'mob_lazy':(4,0),'mob_fiber':(4,1),'cloud_zonea':(3,2),
    'lab_setup':(1,0),
}

def arrange(name,s):
    s['nodes'] = [[k,*MOVE.get(k,(x,y)),*rest] for k,x,y,*rest in s['nodes'] if k==owner(k)]
    boxes=s['boxes']
    if name=='transit':
        s['boxes']=[boxes[0],[0,2,2,1,'AS1299 · Arelion','as'],boxes[2],
                    [4,0,1,1,'AS13237 · euNetworks','as'],
                    [2,1,3,2,'AS2914 · NTT Global IP Network','as'],
                    [2,3,3,1,'AS6762 · Sparkle','as']]
    elif name=='records':
        s['boxes']=[[0,0,4,1,'Path selection and forwarding','group'],
                    [4,0,4,1,'Routing domains and origin validation','group'],
                    [0,1,8,3,'BGP announcements   /   Follow the arrows from each origin to neighbouring networks','group']]
    elif name=='ix':
        s['boxes']=boxes[:9]+[[2,4,4,1,'Router hardware and software','group']]+boxes[10:12]+[
            [3,5,3,1,'Other peering policies','group']]
    elif name=='orange':
        s['boxes']=[*boxes[:5],[4,3,2,1,'Local content and wholesale access','group'],
                    boxes[6],[4,4,2,2,'Network security','group']]
    elif name=='cloud':
        s['boxes']=[[0,0,2,1,'Warsaw  ·  dedicated interconnection','group'],*boxes[1:]]
