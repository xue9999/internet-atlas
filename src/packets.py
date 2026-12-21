"""Keep illustrative assignments separate from their independently cited mechanisms."""

RFC={
    3032:('MPLS label stack encoding','Each label stack entry is four octets, between the link header and the payload.'),
    5462:('MPLS traffic class','The three bits previously called EXP form the traffic class field.'),
    2544:('Benchmarking network interconnect devices','The Ethernet calculation in Appendix B includes preamble and frame gap.'),
    5180:('IPv6 benchmarking','Ethernet frame sizes, test topology and traffic characteristics for IPv6 measurements.'),
    6815:('Benchmarking and live networks','Conduct forwarding benchmarks in an isolated test environment.'),
    8314:('Cleartext email submission and access','Section 3.2 describes implicit TLS for IMAP on TCP port 993.'),
    7766:('DNS over TCP','Resolvers and authoritative servers support DNS messages over TCP.'),
    5308:('IPv6 in IS-IS','IPv6 reachability and interface address TLVs support integrated IS-IS.'),
    6888:('Carrier-grade NAT','Address sharing, port allocation, logging and resource limits for carrier NAT.'),
    8201:('IPv6 path MTU discovery','A valid Packet Too Big message can reduce a source’s estimate of the path MTU.'),
    1661:('Point-to-Point Protocol','PPP link configuration, optional authentication and network control protocols.'),
    5072:('IPv6 over PPP','IPv6CP uses PPP protocol 0x8057. IPv6 datagrams use 0x0057.'),
    2866:('RADIUS accounting','Accounting-Request and Accounting-Response are separate from access authentication.'),
    9114:('HTTP/3','HTTP transactions can use independent QUIC streams.'),
    6877:('464XLAT','A customer-side stateless translator and a provider-side stateful translator enable IPv4 service over IPv6.'),
    6147:('DNS64','Use of IPv4 address records to synthesise IPv6 answers for compatible translation.'),
}
JUNOS={
    'mxports':('MX204 port combinations','interfaces-ethernet/topics/topic-map/port-speed-mx-routers','PIC-level 4 × 100G mode on PIC 0 requires zero active ports on PIC 1.'),
    'mxvrp':('Junos origin validation','cli-reference/topics/ref/statement/validation-edit-routing-options','Validation sessions are grouped under routing options. A working cache session does not determine route preference.'),
    'mxecmp':('Junos per-flow load balancing','sampling-forwarding-monitoring/topics/concept/policy-configuring-per-flow-load-balancing','Forwarding table export policy and flow selection determine whether installed equal-cost paths share traffic.')
}
MOBILE={
    'gtpc':('29.274','18.08','GTPv2-C','Initial GTPv2 control messages use UDP destination port 2123.'),
    'sbi':('29.500','18.09','Service-based architecture','Service requests and responses use HTTP/2 streams. Service discovery and indirect communication can change the underlying path.'),
    'ngsig':('38.412','18.00','NG signalling transport','NG control signalling uses SCTP over IP.'),
    'nguser':('38.415','18.02','PDU session user plane','The QoS flow identifier in PDU session information associates packets with the relevant QoS flow.')
}

def prepare(sections):
    for num,(title,note) in RFC.items():
        sections['build']['sources']['details_'+str(num)]=['RFC Editor',f'RFC {num} · '+title,
            f'https://www.rfc-editor.org/rfc/rfc{num}.html',note]
    for key,(title,path,note) in JUNOS.items():
        sections['build']['sources'][key]=['Juniper Networks',title,'https://www.juniper.net/documentation/us/en/software/junos/'+path+'.html',note]
    for key,(num,ver,title,note) in MOBILE.items():
        full='1'+num.replace('.','')
        url=f'https://www.etsi.org/deliver/etsi_ts/{full[:4]}00_{full[:4]}99/{full}/{ver}.00_60/ts_{full}v{ver.replace(".","")}00p.pdf'
        sections['mob']['sources'][key]=['3GPP / ETSI',f'TS {num} · '+title,url,note]
    for n in sections['build']['nodes']:
        ids={'build_load':['details_2544','details_5180','details_6815','metro_payload'],
            'build_kit':['mxports'],'build_origin':['mxvrp'],'build_igp':['mxecmp','details_5308'],
            'build_test':['metro_tcp','metro_payload','details_6815'],'build_fail':['metro_tcp','metro_netem']}
        n[8]+=ids.get(n[0],[])
        if n[0]=='build_load':
            n[7]+='\n\nThe kit assigns 15 Gb/s per client and server pair in each direction. Projecting the eight demands onto the sampled TCP wires in all 25 guest states gives 700 directional link estimates, including zero loads. The largest is 60 Gb/s. The model leaves 40 Gb/s of headroom on a 100G port before overhead and bursts.'
        if n[0]=='build_kit':
            n[7]+='\n\nThe six Junos candidate files use PIC 0 at four times 100G and disable PIC 1. The files leave BGP inactive pending an isolated bench review. No Junos commit or physical equipment test has been performed.'

def enrich(nodes,edges,lib,refs):
    def cite(item,ids):
        citations=list(dict.fromkeys(refs[k] for k in ids))
        item['r']=list(dict.fromkeys(item['r']+citations))
        return citations
    def support(item,evidence,text,ids=(),scope=None):
        if scope:item['scope']=scope
        item['basisEvidence']=evidence
        item['basisRefs']=cite(item,ids) if ids else item['r'][:1]
        item['basis']=text

    # These devices describe generic behaviour or product features. Keep the
    # actual operator, site assignments and wiring qualified independently.
    for name in ('access_gpon access_s33 access_rpd access_vcmts access_dsl access_nano access_wave access_sw '
                 'access_home access_ap access_lan access_dist access_ce access_kea access_wc access_router '
                 'access_split access_fx access_backup access_manager access_fw '
                 'dns_validator dns_rov dns_certbot ix_bird ix_lc ix_optic mob_ru').split():
        n=nodes[name]
        n['e']='fact'
        n['scope']='Documented product capability'
        n['basis']='The selected deployment and its connections are illustrative. The product reference does not identify a live installation at the named operator.'
    nodes['o_rov'].update(scope='Orange customer sessions and the wider rollout',
        basis='Orange planned origin validation for AS5617, AS29535 and AS21395. A later guide reported activation on customer sessions in December 2022. The current policy for each peering and customer session is unknown.')
    n=nodes['dns_stub']
    n['e']='standard'
    n['scope']='DNS resolver behaviour'
    n['basis']='The selected subscriber and provider pairing is illustrative.'
    for k in 'o_waw o_poz o_krk o_ktw'.split():
        support(nodes[k],'fact','Juniper documents Express 4 and Junos OS Evolved on the PTX10001-36MR. The city assignment and selected ports remain illustrative.',['o_ptx'],'Platform specification')
    for k in 'o_rra o_rrb'.split():
        support(nodes[k],'standard','A route reflector may advertise selected iBGP routes to clients. The city and reflector design are proposals.',[308],'Reflection rule')
    for k in 'o_branch o_hub o_pe'.split():
        support(nodes[k],'standard','A PE can use tenant VRFs and route targets to control route import and export. The exact policy and placement are illustrative.',[316],'Tenant routing')
    for k in 'access_p access_border'.split():
        support(nodes[k],'fact','The MX204 offers four rate-selectable high-speed ports. The choice of site, optic and usage belongs to this scenario.',['build_router'],'Platform specification')
    for k in 'ops_tor ops_inventory ops_metrics ops_alert ops_change ops_oss ops_invoice ops_lr4 hosting_sql hosting_reader cloud_lb'.split():
        n=nodes[k]
        source=lib[n['r'][0]]
        support(n,'standard' if source['title'].startswith(('RFC ','TS ','TMF')) else 'fact',source['note'],scope='Scope of the cited reference')
    for k,ev,ids,body in [
            ('o_dhcp','standard',[342],'DHCPv6 IA_PD and IA_PREFIX carry the delegated prefix and its lifetimes. Kea is a possible server implementation.'),
            ('o_aaa','standard',[346,'details_2866'],'RADIUS access and accounting have separate exchanges. The server software and placement in this example are engineering choices.'),
            ('o_l2','standard',['o_l2'],'Ethernet pseudowires can transport customer Ethernet frames over MPLS. An E-Line offering alone does not identify a specific underlying tunnel.'),
            ('o_bng2','fact',['o_br'],'Juniper describes subscriber recovery alternatives. The second BNG in this drawing is illustrative.'),
            ('access_branchce','fact',['access_sla'],'FortiOS measures latency, jitter and loss for SD-WAN performance decisions. The specific branch appliance is an example.'),
            ('ops_order','fact',['ops_622'],'TM Forum defines the product ordering interface. Orange’s internal order system remains unspecified.'),
            ('hosting_tv','standard',[389],'Adaptive delivery can change media representations as conditions vary. The illustrated playback session is hypothetical.'),
            ('o_wh','fact',[16,'o_mx'],'Orange publishes the upstreams for Internet.world. Juniper documents the MX304. The proposed port assignment is illustrative.'),
            ('o_pni','fact',[17],'Orange offers direct private peering under its published conditions. No specific bilateral cross-connect is established here.'),
            ('o_bng','standard',[345,346,'details_1661'],'PPPoE, PPP and RADIUS provide the access and authentication mechanisms illustrated here. A live subscriber profile is outside the public record.'),
            ('o_mobile','standard',[128,133],'EPC and 5GC have distinct user-plane exits through SGi and N6. Their internal physical aggregation is an example.'),
            ('o_apn','standard',[128,133],'An APN or DNN selects packet-network service context. The PE and enterprise VRF assignment is illustrative.'),
            ('o_ocache','fact',[161,162],'Netflix offers embedded appliances for participating networks. The illustrated installation is unconfirmed.'),
            ('hosting_nginx','fact',['hosting_ng','hosting_gun'],'NGINX supports reverse proxying and Gunicorn documents a Unix socket upstream. The AX102 installation is illustrative.'),
            ('hosting_app','fact',['hosting_gun','hosting_wsgi'],'Gunicorn documents a Python WSGI server behind NGINX. The selected application and host are illustrative.'),
            ('hosting_mta','standard',[382],'SMTP transport uses the destination MX choice and a separate relay session. This example does not identify a particular delivered message.'),
            ('web_browser','standard',[360,375],'Address selection and HTTP semantics are independently specified. This particular request uses an illustrative name and addresses.'),
            ('web_root','standard',[367,368],'An authoritative referral can direct a resolver to a child. This isolated namespace has its own root.'),
            ('web_tld','standard',[367,368],'The parent supplies a delegation. The child zone remains authoritative for its own data.'),
            ('web_auth','standard',[367,368],'Authoritative records include data and a cache lifetime. The selected name and TTL are illustrative.'),
            ('web_ca','standard',[380],'The client validates an issuer path against an independently provisioned trust anchor. The illustrated exercise CA is private.'),
            ('mob_apn','standard',[133,316],'The EPC gateway reaches the selected network across SGi. A VRF can keep private enterprise addresses separate.'),
            ('mob_dn','standard',[128,133],'Enterprise data networks can be reached from a packet core. The tenant addresses and attachment are examples.'),
            ('access_metro','standard',[118],'Ethernet aggregation can map subscriber traffic to service VLANs. The actual VLAN values and BNG assignments are illustrative.'),
            ('access_drop','standard',['access_drop'],'G.657 defines bend-insensitive single-mode fibre. The drop, length and route are design choices.'),
            ('access_feeder','standard',['access_xdb'],'XGS-PON class N1 specifies 14 to 29 dB of path attenuation. Individual fibre, connector and splice losses require measurement.'),
            ('fiber_span','standard',[146],'G.652 specifies single-mode fibre. The route length and assumed attenuation in this example are design inputs.')]:
        support(nodes[k],ev,body,ids,'What is supported')
    for k in 'metro_a metro_b metro_c metro_d metro_x metro_y metro_hosta metro_hostb metro_hostc metro_hostd'.split():
        n=nodes[k]
        support(n,'observed','The matching IPv6 namespace participated in the recorded traffic matrix. The assigned hardware, optics and link rates have no field result.',['metro_netns','metro_tcp'],'Guest results · results/ipv6.txt')
        n['capture']='ipv6'
    for k in 'build_igp build_ibgp build_policy build_origin build_dns build_fail build_test'.split():
        n=nodes[k]
        support(n,'observed',{'build_igp':'Four level-2 adjacencies and equal-cost internal routes were checked on the Linux routers.',
            'build_ibgp':'The guest established its two loopback iBGP sessions and checked the selected next hops.',
            'build_policy':'The guest checked selected IPv6 AS paths and the forward and return packet paths. It did not inject a live invalid announcement.',
            'build_origin':'All six RTR clients retained four distinct VRPs during sequential cache outages. The invalid cases are offline fixtures.',
            'build_dns':'Both clients verified DNSSEC and reached both HTTPS backends over IPv6, including after each restoration.',
            'build_test':'100 client and server checks passed. The two directions were captured separately.',
            'build_fail':'The guest reproduced the data-plane loss of each span and both transit nodes individually. Equipment power and production load remain untested.'}[k],
            ['metro_frr','metro_igp'] if k in ('build_igp','build_ibgp','build_policy') else ['metro_rtr'] if k=='build_origin' else ['metro_tcp','metro_netem'],'Guest results · results/ipv6.txt')
        n['capture']='ipv6'

    # Keys describe semantic labels. Where two links share a label, narrow it
    # further by section, endpoint or stable ID. A template describes a layer,
    # never evidence that a particular operator has deployed the full stack.
    def layer(e,envelope,left,right,limit,*ids):
        if 'headers' in e:raise ValueError(('two encapsulations',e['id']))
        e['headers']=[envelope,left or nodes[e['a']]['t'],right or nodes[e['b']]['t'],limit]
        if ids:
            cited=cite(e,ids)
            if e['e']=='example' and 'basisEvidence' not in e:
                e['basisEvidence']='standard'
                e['basisRefs']=cited
                if not e.get('basis'):e['basis']='The cited protocol applies to this example. The chosen endpoints and service settings remain illustrative.'
    def rfc(num):return 'details_'+str(num)
    for e in edges:
        a,b,t=e['a'],e['b'],e['t']
        g=nodes[a]['g']
        def wire(envelope,note,*ids,left='',right=''):
            layer(e,envelope,left,right,note,*ids)
        if e['id']=='hq.internet':
            wire('Ethernet · 802.1Q 110 · IP','VLAN 110 selects the public service. The PE replaces the Ethernet header on the next routed link.',103,118,left='CE Internet subinterface',right='PE global table')
        elif e['id']=='hq.vpn':
            wire('Ethernet · 802.1Q 210 · tenant IP','The CE supplies an IP packet. VPN and transport labels are added on the provider side when needed.',118,316,left='CE VPN subinterface',right='PE tenant VRF')
        elif e['id']=='hq.fibre':
            wire('1000BASE-LX · single-mode fibre','Both logical services share the same port and physical failure domain.',103,left='CE optical port',right='PE optical port')
        elif t in ('PPPoE / PPP','PPPoE'):
            wire('Ethernet · PPPoE · PPP','Discovery uses 0x8863. Sessions use 0x8864 and a session identifier. PPP establishes the link, then IPv6CP negotiates interface identifiers. IPv6 uses 0x0057.',345,rfc(1661),rfc(5072))
        elif t in ('GPON','GEM → VLAN') and g=='access':
            wire('GPON · GEM · Ethernet','The ONU and OLT map Ethernet service flows to GEM ports. Upstream transmission uses scheduled grants. A passive splitter has no IP lookup.',112,113)
        elif a in ('access_ont','access_drop','access_split','access_feeder') and b in ('access_drop','access_split','access_feeder','access_olt'):
            wire('XGS-PON · XGEM · Ethernet','The ONT and OLT terminate the PON. Between them the optical plant carries the signal. Passive fibre and splitters preserve the encapsulation.',114)
        elif (a,b) in [('access_olt','access_metro'),('access_metro','o_bng')]:
            wire('Ethernet · service VLAN(s) · PPPoE · PPP · IPv6','Example for the subscriber walk. A provider tag may enclose a customer tag. The BNG terminates PPPoE and PPP. Allow for tags and the eight octets of session and PPP overhead.',118,345,rfc(5072))
        elif t=='10GBASE-T':
            wire('Ethernet · IPv6 · TCP · TLS · HTTP/2','In the IPv6 web example the LAN uses the router’s MAC as the next hop. The LAN Ethernet header ends at the home router.',103,343,351,378)
        elif t=='DHCPv6-PD':
            wire('IPv6 · UDP 546 / 547 · DHCPv6','IA_PD carries prefix delegation. IA_PREFIX gives the delegated prefix and lifetimes. Router advertisements supply the LAN default router separately.',342,343)
        elif t=='DHCPv6':
            wire('IPv6 · UDP · Relay-forward / Relay-reply','The relay encapsulates the client message. The server selects a pool using link and subscriber context. The return relay message goes back to the BNG.',342)
        elif t=='RA / ND':
            wire('IPv6 · ICMPv6 · RS / RA / NS / NA','A prefix option can enable SLAAC. The router lifetime concerns the default route. Neighbour Discovery uses a hop limit of 255 on this link.',343,344)
        elif t in ('ICMPv6','Adjust size','MTU budget'):
            wire('ICMPv6 · Packet Too Big · type 2','The router reports the limiting MTU with part of the invoking packet. The sender checks the report before reducing the packet size. IPv6 routers do not fragment transit packets.',351,353,rfc(8201))
        elif t=='RADIUS':
            wire('IP · UDP 1812 · RADIUS','Access-Request and the response carry subscriber attributes. The NAS enforces the returned service policy. The access server sees a separate exchange from PPP.',346,left='AAA server',right='BNG / NAS')
        elif t=='Accounting':
            wire('IP · UDP 1813 · RADIUS accounting','Start, interim and stop records can be correlated with a session ID. This is separate from authentication.',rfc(2866))
        elif t in ('IP-in-IP','DS-Lite') and (a=='sub_b4' or b=='sub_aftr'):
            wire('Outer IPv6 · next header 4 · inner IPv4','The B4 encapsulates outbound IPv4. The AFTR decapsulates and translates it. The basic outer header adds 40 octets. On return the AFTR uses the mapping and the B4 endpoint.',348,351)
        elif t in ('NAPT44','AFTR egress'):
            wire('Public IPv4 · transport','A stateful mapping identifies the subscriber and internal tuple for replies. Protocol, address, external port and time matter when addresses are shared.',340,348 if t=='AFTR egress' else 350)
        elif t=='XLAT':
            wire('IPv4 at host · IPv6 on access · IPv4 at server','A CLAT performs stateless translation. A PLAT performs stateful NAT64. This path changes the IP header at both boundaries.',rfc(6877),349)
        elif t=='DNS64':
            wire('DNS · AAAA query · synthesised AAAA answer','When eligible, combine the translation prefix with an IPv4 address. A separate translator forwards the later data flow.',rfc(6147),349)
        elif t=='IP/MPLS':
            wire('Link layer · optional MPLS stack · IP','A labelled hop can push, swap or pop. Each entry uses 20 label bits, 3 traffic-class bits, one bottom-of-stack bit and an 8-bit TTL. Link-specific label values are unknown.',314,rfc(3032),rfc(5462))
        elif t=='L3VPN' and 'o_vpn' in (a,b):
            wire('Transport label(s) · VPN label · tenant IP','A typical provider core carries the VPN label below transport labels. The egress PE resolves the VPN forwarding context. Route distinguishers and route targets belong to BGP.',316,rfc(3032))
        elif t=='L3VPN' or t=='VRF':
            wire('Tenant IP · VRF lookup','Attachment policy selects the tenant context. The actual ingress encapsulation depends on the circuit. No MPLS support is required at the customer device.',316)
        elif t in ('IPoE','Relay') and g in ('subscriber','access'):
            wire('Ethernet · IP · DHCP when provisioning','IP traffic runs directly on the access Ethernet service. A trusted DHCPv4 relay may insert access-circuit information. Subscriber authentication is a separate choice.',118,341)
        elif t=='iBGP' or t.startswith('iBGP '):
            wire('IP · TCP 179 · iBGP UPDATE','Read the advertisement in the selected direction. iBGP normally preserves the AS path. Next-hop handling and reflection depend on policy. Traffic follows installed routes.',305,308)
        elif t in ('Advertise','Re-export','Second RS') and g=='ix':
            wire('Exchange LAN · IP · TCP 179 · BGP','The route server distributes eligible paths. It normally preserves NEXT_HOP and omits its own ASN from AS_PATH. Member traffic can cross the fabric directly.',305,320)
        elif t in ('eBGP','IX eBGP','eBGP feed') or t.startswith('eBGP '):
            wire('IP · TCP 179 · eBGP','BGP uses a separate TCP session for each neighbour. The UPDATE carries reachability and path attributes. Packet forwarding uses the selected next hop.',305)
        elif g=='ix' and t in ('Open','Bilateral','MIX2','Same LAN') and e['k']=='data':
            wire('Exchange Ethernet · peer MAC · IP','On this LAN, ARP or IPv6 Neighbour Discovery resolves the next hop. Layer 2 switching does not decrement the IP hop limit. Membership alone cannot establish a bilateral session.',103,343,320)
        elif t in ('ROV','Import'):
            wire('Local control-plane decision','Import policy evaluates route attributes before selection. Origin validation compares prefix, authorised length and origin. It cannot verify every other AS in the path.',305,330)
        elif t in ('RTR','RPKI-RTR')or t.startswith('RTR '):
            wire('TCP · RPKI-to-Router PDUs','The cache supplies validated prefix, maximum length and ASN tuples. The router evaluates announcements locally.'+(' The guest selects TCP 3323.' if g=='build' else ''),332)
        elif t.startswith('IS-IS '):
            wire('Ethernet · LLC · IS-IS','Link-state control runs directly on the data link. IPv6 reachability is carried in TLVs. The guest uses level 2, point-to-point circuits and metric 10.',313,rfc(5308))
        elif t in ('S1-U','S5-U','S2b-U','X2-U','F1-U'):
            wire('Outer IP · UDP · GTP-U · user-plane PDU','GTP-U uses destination port 2152 for G-PDUs. The receiving endpoint uses the TEID for this tunnel. The carried unit depends on the interface. In a split RAN it can be a radio-protocol PDU.',131,127 if t=='F1-U' else 133)
        elif t in ('N3','N3 direct','N3 local','New N3','N9','N9 roaming'):
            wire('Outer IP · UDP 2152 · GTP-U · session PDU','The receiving endpoint interprets a tunnel-local TEID. The PDU Session Container can carry a QFI. A tunnel ends at each intervening UPF and the outgoing leg has its own identifiers.',131,'nguser',128)
        elif t in ('N6','N6 side','N6 lab','N6 private','N6 local','N6 home','SGi','SGi side'):
            wire('IP session · data-network handoff','For the IP session shown, the mobile user tunnel terminates at the gateway. The data network selects its own routing, filtering and optional translation policy.',133 if t.startswith('SGi')else 128)
        elif t in ('Sxa','Sxb','N4','N4 visited','N4 home','N4 rules','PFCP report'):
            wire('IP · UDP · PFCP','Requests go to port 8805. PFCP sessions use SEIDs. Detection, forwarding, QoS and usage rules control the separate GTP-U path. A SEID differs from a user-plane TEID.',130)
        elif t in ('S11','S5-C','S2b-C'):
            wire('IP · UDP · GTPv2-C','Initial messages use destination port 2123. Session control exchanges bearer and tunnel information. Payload packets use a separate user tunnel.','gtpc',133)
        elif t in ('N2','Path switch'):
            wire('IP · SCTP · NGAP','The signalling association carries UE and non-UE procedures. A path switch changes user-plane reachability through a separate control exchange.',127,'ngsig',129)
        elif t in ('N1 · NAS','EPS NAS'):
            wire('NAS · logical UE to core exchange','Radio signalling carries NAS between the device and RAN. Separate signalling relays the NAS message toward the mobility function.',129 if t.startswith('N1')else 133)
        elif t in ('S6a','Gx','Rx','SWm','SWx'):
            wire('Diameter · application commands · AVPs','The interface selects the application and its command set. Subscriber, authentication or policy state is distinct from the user-data path.',133 if t=='S6a' else 'mob_policy' if t in ('Gx','Rx')else 'mob_wifi')
        elif t in ('N22','N11','N11 local','N12','N13','N8','N35','N7','N10','Nchf','Nnrf','SBI','SBI out','SBI in','N16'):
            wire('5G service operation · HTTP/2 request or response','A logical reference point describes two roles. A service communication proxy or roaming security gateway can mediate the underlying connections. The operation has no subscriber payload tunnel.','sbi',128)
        elif t in ('RRC','Target RRC','NR setup','RRC config','LTE RRC','LTE leg','NR leg','LTE-Uu','NR-Uu','NR-Uu · FWA'):
            wire('Radio bearer · RLC · MAC · physical channel','RRC configures the radio bearers. User data and signalling have different bearers. In dual connectivity the radio leg alone does not determine the PDCP termination or the core endpoint.',132 if t.startswith('LTE')else 126,'mob_mr')
        elif t in ('PDCP side','QoS profile','Mapping'):
            wire('QoS flow · SDAP · data radio bearer','Within a PDU session the QFI identifies a flow. The configured mapping to a radio bearer can change without changing the user IP address.','nguser',128)
        elif t in ('Root NS','Child NS','Referral','DNS','A / AAAA','AFTR AAAA','Local DNS','Alternate NS'):
            wire('Classic DNS · UDP or TCP 53','Match query name, class, type and transaction. A referral identifies the next authority. Truncation can trigger a TCP retry. The later application connection is independent.',367,368,rfc(7766))
        elif t=='DoH / DoT':
            wire('DNS over HTTPS or DNS over TLS','DoH carries DNS messages in HTTP. DoT normally uses TCP 853. These transports cover the selected resolver connection.',371,372)
        elif t in ('Host stack','OS lookup','Lookup'):
            wire('Local resolver or application interface','This step crosses a software boundary. An OS cache, library or browser can satisfy it locally. A network query is a separate step.',369)
        elif t=='Select' and g=='web':
            wire('Destination candidates · IPv4 and IPv6','Address selection and staggered connection attempts choose a usable path. A DNS response alone cannot establish which family wins.',360)
        elif t in ('TCP 443','Connect') and g in ('web','cloud'):
            wire('IP · TCP · SYN / SYN-ACK / ACK','The client uses an ephemeral source port and service port 443. The socket pair identifies this connection. The server replies with the port roles reversed.',354)
        elif t in ('TLS over TCP','TLS 1.3','HTTPS','Edge miss','Shield miss','FRA PNI'):
            wire('IP · TCP · TLS · HTTP','For the web journey, an edge proxy terminates the client connection. A cache miss can use separate upstream connections. Keys, port numbers, request headers and HTTP versions can differ on each leg.',354,358,375)
        elif t in ('ALPN h2','HTTP/2 API'):
            wire('TLS · ALPN h2 · HTTP/2 frames','The TLS handshake selects h2. HTTP/2 identifies streams inside one TCP connection. An operating-system socket does not correspond one-to-one with a request.',358,378)
        elif t in ('QUIC 443','ALPN h3','HTTP/3','HTTP/3 API','Alternative') and g=='web':
            wire('IP · UDP · QUIC · HTTP/3','In this alternate example QUIC uses UDP 443 and integrates TLS 1.3. ALPN selects h3. QUIC streams carry HTTP/3 frames. The HTTP/2 leg is a separate choice.',356,379,rfc(9114))
        elif t in ('Use body','Cache key','Revalidate') and g=='web':
            wire('HTTP cache metadata · representation','Evaluate freshness and Vary. A stale validator can be used in If-None-Match. A 304 permits reuse under the applicable caching rules.',375,376)
        elif t=='HTTP · UDS':
            wire('Unix-domain stream · HTTP','A pathname locates the listening socket on the same host. No Ethernet frame, IP next hop or TCP port is needed for this hop.',left='NGINX proxy',right='Gunicorn listener')
            support(e,'fact','Gunicorn documents NGINX proxying over a Unix socket. The selected origin host is illustrative.',['hosting_gun'])
        elif t=='SQL · UDS':
            wire('Unix-domain stream · PostgreSQL protocol','This example selects a local PostgreSQL socket. Access follows local permissions and database authentication. The database server manages the storage files.',left='Application worker',right='PostgreSQL backend')
            support(e,'fact','The PostgreSQL reference describes the client/server architecture. The particular process placement is a design choice.',['hosting_pg'])
        elif t=='IMAPS · 993':
            wire('TCP 993 · implicit TLS · IMAP','The reader initiates the connection. Synchronisation can occur long after the independent SMTP delivery exchange.',383,rfc(8314))
        elif t=='SMTP · 25':
            wire('TCP 25 · SMTP · optional STARTTLS','The sending MTA selects a mail exchanger using MX preference. A successful handoff transfers responsibility to the receiving SMTP system. It does not imply the user read the message.',382,'hosting_starttls')
        elif t=='Submission':
            wire('Authenticated mail submission · TLS','The user submits to a configured service. This step precedes the independent server-to-server SMTP connection.','hosting_sub',rfc(8314))
        elif e['e']=='observed' and t.startswith('TTL '):
            wire('UDP probe · TTL-limited sample','Each TTL uses a fresh probe. The round-trip time includes the reply’s journey back to the anchor.',350,355)
        elif e['e']=='observed' and e['k']=='control' and g in ('records','transit','hosting') and t not in ('Match VRPs','Observed','BGP view'):
            wire('RIS · BGP control-plane observation','Read AS_PATH from the collector towards the origin. The map arrows run from the origin towards the collector.',305,399)
        elif g=='build'and e['k']=='physical'and a.startswith('metro_')and b.startswith('metro_'):
            wire('Proposed 100GbE · IPv6 · TCP · TLS 1.3','The corresponding virtual link in the guest is an Ethernet veth pair. Only the logical addresses and software forwarding were exercised. No optical or rate measurement was made.')
            support(e,'observed','The matching virtual link is present in the recorded IPv6 test topology. Use the patch ID to compare sampled directions with the physical proposal.',['metro_veth','metro_tcp'],'Guest link · results/ipv6.txt')
            e['capture']='ipv6'
        elif e['e']=='observed' and g=='lab' and e['k']=='data':
            wire('Virtual Ethernet · IPv4','The guest trace samples TTL responses. A router replaces the link header and decrements TTL. The exchange bridge can switch a frame without appearing as an IP hop.',350,352)
        elif e['k']=='business':
            e.setdefault('scope','Commercial relationship · no packet traversal')
        elif e['k']=='admin' and t in ('Presence','Same BX1','Same site','Identity','Same WA1','DC campus'):
            e.setdefault('scope','Record association · physical connectivity unspecified')
        if 'basisEvidence' in e and not e.get('basisRefs'):raise ValueError(('missing basis',e['id']))
