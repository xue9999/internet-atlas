from evidence import records,probes
import mobile_map
import networks
import services_map
import handoffs
import lab_map
from metro import add_metro
from core import orange
import json,pathlib
root=pathlib.Path(__file__).parent
# col, row, width, height, ink, lighter background
layout={
'dns':(0,0,8,4,'#7954a6','#f5f2fb'),
'fiber':(8,0,8,4,'#246386','#eef6fa'),
'transit':(16,0,6,4,'#3455a1','#f0f3fb'),
'access':(0,4,8,6,'#176698','#eef6fa'),
'orange':(8,4,8,6,'#c24c08','#fff5e8'),
'ix':(16,4,6,6,'#3e4fa4','#eff2ff'),
'subscriber':(0,10,8,4,'#176698','#eef6fa'),
'records':(8,10,8,4,'#3455a1','#f0f3fb'),
'probes':(16,10,6,4,'#3455a1','#f0f3fb'),
'mob':(0,14,8,10,'#156a7a','#eff8f9'),
'cloud':(8,14,8,5,'#08796d','#ebf8f4'),
'hosting':(16,14,6,7,'#24655f','#edf8f7'),
'web':(8,19,8,2,'#116f67','#edf8f7'),
'ops':(8,21,8,3,'#905631','#fcf5ee'),
'sat':(16,21,6,3,'#22608b','#eef6fa'),
'build':(0,24,8,4,'#365771','#f0f5f9'),
'lab':(8,24,8,2,'#176f58','#eaf7f0'),
'econ':(16,24,6,2,'#985024','#fff6eb')}
GENERATORS={'orange':orange,'records':records,'probes':probes,'subscriber':services_map.subscriber,'web':services_map.web}
dx,dy=354,240
def X(x):return int(240+dx*x+232*(x//8))
def Y(y):return int(266+dy*y+sum(y>=i for i in [4,10,14,19,21,24])*224+144*(y>=10))
W,H=X(21)+240,Y(27)+170
def sectionbox(x,y,w,h):return [X(x)-172,Y(y)-214,X(x+w-1)-X(x)+344,Y(y+h-1)-Y(y)+319]
def grid(compact=False):
    sections={};nodes={};obstacles=[]
    for name,(x,y,w,h,ink,bg) in layout.items():
        p=root/'data'/(name+'.json')
        if name not in GENERATORS and not p.exists():continue
        s=GENERATORS[name]() if name in GENERATORS else json.loads(p.read_text())
        if name=='mob':mobile_map.extend(s)
        if name=='hosting':handoffs.add(s)
        if name=='lab':lab_map.ipv4(s)
        if name=='build':add_metro(s,json.loads((root/'bom.json').read_text()))
        if compact:
            from consolidation import arrange
            arrange(name,s)
        if name=='transit':networks.add_transit(s)
        s.update(ink=ink,bg=bg,rect=sectionbox(x,y,w,h),num='%02d'%(list(layout).index(name)+1),key=name)
        sections[name]=s
        X0,Y0,W0,H0=s['rect']
        obstacles.append((X0+14,Y0+6,min(W0-28,2000),66))
        obstacles.append((X0+W0-174,Y0+8,160,50))
        for id,c,r,*_ in s['nodes']:
            assert id not in nodes and 0<=c<w and 0<=r<h,id
            nodes[id]=(X(x+c),Y(y+r))
        s['regions']=[]
        for c,r,a,b,t,k in s['boxes']:
            u,v=X(x+c)-165,Y(y+r)-120
            wi=X(x+c+a-1)-X(x+c)+330;he=Y(y+r+b-1)-Y(y+r)+210
            tw=min(wi-26,round(10.5*len(t)+30))
            if name=="build" and k=="as" and a==1:tw=126
            obstacles.append((u+10,v+4,tw+8,30))
            s['regions'].append([u,v,wi,he,t,k,tw])
    return sections,nodes,obstacles

def edges(sections):
    ee=[e for s in sections.values() for e in s['edges']]
    def E(pair,kind,ev,label,why,*refs):
        a,b=pair.split()
        ee.append([a,b,kind,ev,label,why,list(refs)])
    E('lab_setup lab_frr','admin','example','Install','In a disposable guest, prepare the namespace support and FRRouting tools described in the README.','lab_ip','lab_frr')
    E('lab_frr lab_reg','admin','example','Processes','Run a separate zebra and bgpd instance per router. Regional is the first of five.','lab_zebra','lab_frr')
    E('lab_failure lab_ix','admin','example','Peer link','The exercise toggles the west-facing link at the isolated exchange. Other links stay up.','lab_veth','lab_frr')
    E('lab_failure lab_verify','admin','example','Compare','Collect and compare the selected paths before the cut, after convergence and after restoration.','lab_frr')
    E('lab_verify lab_srv','admin','example','Test','Check the DNS answer and HTTP body from the client namespace in all three states.','lab_dns','lab_http')
    for e in ee[-5:]:
        e[3]='observed'
        e.append(dict(capture='ipv4',scope='Isolated IPv4 guest · verified procedure'))
    E('dns_validator o_rov','control','example','RPKI-RTR','Routinator sends validated prefix, maximum length and ASN tuples to the border router. Its BGP import policy uses them to check the route origin.',332,361,'dns_routinator')
    E('fiber_warsaw o_waw','physical','example','Client port','A transponder maps the Warsaw router’s 400GbE client interface onto the optical line towards Poznań.',33,'o_ptx')
    E('fiber_poznan o_poz','physical','example','Client port','At Poznań the line terminal converts the optical channel back into a 400GbE client signal for the router.',33,'o_ptx')
    E('access_nni o_wh','data','example','Wholesale','The regional ISP hands traffic to the wholesale router at an Ethernet interface. Internet.world supplies reachability beyond the ISP’s own network.',16,23,'access_inea')
    E('access_ce o_pe','data','example','VLAN 110','The Internet subinterface on VLAN 110 sends traffic into the global routing table. The VPN shares this trunk on VLAN 210 but uses its own routing table.',1,3,7)
    ee[-1].append(dict(id='hq.internet',scope='Public routing table'))
    E('access_ce o_pe','private','example','VLAN 210','The second tagged subinterface on the same trunk enters the enterprise VRF. Import the HQ route 10.78.0.0/24 and the branch route 10.77.0.0/24 according to tenant policy. Never export these to Internet peers.',1,316,'o_mx')
    ee[-1].append(dict(id='hq.vpn',scope='Enterprise VRF'))
    E('access_ce o_pe','physical','example','1G trunk','One illustrative 1000BASE-LX single-mode Ethernet pair carries the two tagged services. Link failure affects both VLANs. Verify port and optic compatibility and end-to-end frame size.',1,3,'o_lmic','o_mx')
    ee[-1].append(dict(id='hq.fibre'))
    E('access_branchce o_branch','private','example','VPN','The branch router hands off private traffic to the provider edge, which selects the tenant’s routing table.',1,6,7)
    E('access_metro o_bng','data','example','NNI','The aggregation switch delivers tagged Ethernet frames to the gateway that terminates the subscriber session.',32,118,119)
    E('access_bsa o_bsa','data','example','Bitstream','The access provider operates the fibre and electronics. The retail operator takes over at the bitstream handoff.',29,117)
    E('o_oti transit_oti','data','fact','AS5511','Open Transit (AS5511) provides international reach for TPNET. The border uses eBGP to exchange routes between the two networks.',16,17,'transit_ris')
    E('o_arl transit_arl','data','fact','AS1299','Arelion (AS1299) carries transit traffic for TPNET. The border router chooses between this path and other routes to the destination.',16,17,'transit_ris')
    E('o_mup transit_arl','data','fact','Transit','Arelion supplies Internet.optimum with routes beyond its exchange peers.',16,21)
    E('o_mup transit_oti','data','fact','Transit','Open Transit supplies Internet.optimum with routes beyond its exchange peers.',16,21)
    E('o_pni ix_pni','data','example','PNI','A private cross-connect carries traffic directly between TPNET and a peer. Bilateral BGP policy determines the eligible destinations.',17,65,'ix_netpeer')
    E('o_net ix_tpnet','data','fact','TPNET','Dedicated TPNET service reach on a separate logical handoff.',16,18,'ix_tpix')
    E('o_opt ix_mix','data','fact','MIX2','Internet.optimum participates at TPIX. These are service and interface views of AS29535.',16,'ix_members')
    E('o_21395 ix_cpop','admin','fact','CPoP','AS21395 is the routing identity of the Orange content platform at TPIX.', 'ix_members','o_cert')
    E('o_33900 ix_mpls','admin','fact','Identity','AS33900 uses 195.149.235.253 on the TPIX exchange LAN.', 'ix_members','o_cert')
    E('records_edge ix_cpop','data','example','Content','The local edge router sends a request for a content prefix to the Orange content platform at TPIX.','records_access','ix_members')
    E('o_agg records_edge','data','example','Media VLAN','A dedicated VLAN carries requests between the metro aggregation router and the subnet serving cached media.',161,162,'o_wh')
    E('records_edge o_ocache','data','example','Cache hit','On a cache hit the local appliance sends the media stream back through the cache router. A later cache fill uses a separate transfer.',161,162,'o_wh')
    E('o_cloud cloud_partner','private','example','Partner VLAN','A partner VLAN in Warsaw carries only the private routes approved for this cloud attachment.',13,'cloud_providers','cloud_inter')
    E('ix_ggl cloud_public','data','example','Google','A bilateral peering session supplies the route to a public Google service. The exchange switches the request to Google’s edge.','ix_members','cloud_front',208)
    E('ix_mx hosting_waw','data','fact','IX port','Hetzner connects AS24940 to TPIX in Warsaw. Its peering port exchanges Ethernet frames with other participants.','hosting_tpix','hosting_peers')
    E('ix_cf hosting_cf','data','example','Edge','When routing selects the Warsaw edge, the exchange switches the request to Cloudflare for cache lookup.','hosting_cfmap','hosting_tpix')
    E('transit_arl hosting_nbg','data','example','Transit','Arelion forwards packets for a Hetzner prefix into AS24940. Internal routing then directs traffic towards the server.','hosting_peers','hosting_ris',297)
    E('records_arl o_arl','control','example','eBGP','In this example, Arelion advertises 213.239.192.0/18 to TPNET over eBGP. The AS5617 border applies its import policy before sharing the route internally.',17,'hosting_ris',305)
    ee[-1].append(dict(id='update.arelion.orange'))
    E('transit_oti transit_dt','data','example','AS3320','In this path Open Transit hands traffic to Deutsche Telekom, which provides the onward route towards Hetzner.',73,'transit_ris')
    E('transit_dt hosting_nbg','data','example','AS24940','Telekom forwards packets into AS24940, where Hetzner’s backbone carries them towards the hosting site.','hosting_ris','hosting_peers')
    E('sat_waw hosting_wa1','admin','fact','Presence','Equinix WA1 in Warsaw provides space and cross-connects for the terrestrial side of satellite access.', 'sat_as','sat_wa1')
    E('mob_eps_ip o_mobile','data','example','SGi side','LTE and EPC-based NSA reach this example Internet gateway after the packet gateway.',133,36)
    E('mob_sa_ip o_mobile','data','example','N6 side','Standalone 5G data-network routing example beyond the PDU session anchor UPF.',36,128)
    E('mob_apn o_apn','private','example','APN','Example private enterprise mobile attachment to a managed WAN.','mob_private',133,316)
    E('o_sec ops_soc','admin','fact','SOC','The security operations team investigates flow anomalies and coordinates DDoS mitigation.',14,15)
    E('o_hubdc fiber_wdh','admin','fact','Same site','The Warsaw Data Hub in Łazy houses both the colocation racks and their network connections.',11)
    E('ops_wdh o_hubdc','admin','fact','Same site','The power, cooling and colocation infrastructure of the same building in Łazy.',11)
    E('o_atlas transit_anchor','admin','observed','Same probe','The Zielona Góra probe in AS5617 sends a traceroute to the K-root anycast service.', 'transit_probe','transit_trace')
    E('transit_kroot dns_kroot','admin','observed','K-root','K-root uses anycast. Routers select a path to one of the instances sharing its service address.', 'transit_trace','dns_host')
    return ee
