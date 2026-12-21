"""Generate dated, scoped evidence panels on the shared sheet from the frozen data."""
import collections
import itertools
import json
from pathlib import Path
import statistics

OBS=json.loads((Path(__file__).parent/'observations.json').read_bytes())
DATE='19 December 2026 at 08:00 UTC'
IPV4='83.0.0.0/11'
IPV6='2a01:1000::/21'
CENT='194.9.223.0/24'
POP4='188.47.192.0/18'
POP6='2a00:f46::/36'
MIX4='195.149.236.0/22'
MIX6='2a01:11f0::/28'
HETZ='213.239.192.0/18'
STATES={r['prefix']:r for r in OBS['routes'] if r['at']==OBS['time']}
record_key=lambda p:'ris_'+STATES[p]['key']
def peers(n):return 'ris_peersAS'+str(n)
def announced(n):return 'ris_announcedAS'+str(n)
def trace_key(row):return 'ris_'+row['key']
def paths(prefix):return [OBS['records'][i][1] for i in STATES[prefix]['records']]
def counted(p,asn):
    # Only the last distinct ASN adjacent to the origin. No inference of a contract.
    return sum(len(x)>1 and x[-2]==asn for x in ([k for k,_ in itertools.groupby(r)] for r in paths(p)))
def section(title,subtitle):
    return dict(title=title,subtitle=subtitle,boxes=[],nodes=[],edges=[],sources={},routes=[])
def reference(s,k,org,title,url,note):
    s['sources'][k]=[org,title,url,note]

def public_refs(s):
    def ref(*args):reference(s,*args)
    stat='https://stat.ripe.net/docs/data-api/api-endpoints/'
    for key,title,note in [
        ('asn-neighbours','ASN neighbours','Left and right are positions on observed paths. A direct RIS feed can bias a left neighbour. The power field counts paths. The two peer fields count routes seen by peers.'),
        ('announced-prefixes','Announced prefixes','The default threshold is ten RIS peers. A short interval can omit local, brief or poorly visible announcements.'),
        ('bgp-state','BGP state','One timestamp and resource per request. Source IDs combine an RRC number and peer IP. No packet path or physical port follows from a BGP record.')]:
        ref('stat_'+key,'RIPE NCC · RIPEstat',title,stat+key+'.html',note)
    ref('ris_names','RIPE NCC','AS names · display labels',OBS['lookup']['url'],'The extract keeps labels only for the ASNs used in the observations. The live file changes over time. A name alone cannot establish network ownership or traffic.')
    ref('ris_rpki','RIPE NCC','RPKI repository archive · methodology','https://github.com/RIPE-NCC/internet-dataset-descriptions/blob/main/rpki-repo-archive.md','Dated repository products and changes to the archive process. This atlas compares routes with extracted VRPs.')
    for arch in OBS['archives']:
        ref('vrp_'+arch['ta'],'RIPE NCC · RPKI archive',arch['ta']+' · '+arch['time'].replace('T',' ')+' · JSON.xz',
            arch['url'],f"SHA-256 checked against the publisher’s sidecar file. The source contained {arch['count']:,} VRPs. The atlas retains covering records for the selected resources.")
    ref('probes_hints','IANA','Root servers · A to M','https://www.iana.org/domains/root/servers','Identifies each service letter, operator and IPv4 and IPv6 service address. An anycast address alone cannot identify the responding site.')
    ref('probes_builtin','RIPE NCC · RIPE Atlas','Built-in measurements','https://atlas.ripe.net/docs/getting-started/built-in-measurements','Background measurements have fixed targets and their own schedules. This extract uses existing results only.')
    ref('probes_format','RIPE NCC · RIPE Atlas','Measurement result format','https://atlas.ripe.net/docs/apis/measurement-result-format','Result fields, per-hop replies, missing responses and protocol-specific metadata.')
    ref('probes_icmp','RFC Editor','RFC 4950 · MPLS label stack in ICMP','https://www.rfc-editor.org/rfc/rfc4950.html','The optional extension can expose a label stack at the responding hop. Absence of the extension cannot rule out MPLS.')
    ref('probes_anycast','RFC Editor','RFC 4786 · Operation of anycast services','https://www.rfc-editor.org/rfc/rfc4786.html','Routing can direct the same address to different sites. A traceroute to the address does not determine server identity.')
    for name,item in OBS['queries'].items():
        if name.startswith('bgp'):
            row=next(v for v in OBS['routes'] if v['key']==name)
            ref('ris_'+name,'RIPE NCC · RIS',row['prefix']+' · '+row['at'].replace('T',' ')+' UTC',item['url'],
                f"{len(row['records'])} exact-prefix records. Open Route observations for all paths, peer IDs and returned communities.")
        elif name.startswith('peers') or name.startswith('announced'):
            asn=name.split('AS')[-1]
            n=OBS['networks'][asn]
            title='AS'+asn+' · '
            if name.startswith('peers'):
                title+='all-prefix neighbours'
                text=f"{len(n['neighbours'])} positional records, {n['counts']['unique']} distinct neighbours on {DATE}. Positions describe paths as seen at RIS."
            else:
                title+='visible origins'
                text=f"{len(n['announced'])} prefixes in the filtered 00:00–16:00 UTC interval on 19 December 2026. Preserve the visibility threshold and individual timelines."
            ref('ris_'+name,'RIPE NCC · RIPEstat',title,item['url'],text)
        elif name.startswith('anchor'):
            a=next(v for v in OBS['anchors'].values()if v['key']==name)
            ref('ris_'+name,'RIPE NCC · RIPE Atlas',f"Anchor {a['id']} · {a['city']}",item['url'],f"Probe {a['probe']} · {a['fqdn']}. Public anchor metadata retrieved separately from the traces.")
        elif name.startswith('trace'):
            traces=[v for v in OBS['traces']if v['key']==name]
            m=traces[0]
            ref('ris_'+name,'RIPE NCC · RIPE Atlas',f"{m['root']}-root · IPv{m['af']} · measurement {m['measurement']}",item['url'],
                f"{len(traces)} traces returned for 19 December 2026, 08:00–08:30 UTC. View all per-TTL replies and previous timeouts in the measurement panel.")

def records():
    s=section('Autonomous systems & BGP','Route origins, RPKI validation and how announcements travel between networks')
    public_refs(s)
    def ref(*args):reference(s,*args)
    def node(k,x,y,t,u,icon,d,r,e='fact'):s['nodes'].append(['records_'+k,x,y,t,u,icon,e,d,r])
    def edge(a,b,k,e,t,d,r):s['edges'].append([a,b,k,e,t,d,r])
    def link(a,b,t,d,r,stable_id,ev='fact'):
        edge('records_'+a,'records_'+b,'admin',ev,t,d,r)
        s['edges'][-1].append(dict(id=stable_id))
    ref('records_mx','Juniper Networks · news release','Orange Poland core upgrade · 2 Dec 2019','https://www.globenewswire.com/news-release/2019/12/02/1954514/0/en/Orange-Poland-Selects-Juniper-Networks-for-Major-Core-Network-Upgrade-to-Optimize-Traffic-Management-and-Increase-Network-Resilience.html','The vendor identifies four MX families in Orange Poland’s core and describes NorthStar traffic engineering. The announcement gives no current mapping of chassis to cities.')
    ref('records_north','Juniper Networks','NorthStar controller architecture','https://www.juniper.net/documentation/us/en/software/northstar6.2.1/northstar-controller-user-guide/topics/concept/northstar-controller-overview.html','Controller, topology acquisition and path computation capabilities. Release documentation does not identify an Orange deployment.')
    ref('records_pcep','RFC Editor','RFC 8231 · Stateful PCE','https://www.rfc-editor.org/rfc/rfc8231.html','A PCC reports LSP state and can delegate control of an LSP to a stateful PCE.')
    ref('records_rpl','Orange Wholesale','RPKI plans · customer and peering context','https://hurt-orange.pl/2022/11/rpki-jeszcze-bezpieczniejsza-siec-orange/','Prospective announcement of filtering. A customer session and TPIX open peering are separate policy contexts.')
    ref('records_800','Orange Polska','800 Gb/s line channel · April 2025','https://biuroprasowe.orange.pl/800-gb-s-w-sieci-szkieletowej-orange/','Historical 400 Gb/s footprint, the Warsaw–Katowice optical channel and its two 400 Gb/s clients. The line rate belongs to a different layer from router port rates.')
    ref('records_12743','RIPE Database','AS12743 · registered routing policy','https://rest.db.ripe.net/ripe/aut-num/AS12743.json','The operator declares AS5617 in policy. Compare the independent observations for 194.9.223.0/24. Registration alone cannot prove a session.')
    ref('records_access','Orange Wholesale','Internet.access · services for operators','https://hurt-orange.pl/operatorzy-krajowi/uslugi/dostep-do-internetu/internet-access/','Service description, local delivery and endpoint context. Product terms and specific appliance selection must be checked separately.')
    s['boxes']=[
        [0,0,4,1,'Orange networks   /   Routing identities and interfaces','group'],
        [6,0,2,1,'Content peering','group'],
        [0,1,4,1,'Route selection and packet forwarding','group'],
        [4,1,4,1,'Prefixes, origin validation and changes over time','group'],
        [0,2,8,2,'How BGP routes propagate   /   Follow arrows from the origin to neighbouring networks','group']]
    def node_as(k,x,y,t,u,icon,d,r,e):
        s['nodes'].append(['o_'+k,x,y,t,u,icon,e,d,r])
    node_as('12743',0,0,'Centertel network','AS12743 · 194.9.223.0/24','holder','Centertel originates 194.9.223.0/24 in AS12743. All 329 paths for this prefix end in 5617 12743. Read from the origin outwards, the announcement reaches TPNET before propagating to other networks.',['o_cert', 'records_12743', 'ris_bgp194.9.223.0_24', 'ris_peersAS12743'],'observed')
    node_as('43447',1,0,'ORANGE-PL network','AS43447 · CERT monitoring','holder','AS43447 identifies a separate routing domain monitored by Orange CERT. No origin prefix or neighbour appeared for this network in the selected RIS sample. Internal routing can still take place without an externally visible announcement.',['o_cert', 'ris_names', 'ris_peersAS43447', 'ris_announcedAS43447', 'stat_announced-prefixes'],'fact')
    node_as('33900',2,0,'Exchange interface','AS33900 · TPIX','nni','AS33900 (TPSA-MPLSNET-AS) has an interface on TPIX at 195.149.235.253. The IP address identifies the attachment on the exchange LAN. The ASN identifies the network in routing policy. Orange CERT monitors this network.',['o_ix', 'o_cert'],'fact')
    node_as('21395',3,0,'Content network','Orange CDN · AS21395','cache','Orange CDN uses AS21395 at TPIX. Its network advertises reachability to content destinations. The address block a user reaches and the particular appliance serving an object are separate choices.',['o_ix', 'o_cert', 361],'fact')
    node_as('prefix',0,1,'IPv4 address block','AS5617 · 83.0.0.0/11','holder','AS5617 originates 83.0.0.0/11. All 329 BGP paths for the exact prefix end in AS5617 in this snapshot. A router can still select a different path for a destination covered by a more specific route.\n\nCompare the route an AS announces with the entry a router installs in its forwarding table.',['transit_ris', 399],'observed')
    node_as('lookup',1,1,'Forwarding lookup','Routing table → FIB','border','The routing information base (RIB) holds candidate routes. After policy and reachability checks, a router installs selected routes in its forwarding information base (FIB). A packet lookup uses the most specific matching entry to select a next hop and any required labels.\n\nMemory for candidate routes and hardware space for forwarding entries can run out independently.',[305, 306, 352, 'o_mx'],'standard')
    node_as('ris',2,1,'BGP collectors','RIPE RIS · 23 collectors','noc','RIPE RIS collects routes from BGP peers. For 83.0.0.0/11, the last distinct AS before AS5617 is Open Transit in 208 paths, Arelion in 119 and i3D.net in two. These counts measure how often a path appears in the sample.\n\nA direct feed to a collector makes the i3D.net adjacency uncertain. Traffic volume requires a separate measurement.',['transit_ris', 'ris_peersAS5617', 'stat_asn-neighbours', 399, 305],'observed')
    node_as('atlas',3,1,'Packet path probe','Zielona Góra · RIPE Atlas','noc','Probe 7698 sends UDP packets with increasing TTLs towards K-root. Replies expose successive hops and their round-trip times. The probe tests the outward path from AS5617, while the nearby BGP collectors show how other networks can reach an Orange prefix. These two examples have different destinations.',[400, 353],'observed')
    hardware=[
        ('2020','20 line card slots','mx2020/topics/concept/mx2020-hardware-components.html'),
        ('2010','10 line card slots','mx2010/topics/concept/mx2010-description.html'),
        ('10003','3U routing platform','https://www.juniper.net/documentation/us/en/hardware/mx10003/'),
        ('960','16U modular chassis','mx960/topics/concept/mx960-description.html')]
    for model,spec,url in hardware:
        name='mx'+model
        ref('records_'+name,'Juniper Networks','MX'+model+' · platform details',url if url.startswith('https')else 'https://www.juniper.net/documentation/us/en/hardware/'+url,spec+'. Product limits are distinct from an installed configuration.')
    link('northstar','fleet','Path control','NorthStar computes paths for the MX routers to use when carrying traffic across the backbone.',['records_mx'],'records_northstar.records_fleet.admin.te-project')
    edge('records_northstar','records_pce','control','fact','PCEP','NorthStar supports PCEP to exchange tunnel state and path changes with routers.',['records_north','records_pcep'])
    edge('records_optics','fiber_warsaw','admin','fact','Corridor','At the Warsaw end, two 400G client signals share an 800G line channel towards Katowice.',['records_800'])
    edge('records_fleet','o_waw','admin','example','Compare','The MX family and the PTX in the Warsaw design perform core forwarding. The PTX example uses fixed high-speed ports where a modular MX can use a mix of line cards.',['records_mx','o_ptx'])
    edge('o_local','records_access','admin','fact','Product','Internet.access is a wholesale service. This line links the offer and its customer-facing presentation.',['records_access','o_wh'])
    node('cpop',6,0,'CDN peering','AS21395 · TPIX','cache','Peering with Orange CDN gives a network routes to content destinations in AS21395. The application still selects which cache responds. Compare the IPv4 and IPv6 announcements below.',['ix_members','o_cert',announced(21395)])
    edge('records_cpop','o_21395','admin','fact','AS21395','AS21395 identifies Orange CDN when its routers exchange routes at TPIX.',['ix_members','o_cert'])
    node('roles',7,0,'Open peering','RS vs bilateral','rs','TPIX open peering offers route servers and bilateral sessions on a shared exchange fabric. Participants can have separate policies for particular content providers. A visible prefix may also arrive by transit.',['ix_members','ix_tpix'])
    edge('records_roles','ix_lan','admin','fact','Fabric','The route server distributes reachability. Packets cross the exchange fabric directly between members.',['ix_tpix','ix_members'])
    link('cpop','roles','Peering','Orange CDN can exchange routes with other members at TPIX using a route server or a bilateral session.',['ix_members'],'records_cpop.records_roles.admin.listed')
    node('identities',4,1,'Routing domains','Six Orange ASNs','holder','An operator can run several autonomous systems with different routing policies. Four of the six networks monitored by Orange CERT originated prefixes visible in the sample. TPNET, MIX2, Orange CDN and Centertel each announce distinct address blocks.',['o_cert','stat_announced-prefixes',*[announced(k)for k in OBS['networks']]])
    edge('o_mgmt','records_identities','admin','fact','Six ASNs','Orange CERT monitors six autonomous systems. Each can set its own routing policy.',['o_cert'])
    node('rov',5,1,'Origin validation','98 Orange prefixes','rpki','All 98 visible prefixes had an authorised origin in the RPKI comparison. AS5617 originated 80, AS29535 originated 14, AS21395 originated three and AS12743 originated one. Each route matched the permitted origin and prefix length. A router applies its own policy to that result.',['ris_rpki','stat_announced-prefixes',*[announced(k)for k in OBS['networks']],329,330],'observed')
    link('identities','rov','Origins','Compare each announced prefix and origin ASN against the authorisations for the containing address block.',['o_cert','stat_announced-prefixes',*[announced(k)for k in OBS['networks']]],'records_identities.records_rov.admin.observed','observed')
    node('vrps',6,1,'Route authorisations','Routinator · five trust anchors','rpki','Routinator validates signed routing objects under the five regional registries’ trust anchors. It produces validated ROA payloads (VRPs). Each supplies an address block, an authorised origin AS and the longest prefix length that AS may announce.',['ris_rpki',*['vrp_'+a['ta']for a in OBS['archives']]],'observed')
    edge('records_vrps','records_rov','control','observed','Match VRPs','For a Valid result, a covering VRP must authorise both the origin AS and the prefix length. The test only checks the origin.',['ris_rpki',329,330,'vrp_ripencc'])
    node('window',7,1,'Path changes','83.0.0.0/11 · four snapshots','rr','AS5617 remained the origin of 83.0.0.0/11 in all four snapshots. Between the two final snapshots, paths via Open Transit rose from 207 to 208 and paths via Arelion from 118 to 119. A change in collector participation can affect totals even if the routing policy stays the same.',['ris_'+r['key'] for r in OBS['routes'] if r['prefix']==IPV4],'observed')
    edge('o_prefix','records_window','admin','observed','Path history','Compare the paths to the same prefix at four times. A route can change its intermediate ASes while retaining the same origin.',['ris_'+r['key'] for r in OBS['routes'] if r['prefix']==IPV4])
    s['edges'][-1].append(dict(id='o_prefix.records_window.admin.four-cuts'))
    routing_rows(s,node,edge)
    return s

def routing_rows(s,node,edge):
    # A single prefix is fixed within each measured announcement walk.
    def origin(k,x,asn,p):
        entry=OBS['networks'][str(asn)]
        n=len(paths(p))
        name={12743:'Centertel',5617:'TPNET',21395:'Orange CDN',29535:'MIX2'}[asn]
        specific=f'AS{asn} · {p}'
        note=(f'{name} announces {p} from AS{asn}. All {n} paths to this block have that origin. '
              f"Across its prefixes, AS{asn} has {entry['counts']['unique']} distinct neighbours in the sample. "
              'The arrows show which neighbours propagate this particular route.')
        src=[record_key(p),peers(asn),announced(asn),'stat_asn-neighbours']
        if asn==12743:
            src.append('records_12743')
            note+=' The route reaches TPNET through AS5617.'
        node(k,x,2,name+' · IPv4',specific,'tpnet',note,src,'observed')
    origin('cent',0,12743,CENT)
    origin('tp',1,5617,IPV4)
    origin('cdn',3,21395,POP4)
    origin('mix',5,29535,MIX4)
    for k,x,p,name in [('tp6',2,IPV6,'TPNET'),('cdn6',4,POP6,'Orange CDN'),('mix6',6,MIX6,'MIX2')]:
        row=STATES[p]
        n=row['origins'][0]
        node(k,x,2,name+' · IPv6',p,'tpnet',f'{name} announces {p} from AS{n}. All {len(paths(p))} IPv6 paths here have that origin. IPv4 and IPv6 have independent route sets, so the same network can reach different neighbours in each family.',[record_key(p),peers(n),'stat_bgp-state'],'observed')
    node('hetz',7,2,'Hetzner · IPv4',HETZ,'border',f'Hetzner originates {HETZ} in AS24940. One path via Arelion reads 1299 24940 24940 24940. Repeating the origin AS makes the path longer for BGP selection without adding physical hops.',[record_key(HETZ),'hosting_ris','hosting_peers'],'observed')
    for x,(k,asn,title) in enumerate([
        ('i3d',49544,'i3D.net'),('oti',5511,'Open Transit'),('arl',1299,'Arelion'),('swiss',3303,'Swisscom'),
        ('he',6939,'Hurricane Electric'),('inter',5405,'Inter.link'),('zayo',6461,'Zayo'),('dt',3320,'Telekom')]):
        interest=[p for p in (IPV4,IPV6,CENT,POP4,POP6,MIX4,MIX6,HETZ)if counted(p,asn)]
        rows='\n'.join(f'{p}    {counted(p,asn)} / {len(paths(p))}' for p in interest)
        note=f'{title} (AS{asn}) appears next to the origin for the prefixes below. Each fraction counts the paths through this neighbour out of all the paths to that prefix.\n\n'+rows
        if asn==49544:
            note+='\n\nThe AS5617 adjacency is uncertain because both paths come from direct collector feeds.'
        node(k,x,3,title,'AS'+str(asn)+('  ·  uncertain'if asn==49544 else '  ·  BGP neighbour'),'border',note,['ris_names','stat_asn-neighbours',*[record_key(p)for p in interest]],'observed')
    def rel(a,b,asn,p,extra=''):
        n=counted(p,asn)
        assert n
        origin=STATES[p]['origins'][0]
        text=(f'AS{origin} originates {p}. In {n} of {len(paths(p))} paths, AS{asn} appears immediately beside that origin. '
              'Repeated copies of the same ASN count as one network here.')
        if extra:text+=' '+extra
        edge('records_'+a,'records_'+b,'control','observed',f'{n} / {len(paths(p))}',text,[record_key(p),peers(origin)if origin in (5617,12743,21395,29535)else 'hosting_ris','stat_bgp-state'])
    rel('cent','tp',5617,CENT,'All rows agree with the registered import and export context for this customer-side origin.')
    rel('cdn','tp',5617,POP4)
    rel('cdn6','tp',5617,POP6)
    rel('tp','i3d',49544,IPV4,'This neighbour is flagged uncertain because the supporting left-side paths are direct RIS feeds.')
    for key,p in [('tp',IPV4),('tp6',IPV6)]:
        rel(key,'oti',5511,p)
        rel(key,'arl',1299,p)
    for key,p in [('cdn',POP4),('cdn6',POP6)]:
        rel(key,'he',6939,p)
        rel(key,'swiss',3303,p)
    for key,p in [('mix',MIX4),('mix6',MIX6)]:
        rel(key,'he',6939,p)
        rel(key,'zayo',6461,p)
        rel(key,'inter',5405,p)
        rel(key,'arl',1299,p)
        if counted(p,5511):rel(key,'oti',5511,p)
    rel('hetz','dt',3320,HETZ)
    rel('hetz','arl',1299,HETZ)
    s['edges'][-1].append(dict(id='update.hetzner.arelion',scope='AS-level propagation, confirmed by RRC01'))
    for a,b,n in [('o_12743','cent',12743),('o_21395','cdn',21395),('o_prefix','tp',5617),('o_opt','mix',29535),('hosting_nbg','hetz',24940)]:
        p={'tp':IPV4,'mix':MIX4,'cdn':POP4,'cent':CENT,'hetz':HETZ}[b]
        edge(a,'records_'+b,'admin','observed','AS'+str(n),f'AS{n} originates {p}. The adjacent BGP paths show how other networks learn to reach this block.',['ris_names',record_key(p)])
    # Keep a separate control edge for each extra NLRI, even at the same pair of ASes.
    for source,target,p,peer,ip in [('tp','arl',CENT,1299,'195.66.227.163'),('tp','oti',POP4,5511,'195.66.224.83'),('tp','arl',POP6,1299,'195.66.227.163')]:
        row=next(OBS['records'][i]for i in STATES[p]['records'] if OBS['records'][i][0]=='01-'+ip)
        path=' '.join(map(str,row[1]))
        assert row[1][0]==peer and row[1][1]==5617
        edge('records_'+source,'records_'+target,'control','observed','AS'+str(row[1][-1])+(' v6' if ':'in p else ' v4'),f'TPNET propagated {p} to AS{peer}. Read the recorded path {path} from right to left to follow the announcement from the origin to peer {ip}.',[record_key(p),'stat_bgp-state'])
    for label,seq,p,who in [
        ('AS12743 via TPNET','cent tp arl',CENT,'195.66.227.163'),
        ('Orange CDN via TPNET · IPv4','cdn tp oti',POP4,'195.66.224.83'),
        ('Orange CDN via TPNET · IPv6','cdn6 tp arl',POP6,'195.66.227.163')]:
        row=next(OBS['records'][i]for i in STATES[p]['records']if OBS['records'][i][0]=='01-'+who)
        route=['records_'+k for k in seq.split()]
        via=f"AS{row[1][-1]} "+('v6' if ':'in p else 'v4')
        s['routes'].append([label,' '.join(route),f"One exact prefix, {p}, on {DATE}. RRC01 peer {who} supplied {' '.join(map(str,row[1]))}. Follow announcement order from the origin. Repeated prepends do not introduce new networks.",{1:via}])
    for a,b,p,title in [('mix','inter',MIX4,'MIX2 to Inter.link'),('mix6','he',MIX6,'MIX2 to Hurricane Electric'),('tp6','oti',IPV6,'TPNET IPv6 via Open Transit'),('hetz','dt',HETZ,'Hetzner and AS3320')]:
        s['routes'].append([title,'records_'+a+' records_'+b,'Follow the announcement for '+p+' from the origin to its neighbouring AS. Repeated AS numbers lengthen the path without adding a network.'])

def probes():
    s=section('Traceroute & anycast DNS','Follow UDP probes to root nameservers and compare IPv4 and IPv6 paths')
    s['boxes']=[[0,0,6,3,'Paths from Zielona Góra   /   K-root, L-root and D-root','group'],
                [0,3,6,1,'Path comparison   /   Round-trip times, timeouts and MPLS labels','group']]
    def node(k,x,y,t,u,icon,d,r,e='observed'):s['nodes'].append(['probes_'+k,x,y,t,u,icon,e,d,r])
    def edge(a,b,k,t,d,r,e='observed'):s['edges'].append([a,b,k,e,t,d,r])
    def sample(probe,k,af=4):return next(r for r in OBS['traces']if r['probe']==probe and r['root']==k and r['af']==af)
    def anchor(k,x,y,probe):
        a=OBS['anchors'][str(probe)]
        note='IPv4' if a['is_ipv4_only'] else 'IPv4 and IPv6'
        node(k,x,y,a['city']+' probe',f"AS{a['as_v4']} · probe {probe}",'noc',f"RIPE Atlas probe {probe} sends {note} traceroutes to root nameservers from {a['city']}. Compare the number of hops and round-trip times with probes in other cities. The same anycast address can lead to different servers.\n\nAnchor {a['id']} · {a['fqdn']}",['ris_'+a['key'],'probes_builtin'],'fact')
    anchor('zg',0,0,7698)
    edge('transit_anchor','probes_zg','admin','Probe 7698','Same institutional vantage point. The expanded hop sequences retain per-probe times and missing responses.',['transit_probe','ris_anchor-4387'],'fact')
    places={
        'zg':(0,0),'1':(1,0),'2':(2,0),'3':(3,0),'k4':(4,0),'k5':(5,0),'k6':(5,1),
        '4':(3,1),'5':(2,1),'l6':(1,1),'l7':(0,1),'l8':(0,2),
        'd6':(2,2),'d7':(3,2),'d8':(4,2),'d9':(5,2)}
    sequences={'K':'zg 1 2 3 k4 k5 k6','L':'zg 1 2 3 4 5 l6 l7 l8','D':'zg 1 2 3 4 5 d6 d7 d8 d9'}
    seen=collections.defaultdict(list)
    segments=collections.defaultdict(list)
    for letter,seq in sequences.items():
        row=sample(7698,letter)
        ids=seq.split()
        assert len(row['hops'])+1==len(ids)
        for k,(a,b)in enumerate(zip(ids,ids[1:]),1):
            replies=row['hops'][k-1]['result']
            ips={r.get('from')for r in replies if r.get('from')}
            assert len(ips)==1
            rtts=[r['rtt']for r in replies if 'rtt'in r]
            seen[b].append((row,k,next(iter(ips)),rtts,len(replies)))
            segments[(a,b)].append((row,k))
        s['routes'].append([f'Zielona Góra to {letter}-root · every TTL',' '.join('probes_'+k for k in ids),f"{letter}-root responded at TTL {len(row['hops'])} with a median round-trip time of {row['rtt']} ms. Follow the replies as the probe increases the TTL by one at each step. Each reply comes from a separate UDP probe."])
    for k,values in seen.items():
        assert len({(i,ip) for _,i,ip,_,_ in values})==1
        rec,ttl,ip,_,_=values[0]
        title=(rec['root']+'-root  ·  TTL '+str(ttl))if ip==rec['dst']else 'TTL '+str(ttl)+'  ·  '+' / '.join(v['root']for v,*_ in values)
        details='\n'.join(f"{r['root']}-root    {r['utc'][11:19]} UTC    {len(times)}/{n} replies    {statistics.median(times):g} ms" for r,_,_,times,n in values)
        note=f'The {rec["root"]}-root anycast address replied at hop {ttl}. A different probe can reach another instance of the same service.' if ip==rec['dst'] else f'At hop {ttl}, {ip} returned an ICMP reply. Each round-trip time includes the path back to the probe in Zielona Góra.'
        node(k,*places[k],title,ip,'root' if ip==rec['dst']else 'border',f'{note}\n\nMedian round-trip time by target\n{details}',[trace_key(r)for r,*_ in values]+['probes_format','probes_anycast' if ip==rec['dst']else 'probes_icmp'])
    for (a,b),rows in segments.items():
        ttl=rows[0][1]
        letter=' / '.join(r['root']for r,_ in rows)
        edge('probes_'+a,'probes_'+b,'data','TTL '+str(ttl),f'The probe sent UDP packets towards {letter} with a TTL of {ttl}. Each line joins consecutive TTL values and shows the order of replies.',[trace_key(r)for r,_ in rows]+['probes_format'])
    edge('probes_k6','transit_kroot','admin','K-root','The original summary and the expanded six-hop record have the same probe, measurement, timestamp and destination address.',['transit_trace','ris_trace5001'])
    anchor('de',1,3,6332)
    anchor('us',3,3,7516)
    anchor('fra',5,3,7724)
    for src,id,probe in [('de','l8',6332),('us','d9',7516),('fra','k6',7724)]:
        k=id[0].upper()
        row=sample(probe,k)
        edge('probes_'+src,'probes_'+id,'data',str(row['rtt'])+' ms',f"Whole trace summary from probe {probe} at {row['utc']}. {k}-root replied at TTL {len(row['hops'])}. The median destination RTT is {row['rtt']} ms. The TTL in the target symbol belongs to the separate Orange trace. Open the full trace to compare responses.",[trace_key(row),'probes_anycast'])
    node('ttl',4,1,'How traceroute works','TTL · ICMP replies','assure','Each hop is a set of separate UDP probes with a TTL or Hop Limit. Routers can send Time Exceeded and the destination can send Port Unreachable. The destination RTT is the median of returned timings from the target address. A timeout does not establish a broken route.',['probes_format','probes_builtin',352,351],'standard')
    node('missing',1,2,'A-root · partial','7698  ·  no target reply','root','The probe received intermediate replies but none from the A-root address. The destination may be reachable even when a firewall or a router suppresses ICMP replies.',['ris_trace5009','probes_format'])
    edge('probes_zg','probes_missing','data','Partial','Separate A-root attempt from 7698. View the actual TTL sequence, including all unanswered probes.',['ris_trace5009'])
    node('all',0,3,'Path comparison','13 root services · 4 probes','assure','The four probes sent 49 IPv4 and 26 IPv6 traceroutes to the root services. The target address returned a timed reply in 32 of the 75 traces. A timeout means a probe went unanswered. A missing measurement means there is no trace to interpret.',['probes_builtin','probes_format','probes_hints',*sorted({trace_key(r)for r in OBS['traces']})])
    node('v6',2,3,'K-root · IPv6','2001:7fd::1','root','The Frankfurt anchor returned a target RTT of 11.48 ms over IPv6 in the selected window. The Nuremberg record has no target response. The Orange anchor is listed as IPv4-only.',['ris_trace6001','probes_hints','ris_anchor-4387'])
    for k,probe in [('fra',7724),('de',6332)]:
        r=sample(probe,'K',6)
        edge('probes_'+k,'probes_v6','data','IPv6' if r['rtt'] else 'Partial',f"Probe {probe} · {r['utc']}. IPv6 UDP trace to K-root. "+('Target reply recorded.'if r['rtt'] else 'No timed target reply was recorded.'),[trace_key(r),'probes_hints'])
    node('mpls',4,3,'ICMP extensions','Returned MPLS labels','core','A router can include its MPLS label stack in an ICMP reply. The bottom-of-stack bit identifies the last label, and each label has its own TTL. Two routers can use the same label value for different forwarding actions.',['probes_icmp','probes_format',*sorted({trace_key(r)for r in OBS['traces'] for h in r['hops'] for x in h.get('result',[]) if 'icmpext'in x})])
    for dst,title,refs in [('zg','Origin',['ris_anchor-4387','ris_trace5001']),('de','Origin',['ris_anchor-1215','ris_trace5008']),('us','Origin',['ris_anchor-4136','ris_trace5012']),('fra','Origin',['ris_anchor-4650','ris_trace6001']),('ttl','Fields',['probes_format']),('mpls','Labels',['probes_icmp','probes_format'])]:
        edge('probes_all','probes_'+dst,'admin',title,'Compare paths from this probe to the root services.' if dst not in ('ttl','mpls') else 'Use the ICMP reply fields to interpret the hop sequence.',refs,'fact'if dst in ('ttl','mpls')else 'observed')
    return s
