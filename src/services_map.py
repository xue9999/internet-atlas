"""Subscriber activation and one coherent name-to-response walk."""
from evidence import section, reference

def rfc(s,number,title,note):
    reference(s,'std_'+str(number),'RFC Editor',f'RFC {number} · {title}',
              f'https://www.rfc-editor.org/rfc/rfc{number}.html',note)
    return 'std_'+str(number)

def methods(s):
    def node(k,x,y,t,u,icon,d,r,e='standard'):
        s['nodes'].append([k,x,y,t,u,icon,e,d,r])
    def edge(a,b,k,t,d,r,e='standard',**opts):
        s['edges'].append([a,b,k,e,t,d,r,opts])
    def both(a,b,t,d,r,e='standard',**opts):
        edge(a,b,'control',t,d,r,e,both=True,**opts)
    def trip(t,seq,d,phases=(),via=None):
        s['routes'].append([t,seq,d,dict(phases=phases,via=via or {})])
    return node,edge,both,trip

def subscriber():
    s=section('Subscriber sessions & addressing','Authentication, prefix delegation, dual stack and IPv4 translation')
    N,E,C,T=methods(s)
    for num,title,body in [
        (1661,'Point-to-Point Protocol','LCP negotiates the link before optional authentication and network control protocols.'),
        (5072,'IPv6 over PPP','IPv6CP negotiates interface identifiers. The delegated prefix and default route use separate procedures.'),
        (4638,'PPPoE MTU above 1492','An increased PPP payload requires negotiation and compatible Ethernet frame capacity throughout the underlying network.'),
        (2866,'RADIUS Accounting','Start and Stop records identify an accounting session. Accounting is separate from authentication.'),
        (5176,'Dynamic authorisation for RADIUS','Change of authorisation and disconnect requests allow an authorised server to change existing access state.'),
        (6334,'DS-Lite AFTR discovery','DHCPv6 can deliver a domain name that the B4 resolves to an AFTR address.'),
        (6877,'464XLAT','A stateless customer-side translator and a stateful provider-side translator provide IPv4 service over an IPv6-only network.'),
        (6147,'DNS64','Synthesis from an A record enables an IPv6 client to reach a suitable IPv4-only destination through a translator.'),
        (6052,'IPv6 addressing of IPv4 translators','Prefix length and address mapping determine the translation destination. The well-known prefix has usage restrictions.'),
        (8201,'Path MTU discovery for IPv6','Packet Too Big feedback and path MTU at the sender. An IPv6 transit router cannot fragment an oversized packet.'),
        (8899,'Datagram packetization layer PMTU discovery','Probe and confirm supported datagram sizes even when ICMP feedback is unavailable.'),
        (7915,'IP/ICMP translation algorithm','Stateless translation of IPv4, IPv6 and ICMP headers for applicable packets.'),
        (8585,'IPv4-as-a-Service on IPv6 CE routers','Customer-edge requirements distinguish DS-Lite, 464XLAT and other mechanisms.'),
        (6887,'Port Control Protocol','Application-requested port mappings have lifetimes, policy and permission constraints.'),
        (2132,'DHCP options','DHCPv4 options include subnet mask, router and DNS information.'),
        (3046,'DHCP relay agent information','A trusted access relay can insert circuit and remote identifiers in DHCPv4 option 82.'),
        (8781,'PREF64 in Router Advertisements','An IPv6 router can advertise a NAT64 prefix to hosts on the link.')]:
        rfc(s,num,title,body)
    s['boxes']=[
        [0,0,8,1,'Orange Polska   /   iDSL dual stack & Neostrada DS-Lite (2014)','group'],
        [0,1,3,2,'DSL, cable & fixed wireless   /   PPPoE, routed IP & IPoE','group'],
        [3,1,5,2,'Subscriber sessions   /   RADIUS, DHCP, failover & path MTU','group'],
        [0,3,8,1,'Reaching IPv4 services   /   native IPv4, DS-Lite, CGN, DNS64 and 464XLAT','group']]
    hist=['access_neo']
    def H(k,x,t,u,icon,d):N('sub_'+k,x,0,t,u,icon,d,hist,'fact')
    H('id',0,'Business router','iDSL  ·  dual stack','ce','Orange’s 2014 iDSL design gave a business router a public IPv4 address and an IPv6 /56. The router could send each family directly over PPP. A DSL access multiplexer aggregated the lines onto ATM or Ethernet transport.')
    H('neo',1,'Home router','Neostrada  ·  DS-Lite','home','In the 2014 Neostrada DS-Lite profile, the home router established a PPP session and received an IPv6 /56 for the household LANs. It sent IPv6 packets directly. Its B4 function wrapped each IPv4 packet in IPv6 for delivery to a carrier gateway. The earlier IPv4 service used a separate login.')
    H('bras',2,'Access server','BRAS  ·  PPP termination','bng','The broadband remote access server (BRAS) terminated each PPP session and applied the subscriber’s access profile. The PPP link used link-local IPv6 addresses. A DHCPv6 server on the BRAS delegated a routable prefix for the networks behind the home router.')
    H('localpd',3,'DHCPv6 server','Prefix delegation on BRAS','resolver','The Neostrada BRAS ran DHCPv6 locally. Each delegated /56 gave the home router enough space for 256 separate /64 LANs. In the alternative Kea design, the broadband gateway relays these requests to an external server.')
    H('auth',4,'Access control','AAA  ·  subscriber profiles','auth','Orange’s authentication, authorisation and accounting system associated the login with an access profile. The BRAS used that profile to determine which IP services the subscriber could use.')
    H('ipmpls',5,'IP/MPLS core','Backbone to CGN gateways','core','The IP/MPLS backbone carried the outer IPv6 packets from the BRAS to a service-area gateway over 10 Gb/s links. Multiple links increased aggregate capacity. Native IPv6 traffic could reach its destination without using a translation gateway.')
    H('aftr',6,'Carrier-grade NAT','AFTR per service area','gateway','Each of three service areas had a carrier-grade NAT gateway. Its AFTR function removed the outer IPv6 header and mapped the inner IPv4 flow to a shared public IPv4 address and port. The gateway used that mapping to tunnel replies back to the right home router.')
    H('spare',7,'Backup gateway','N+1  ·  AFTR anycast','gateway','One standby covered all three active gateways. BGP preferred the active route to the AFTR anycast address (local preference 120) over the standby route (100). Because the standby used a different public IPv4 prefix, applications could need new connections after failover.')
    def h(a,b,k,t,d):
        E('sub_'+a,'sub_'+b,k,t,d,hist,'fact',both=k=='control')
    h('id','bras','data','Dual stack','The iDSL router carried both IPv4 and IPv6 packets over its PPP session to the BRAS.')
    h('neo','bras','data','PPP','The home router carried IPv6 over PPP to the BRAS. For IPv4 destinations the B4 had already added an outer IPv6 header.')
    h('bras','localpd','local','Local DHCP','The BRAS passed prefix requests to its own DHCPv6 service, which delegated a /56 to the subscriber router.')
    h('bras','auth','control','AAA','The BRAS used the subscriber’s login to obtain the service profile that governed IP access.')
    h('bras','ipmpls','data','IP/MPLS','The BRAS removed PPP framing and forwarded the IPv6 packet. The inner IPv4 packet stayed encapsulated across the backbone.')
    h('ipmpls','aftr','data','DS-Lite','The backbone routed the tunnel packet to an AFTR. The AFTR removed the outer header and translated the IPv4 source address and port.')
    h('ipmpls','spare','data','Standby','If a service area lost its preferred AFTR route, the backbone could deliver tunnel packets to the shared standby.')
    h('aftr','spare','control','Anycast','Active and standby gateways advertised the same AFTR address. The backbone preferred the active route. Selecting a backup route and restoring NAT mappings are separate operations.')
    E('sub_neo','o_v6','admin','Prefix plan','Neostrada used a /56 per subscriber in 2014. A router could assign one /64 to each home LAN.',hist,'fact')
    E('sub_aftr','o_v4','admin','DS-Lite','In the 2014 Neostrada design, the B4 and AFTR provided IPv4 connectivity over an IPv6 access link.',hist,'fact')
    T('Neostrada · DS-Lite (2014)','sub_neo sub_bras sub_ipmpls sub_aftr','The home router tunnels IPv4 over the IPv6 access network. PPP ends at the BRAS. The tunnel continues to the AFTR, where the flow acquires a public IPv4 address and port.',
      [[0,'Customer edge','Keep IPv4 inside IPv6 for the AFTR.'],[1,'Subscriber edge','PPP ends here. The outer IPv6 packet is forwarded over the IP backbone.'],[2,'Translation','The AFTR removes the outer IPv6 header and creates a stateful public IPv4 mapping.']])
    T('Neostrada · IPv6 delegation (2014)','sub_neo sub_bras sub_auth sub_bras sub_localpd','The BRAS checks the login with AAA, applies the subscriber’s service profile and uses its local DHCPv6 server to delegate a /56 to the home router.')
    raw_node=N
    def N(key,*fields):raw_node('sub_'+key,*fields)
    N('dsl',0,1,'DSL aggregation','Ethernet VLAN  ·  PPPoE','lan','In this design the Zyxel VES1724-55C terminates 24 VDSL2 copper lines. An Ethernet uplink carries PPPoE frames to the access concentrator. VLAN tags keep the subscriber circuits separate as they share the uplink.',['access_dsl',116,118],'example')
    N('docsis',1,1,'Cable IP edge','CMTS core  ·  IP service','border','The Vecima Entra vCMTS manages cable modem service flows and allocates upstream capacity. A DHCP relay identifies the access network for address assignment. The regional router receives subscriber IP packets directly from the cable core.',['access_cmts',124,341],'example')
    N('wisp',2,1,'Wireless ISP edge','Sector uplink  ·  IPoE','lan','The Wave AP Micro shares radio airtime among customer terminals. A VLAN-aware switch gathers subscriber frames from the access point’s Ethernet uplink and carries them to a broadband network gateway for IPoE service.',['access_wap','access_radio',118],'example')
    N('broadband',0,2,'Access concentrator','PPPoE  ·  LCP / NCP','bng','Discovery uses PADI, PADO, PADR and PADS. PPP then uses LCP, any negotiated authentication and one or more network control protocols. IPv6CP negotiates interface identifiers. DHCPv6-PD provides the routed LAN prefix.',[345,'std_1661','std_5072',342])
    N('regional',1,2,'Regional IP edge','ISP routes  ·  transit','pe','In this regional ISP design, the router receives IP packets from a DSL access concentrator, a cable core or a wireless broadband gateway. It uses the destination prefix to select an upstream route. Routes back to subscribers point to the corresponding access gateway.',[118,121,305],'example')
    N('ipoe',2,2,'IPoE gateway','DHCP  ·  relay identity','bng','IP over Ethernet carries subscriber packets directly in Ethernet frames. A trusted DHCPv4 relay can add a circuit identifier in option 82, allowing the provider to associate the lease with an access line. DHCPv6 relays use separate interface and remote identifiers.',[118,121,341,342,'std_3046'])
    for a,b,t,r,d in [
        ('access_dsl','sub_dsl','GbE',['access_dsl',118],'DSLAM Ethernet uplink to a regional aggregation VLAN.'),
        ('access_vcmts','sub_docsis','Routed IP',['access_cmts',124],'A routed network-side service handoff after cable MAC termination.'),
        ('access_wave','sub_wisp','Ethernet',['access_wap',118],'An Ethernet sector uplink after the point-to-multipoint wireless segment.'),
        ('sub_dsl','sub_broadband','PPPoE',[118,345],'Transport the subscriber PPPoE discovery and session frames to an access concentrator.'),
        ('sub_docsis','sub_regional','IP routing',['access_cmts',124],'Aggregate customer IPv4 and IPv6 routes behind the cable edge.'),
        ('sub_wisp','sub_ipoe','IPoE',[118,'std_3046'],'Preserve a circuit identity toward a trusted DHCP relay and subscriber service.'),
        ('sub_broadband','sub_regional','Routed IP',[121,345],'End PPP at the BNG. Forward the subscriber IP packet toward the upstream border.'),
        ('sub_ipoe','sub_regional','Routed IP',[121,341,342],'Forward traffic according to the subscriber binding and access-control policy.'),
        ('sub_regional','access_nni','Transit NNI',[17,23,24],'In this design a dedicated VLAN carries the regional ISP’s Internet.world service across an Orange Multiport Ethernet handoff.')]:
        E(a,b,'data',t,d,r,'example')
    for title,flow,detail in [
        ('VDSL2 · Ethernet backhaul','access_modem access_dsl sub_dsl sub_broadband','The Zyxel DSLAM terminates the copper loop and passes PPPoE frames over Ethernet. The access concentrator ends PPP and forwards the inner IP packet.'),
        ('Cable · routed service handoff','access_s33 access_rpd access_cin access_vcmts sub_docsis','A Remote PHY node converts the modem’s upstream radio signal into packets for the Entra vCMTS. The cable core processes DOCSIS and hands IP traffic to the regional router.'),
        ('60 GHz · wireless ISP handoff','access_nano access_wave sub_wisp sub_ipoe','A Wave Nano bridges customer traffic to a Wave AP Micro over 60 GHz. Ethernet carries it to an IPoE gateway, which associates the subscriber’s packets with the access circuit.')]:
        T(title,flow+' sub_regional access_nni o_wh o_lodz',detail+' In this example the ISP buys transit over a tagged Orange Ethernet handoff.')
    N('pool4',3,1,'DHCPv4 server','Lease  ·  gateway  ·  DNS','resolver','A client broadcasts Discover, selects an Offer and sends a Request. The server confirms the lease with an ACK. The subnet mask identifies local addresses, the router option supplies the next hop for other networks and the DNS option supplies resolver addresses.',[341,'std_2132','std_3046'])
    N('account',4,1,'Session accounting','RADIUS Start / Stop','bill','The access server sends a RADIUS Start record when service begins and a Stop record when it ends. Acct-Session-Id links the two, allowing the accounting system to associate elapsed time and byte counters with the right session.', ['std_2866',346])
    N('coa',5,1,'Policy change','CoA  ·  Disconnect','auth','A RADIUS Change-of-Authorization request can alter the policy on a live session. A Disconnect request ends that session. The access server replies with ACK on success or NAK if it cannot apply the request.',['std_5176',346])
    N('sync',6,1,'State replication','Leases and sessions','storage','In this failover design, the standby tracks the active gateway, subscriber identifier, delegated prefix and expiry. A replicated DHCP lease preserves the address assignment. PPP sessions, rate limits and NAT mappings each need their own recovery mechanism.',['o_br','o_kea',342],'example')
    N('health',7,1,'Recovery test','Gateway  ·  name  ·  TLS','assure','In an isolated lab, take the active broadband gateway offline. From the subscriber LAN, resolve a name and make an HTTPS request over each IP family. If the router still has its /56 but IPv6 replies never arrive, check whether the standby installed the return route.',['o_br',342,358],'example')
    N('pd',3,2,'Delegated prefix','IA_PD  ·  T1 / T2','holder','An IA_PD carries one or more delegated prefixes with preferred and valid lifetimes. Renew with the original server at T1, then rebind at T2 if necessary. Withdraw expired prefixes and reconcile installed routes.',[342,347])
    N('ra',4,2,'LAN router','RA  ·  /64  ·  SLAAC','ce','Use one /64 from the delegated prefix on the LAN. Send Router Advertisements with suitable lifetimes and an autonomous prefix option. The default router is learned via router discovery. DHCPv6-PD is a separate WAN-side exchange.',[342,343,344,347])
    N('dad',5,2,'Subscriber interface','DAD  ·  neighbour cache','home','A host can form a candidate IPv6 address and perform Duplicate Address Detection. Neighbour Discovery resolves the next hop on the local link. A remote destination normally uses the router’s link-layer address.',[343,344])
    N('mtu',6,2,'Path MTU','PPPoE 1492  ·  DS-Lite 1452','assure','On an ordinary 1500-byte Ethernet payload budget, six bytes of PPPoE plus two of PPP leave 1492 for IP. A further 40-byte IPv6 tunnel header leaves 1452 for the inner IPv4 packet before other extensions. These are example header budgets. A larger negotiated PPP payload or a lower bottleneck changes them.',[345,'std_4638',348,351])
    N('ptb',7,2,'Packet Too Big','ICMPv6  ·  type 2','assure','A forwarding router discards a packet above the next-link MTU and sends ICMPv6 Packet Too Big with the MTU. The source adjusts packet size. Datagram packetization-layer probing can detect black holes when feedback is unavailable.',[353,'std_8201','std_8899'])
    C('sub_ipoe','sub_pool4','Relay','A DHCPv4 relay conveys requests and replies. Option 82 can carry the trusted access circuit identity.',[341,'std_3046'])
    C('sub_broadband','sub_account','Accounting','The network access server sends RADIUS accounting records for the PPP session.',['std_2866',345])
    C('sub_coa','sub_broadband','CoA','A dynamic-authorisation exchange can change policy or disconnect a selected session.',['std_5176'])
    C('sub_ipoe','sub_pd','DHCPv6-PD','Solicit, Advertise, Request and Reply convey a delegated prefix in IA_PD in the four-message case.',[342])
    C('sub_broadband','sub_pd','IPv6 over PPP','IPv6CP permits link-local IPv6. DHCPv6-PD separately delegates prefixes for routed downstream networks.',['std_5072',342])
    E('sub_pd','sub_ra','admin','One /64','The router takes a LAN /64 out of the delegated block and advertises it locally.',[342,347,344])
    C('sub_ra','sub_dad','RA / ND','The router advertises the on-link prefix. The host can run SLAAC, DAD and neighbour resolution. These are local exchanges.',[343,344])
    E('sub_dad','sub_mtu','admin','MTU budget','The MTU advertised on one link cannot guarantee the entire route supports that size.',[343,'std_8201'])
    C('sub_mtu','sub_ptb','ICMPv6','Packet Too Big provides a hint about the constraining next-hop MTU. Confirm the quoted packet belongs to the flow.',[353,'std_8201'])
    C('sub_ptb','sub_dad','Adjust size','The IPv6 sender reduces its packet size and retransmits at the transport layer as appropriate.',['std_8201',353])
    C('o_bng','sub_sync','Replicate','Example subscriber recovery domain. The pair must agree on lease and session ownership.',['o_br','o_kea'],'example')
    C('sub_sync','o_bng2','Recover','Promote a standby under an explicit ownership policy. Some sessions may need a fresh setup.',['o_br'],'example')
    C('o_bng2','sub_health','Verify','Run a new client transaction after takeover and check return traffic as well as the access link.',['o_br',358],'example')
    C('sub_health','o_bng','Restore','Restore the primary only after stale forwarding, leases and ownership have been checked.',['o_br'],'example')
    T('IPoE · DHCPv4 lease','sub_wisp sub_ipoe sub_pool4 sub_ipoe sub_regional','Logical relay flow with a regional forwarding handoff. The same relay can handle renewals. A service does not have to run PPPoE.')
    T('IPv6 · delegation to path MTU','sub_broadband sub_pd sub_ra sub_dad sub_mtu sub_ptb sub_dad','Protocol dependency sequence from WAN prefix delegation to LAN addressing and recovery from an oversized packet. The sender handles Packet Too Big feedback.')
    T('BNG · state and recovery','o_bng sub_sync o_bng2 sub_health o_bng','In this exercise a standby broadband gateway takes over the subscriber’s line. Follow the lease and route state, then test whether the subscriber can resolve a name and complete an HTTPS request after the switch.',
      [[0,'Before failure','Collect subscriber identifiers and verify the backup has the lease and route state it is supposed to hold.'],[1,'Take over','Reconstruct any missing PPP, policy or address-family state. Prevent simultaneous ownership.'],[2,'Test service','Check addresses, gateway, DNS and TLS. Monitor loss while restoring the first edge.']])
    transitions(s)
    return s

def transitions(s):
    N,E,C,T=methods(s)
    def n(i,x,t,u,icon,d,r):N('sub_'+i,x,3,t,u,icon,d,r)
    n('v4host',0,'IPv4 application','IPv4 socket','app','An IPv4 socket might run over native IPv4, a translated access network or an IPv4 service over IPv6. Distinguish the address visible to the application, the customer WAN address and the public egress tuple.',[337,338,339,348,'std_6877'])
    n('b4',1,'Tunnel endpoint','DS-Lite B4  ·  IPv4 in IPv6','ce','The DS-Lite B4 is the IPv4-in-IPv6 tunnel endpoint on the customer side. DHCPv6 option 64 can carry the AFTR domain name. Resolve it to an IPv6 address. Encapsulate the IPv4 datagram without a conventional customer NAT44 stage. The AFTR can distinguish overlapping private IPv4 addresses using the tunnel source.',[348,'std_6334','std_8585'])
    n('nat',2,'IPv4 translator','NAT44  ·  shared addresses','gateway','A carrier-grade NAT (CGN) can share a public IPv4 address among multiple subscribers using NAT44. 100.64.0.0/10 is shared address space. A home NAT followed by carrier NAT gives two translation boundaries. Diagnose port pressure and expiration separately. An explicit PCP request can create a mapping only where supported and authorised.',[338,339,340,'std_6887'])
    n('ipv4',3,'IPv4-only service','A record  ·  192.0.2.80','origin','Illustrative IPv4 destination with no native AAAA. The same IPv4 address is reused in the separate dual-stack web scenario. The service sees the translated source IP and port if a translator intervenes. Transport replies must match active state.',[350,340,348,349,rfc(s,5737,'IPv4 examples','192.0.2.0/24, 198.51.100.0/24 and 203.0.113.0/24 are reserved for examples.')])
    n('plat',4,'Provider translator','NAT64  ·  PLAT','gateway','The NAT64 gateway extracts an IPv4 destination from the IPv6 destination, allocates a public IPv4 source and port and maintains state for the reverse packet. In 464XLAT a CLAT precedes the PLAT. With a native IPv6 socket and DNS64 the CLAT can be omitted.',[349,'std_6052','std_6877'])
    n('dns64',5,'DNS64 resolver','AAAA synthesis','resolver','Given an eligible A answer and no usable AAAA, DNS64 can construct an IPv6 destination under a translation prefix. With a network-specific example prefix 2001:db8:64::/96, 192.0.2.80 maps to 2001:db8:64::c000:250. DNSSEC validation location and synthesis policy matter. An independently validating stub cannot verify a fabricated AAAA against an authoritative signature.',['std_6147','std_6052',370])
    n('clat',6,'Customer translator','464XLAT  ·  CLAT','ce','In 464XLAT the customer-side translator (CLAT) converts an IPv4 packet to IPv6 without keeping per-flow state. A network-specific IPv6 destination encodes the IPv4 address. A router advertisement can supply the NAT64 prefix. In this example the CLAT has suitable IPv6 source space. A local NAT44 is an additional option where it does not.',['std_6877','std_7915','std_8781'])
    n('v6host',7,'IPv6 application','IPv6-only access','app','A native IPv6 socket can use an ordinary AAAA directly. With DNS64 and a NAT64 route it may also reach a server with only IPv4. An IPv4 literal passed to an IPv4 socket follows the separate CLAT example.',[349,'std_6147','std_6877'])
    C('sub_b4','sub_pd','AFTR name','Option 64 can accompany prefix delegation. The B4 requests an AFTR domain name, then looks up its AAAA record. Selecting an AFTR and assigning a delegated prefix are different operations.',[342,'std_6334'])
    E('sub_b4','web_rec','dns','AFTR AAAA','Resolve the configured AFTR name using a reachable recursive service. This does not translate the IPv4 destination.',['std_6334',367])
    E('sub_v4host','sub_b4','data','IPv4 LAN','A private IPv4 datagram reaches the customer B4 on its LAN side.',[337,348],id='dslite.data')
    E('sub_b4','o_v4','data','IP-in-IP','Logical tunnel across the IPv6 access. Next Header 4 identifies encapsulated IPv4. The AFTR decapsulates and applies NAT44. The IPv6 transit routers forward only the outer packet.',[348,351],scope='B4 ↔ AFTR overlay')
    E('o_v4','sub_ipv4','data','AFTR egress','Use the public IPv4 source and allocated transport port. For a matching reply recover the subscriber address and tunnel endpoint, then send the translated packet back to that B4.',[348,340])
    E('sub_v4host','sub_nat','data','Shared IPv4','Provider-side sharing can use shared space toward the customer. A second NAT in the CPE is optional.',[338,339,340])
    E('sub_nat','sub_ipv4','data','NAPT44','An external address and transport port identify the public side of a mapping. Return traffic uses active translation and filtering state.',[339,340])
    E('sub_v4host','sub_ipv4','data','Native IPv4','An ordinary routed public IPv4 address needs neither carrier translation nor an IPv6 tunnel. This illustrates a third access choice.',[350,352])
    E('sub_v6host','sub_dns64','dns','DNS64','Request AAAA. A configured resolver can synthesise one from an A record when policy and DNSSEC handling permit. No user payload passes through this resolver.',['std_6147',367,370])
    E('sub_v6host','sub_plat','data','IPv6','Send IPv6 toward the translator prefix. The encoded destination and policy select the IPv4 service.',[349,'std_6052'])
    E('sub_v4host','sub_clat','data','IPv4 socket','An IPv4-only application can pass an IPv4 literal to an IPv4 socket. No synthetic DNS response is required.',['std_6877'])
    E('sub_clat','sub_plat','data','XLAT','The CLAT translates IPv4 to IPv6 and the PLAT translates IPv6 to IPv4. The reverse translation uses the PLAT binding and the CLAT address mapping.',['std_6877','std_7915',349])
    E('sub_plat','sub_ipv4','data','IPv4','The provider translator sends IPv4 with its allocated source tuple. A matching reply is translated back to IPv6.',[349])
    E('sub_v6host','o_v6','data','Native IPv6','A native IPv6 destination and route do not require a transition service.',[351,347])
    T('DS-Lite · setup, request and reply','sub_b4 sub_pd sub_b4 web_rec sub_b4 sub_v4host sub_b4 o_v4 sub_ipv4 o_v4 sub_b4 sub_v4host','The B4 learns the AFTR’s IPv6 address and tunnels private IPv4 traffic to it. The AFTR translates the source address and port, then uses the saved mapping to return replies through the same tunnel.',
      [[0,'Find the AFTR','Request DHCPv6 option 64. Use the returned domain name to look up an AAAA.'],[4,'Ready on the LAN','The customer router is now ready to handle an IPv4 application. No translation has occurred yet.'],[5,'Request','The B4 wraps IPv4 in IPv6. The AFTR decapsulates, creates the IPv4 mapping and forwards.'],[8,'Reply','Use the saved port mapping and B4 identity. Send the restored inner IPv4 response across the IPv6 tunnel, then deliver on the LAN.']],{4:'dslite.lan',5:'dslite.data',10:'dslite.data'})
    T('NAT44 · provider address sharing','sub_v4host sub_nat sub_ipv4 sub_nat sub_v4host','A separate IPv4 access option. The IPv4 server sees the provider’s source tuple. Return delivery requires a live mapping.')
    T('DNS64 · IPv6 client to IPv4','sub_v6host sub_dns64 sub_v6host sub_plat sub_ipv4 sub_plat sub_v6host','The resolver returns a synthetic AAAA. Only the subsequent data connection traverses the stateful translator.',
      [[0,'Synthesis','Use an example network-specific /96 and 192.0.2.80.'],[2,'Forward','Route the resulting IPv6 destination to the PLAT and translate to IPv4.'],[4,'Reverse','Use the stateful binding for delivery to the IPv6 socket.']])
    T('464XLAT · IPv4 literal','sub_v4host sub_clat sub_plat sub_ipv4 sub_plat sub_clat sub_v4host','An IPv4 socket reaches an IPv4-only service across IPv6-only access. Unlike a DNS64 lookup, an IPv4 literal can use these two translators without any name query.')

def web():
    s=section('Web request & response','From a browser lookup to a secure connection, a cache hit or an origin response')
    N,E,C,T=methods(s)
    for num,title,body in [
        (2606,'Reserved domain names','Use example. for a controlled illustration. The sample zone cuts are private.'),
        (6066,'TLS extensions','The server_name extension supplies the requested host in a conventional TLS handshake.'),
        (7301,'Application-layer protocol negotiation','ALPN identifies a mutually supported application protocol inside the TLS handshake.'),
        (9525,'Service identity in TLS','Match the reference DNS identity to a presented DNS-ID. A successful chain check alone is insufficient.'),
        (6724,'Default IPv6 address selection','Source and destination selection and address precedence are separate from transport connection scheduling.'),
        (7838,'HTTP alternative services','An authenticated origin can advertise an alternative service. The origin remains unchanged.'),
        (7766,'DNS over TCP','TCP is a required transport for general-purpose DNS implementations, including fallback on truncation.')]:
        rfc(s,num,title,body)
    s['boxes']=[
        [0,0,3,1,'Workstation and recursive service   /   cold cache','group'],
        [3,0,3,1,'Private DNS   /   root → example. → atlas.example.','group'],
        [6,0,2,1,'Dual-stack selection   /   native IPv6 wins','group'],
        [0,1,3,1,'Trust and identity   /   separate client and origin sessions','group'],
        [3,1,3,1,'HTTP/2 over TLS or HTTP/3 over QUIC','group'],
        [6,1,2,1,'Freshness, revalidation & display','group']]
    def n(i,x,y,t,u,icon,d,r,e='standard'):N('web_'+i,x,y,t,u,icon,d,r,e)
    n('browser',0,0,'Browser request','www.atlas.example/report','web','The browser opens https://www.atlas.example/report in a private test network. It uses www.atlas.example for DNS resolution and service authentication. After establishing a secure connection, it sends the path /report in the HTTP request.',[375,'std_2606',393,394],'example')
    n('stub',1,0,'Stub resolver','A + AAAA  ·  separate queries','resolver','The local application asks for usable addresses. This example uses separate questions for A and AAAA. A stub normally leaves iteration to a recursive service and can receive answers in either order. The application may have its own cache.',[367,368,369,360])
    n('rec',2,0,'Recursive resolver','Referrals  ·  RRset cache','resolver','With an empty cache, the resolver starts at a configured root server. It follows referrals until it finds the authoritative server for the requested host. It can reuse cached answers and delegations until their TTLs expire. Here the resolver starts at a private test root.',[367,368,374,'std_2606'])
    n('root',3,0,'Private DNS root','Delegates example.','root','The private root directs the resolver to the nameservers for the reserved example. zone. It supplies NS records and any glue addresses needed to reach nameservers inside the delegated zone.',['std_2606',367,368],'example')
    n('tld',4,0,'Parent nameserver','example.  ·  delegation','tld','The private example. nameserver returns a referral for atlas.example. The resolver follows that referral to ask the child zone’s nameserver for the addresses of www.atlas.example.',['std_2606',367,368],'example')
    n('auth',5,0,'Zone nameserver','atlas.example.  ·  A + AAAA','auth','The example zone binds www.atlas.example. to 192.0.2.80 and 2001:db8:20::80 with a 300-second TTL. The separate origin.atlas.example. names the backend, reachable under its own access policy. A DNS cache lifetime is independent of the HTTP object’s freshness lifetime.',[367,368,'std_2606',393,394],'example')
    n('race',6,0,'Address selection','Happy Eyeballs','app','Sort usable destinations with source and route policy, then interleave attempts. RFC 8305 recommends 50 ms for the resolution delay if A arrives first and 250 ms as a default connection attempt delay. These are distinct, adjustable timers. Cancel competing attempts when a connection succeeds.',[360,'std_6724'])
    n('tcp',7,0,'TCP connection','SYN → SYN-ACK → ACK','ce','Choose a source address, an ephemeral source port and TCP destination port 443. Match each direction by its socket pair. Negotiate TCP options, track sequence and acknowledgement numbers, retransmit losses and respect the receive and congestion windows. The example uses a new connection.',[354,358])
    n('ca',0,1,'Private CA','Configured trust anchor','ca','A private certificate authority issues a certificate for www.atlas.example. The lab client already trusts the root certificate and can validate the server’s chain locally during the TLS handshake.',[380,'std_9525','std_2606'],'example')
    n('trust',1,1,'Identity check','Chain, time, DNS-ID','shield','Build a certification path to a configured trust anchor, validate certificate constraints and time, and match the reference DNS name to an acceptable subjectAltName. A valid certificate for the wrong service must fail. The client also checks the handshake transcript and proof of key possession.',[358,380,'std_9525'])
    n('tls',2,1,'TLS 1.3 client','SNI  ·  ALPN  ·  Finished','shield','A full handshake can offer a key share, server name and ALPN values in ClientHello. The server selects parameters and sends EncryptedExtensions, its certificate, CertificateVerify and Finished. The client verifies the peer and sends Finished. No early data or resumption is assumed.',[358,'std_6066','std_7301'])
    n('h2',3,1,'HTTP/2','h2  ·  HEADERS + DATA','web','After ALPN chooses h2, send the connection preface and exchange SETTINGS. Request fields include :method GET, :scheme https, :authority www.atlas.example and :path /report. The response carries :status 200 and a body on that stream. Multiplexing shares one TCP connection.',[375,378,'std_7301'])
    n('quic',4,1,'QUIC','UDP 443  ·  TLS 1.3','ce','QUIC carries TLS handshake messages in CRYPTO frames and protects QUIC packets. It provides stream flow control, reliability and congestion control above UDP. HTTP/3 uses a separate connection from HTTP/2. TCP and a TLS record layer are absent from this QUIC stack.',[356,379,357])
    n('h3',5,1,'HTTP/3','h3  ·  QUIC streams','web','A client can learn an alternative from Alt-Svc or a DNS HTTPS record, then negotiate h3. Authenticate the original service identity. Loss on one stream need not stall unrelated streams, although shared congestion and header dependencies still matter. A client can retry over TCP when QUIC fails.',[357,356,373,'std_7838'])
    n('object',6,1,'Cached response','max-age  ·  ETag  ·  Vary','cache','The worked response is a public representation with Cache-Control: public, max-age=60 and a strong ETag. Use the cache key and applicable Vary fields. A fresh match can be reused. A stale representation can be validated with If-None-Match. A 304 updates stored metadata and has no representation body.',[375,376])
    n('render',7,1,'Display the report','200 OK  ·  body complete','web','The browser matches the response to GET /report on the same HTTP stream. It reads the 200 status and response headers, processes the body and displays the report. If the response is cacheable, the browser can reuse it on a later visit.',[375,378],'example')
    C('access_ont','o_bng','PPPoE / PPP','In this access profile the home router discovers a broadband gateway over the access VLAN. Once the PPPoE session opens, LCP establishes the PPP link. Authentication and negotiation of IP protocols follow.',[345,'std_1661','std_5072','access_neo'],'example',id='fixed.ppp')
    C('access_ont','o_bng','DHCPv6-PD','The CPE requests a prefix over the IPv6 PPP link. The BNG relays the request. The return Reply confirms lifetimes and an IA_PD. Install the matching subscriber route.',[342,347,'std_5072','o_kea'],'example',id='fixed.pd')
    C('access_ont','access_home','RA / ND','A LAN router advertises 2001:db8:5100:ab01::/64 and a default-router lifetime in this example. The host checks a tentative address for duplicates and resolves the local next hop.',[343,344,394],'example',id='fixed.lan')
    C('o_bng','sub_account','Accounting','The BNG issues a RADIUS Accounting-Request with Acct-Status-Type Start. The accounting service acknowledges it. Reconcile Stop or lost sessions independently of DNS or web traffic.',['std_2866','o_ra'],'example')
    C('sub_b4','sub_v4host','LAN lease','The customer router can supply private IPv4 LAN configuration using DHCPv4. No specific ordering relative to AFTR discovery is mandated.',[341,348],id='dslite.lan')
    w=lambda k:'web_'+k
    def l(a,b,t,d,r,e='standard'):
        E(w(a),w(b),'local',t,d,r,e)
    E('access_home','web_browser','local','Host stack','The workstation owns the application and its TCP/IP stack. Sending and delivering data locally do not add another IP hop.',[354,358],'example')
    l('browser','stub','Lookup','Name resolution API call for the URL host. Return address candidates to the application.',[367,360])
    E('web_stub','web_rec','dns','A / AAAA','Two DNS questions to the recursive server. This example uses port 53 over UDP with TCP available for a truncated response. The underlying routed path is collapsed.',[367,368,'std_7766'])
    for k,t,d in [('root','Root NS','Query the private root for the example. delegation.'),('tld','Child NS','Follow the parent referral for atlas.example.'),('auth','A / AAAA','Fetch the A and AAAA RRsets for www.atlas.example. A second query can reuse cached referrals.')]:
        E('web_rec',w(k),'dns',t,d,[367,368,374,'std_2606'],'example')
    l('browser','race','Select','Sort candidates and start appropriately staggered attempts. A successful address is specific to this connection.',[360,'std_6724'])
    l('race','tcp','Connect','An IPv6 TCP attempt succeeds in this worked example. Other attempts are cancelled or need never start.',[354,360],'example')
    C('web_tcp','hosting_cdn','TCP 443','Logical client-to-edge establishment. A SYN starts the TCP connection. A SYN-ACK and final ACK establish sequence state. The physical and routed hops underneath are expanded during the request.',[354,358,'hosting_cfmap'],'example')
    l('tcp','tls','TLS over TCP','Provide a reliable ordered byte stream for handshake and application records.',[354,358])
    C('web_tls','hosting_cdn','TLS 1.3','The client sends www.atlas.example in the SNI extension. The test edge presents its certificate and selects h2 through ALPN. Client and edge now share a protected channel for HTTP/2 over the existing TCP connection.',[358,'std_7301','std_9525','hosting_cfmap'],'example')
    E('web_ca','web_trust','admin','Install CA','Trust anchor provisioning precedes connection setup. No online CA call is required for every page request.',[380,'std_9525'],'example')
    l('tls','trust','Verify','Validate the certification path and the service identity, then verify the handshake transcript.',[358,380,'std_9525'])
    l('tls','h2','ALPN h2','Proceed with HTTP/2 only when h2 is negotiated. Use the protected channel for the preface and stream frames.',[378,358,'std_7301'])
    l('h2','browser','HTTP/2 API','The request and response belong to the same HTTP/2 stream on this connection. The implementation can buffer or stream response data.',[375,378])
    l('browser','quic','Alternative','Open a separate authenticated QUIC connection for the same origin when an HTTP/3 alternative is available.',[357,373,'std_7838'])
    C('web_quic','hosting_cdn','QUIC 443','The client and example edge create a new QUIC connection with TLS 1.3 authentication. This is an alternative to the TCP handshake.',[356,379,'hosting_cfmap'],'example')
    l('quic','h3','ALPN h3','Use QUIC streams and HTTP/3 framing after negotiation. HTTP/3 does not use HTTP/2 frames.',[356,357,379])
    E('web_h3','hosting_cdn','data','HTTP/3','A request stream carries the example GET and receives a response. These endpoints use QUIC over UDP. The same application origin can also support HTTP/2.',[357,'hosting_cfmap'],'example')
    l('h3','browser','HTTP/3 API','Deliver the HTTP semantics for this stream to the browser. The alternative protocol leaves the original authority unchanged.',[357,375])
    l('browser','object','Cache key','Match method, target URI, applicable Vary fields and request constraints. Reuse a suitable stored response or perform a new request.',[375,376])
    E('web_object','hosting_cdn','data','Revalidate','An example stale browser entry results in If-None-Match. A CDN with a matching reusable object can reply 304 without a body. The browser then uses its stored representation.',[375,376,'hosting_cfmap'],'example')
    l('object','render','Use body','The browser uses the complete representation from a successful request or a reusable cache entry.',[375,376],'example')
    full_web(T)
    T('DNS · cold dual-stack lookup','web_browser web_stub web_rec web_root web_rec web_tld web_rec web_auth web_rec web_stub web_browser web_race','Two address questions can share referrals. Follow a private hierarchy and then sort the returned addresses. The iteration is compressed into one pass through the delegation chain.')
    T('HTTP/3 · alternative on QUIC','web_browser web_quic hosting_cdn web_quic web_h3 hosting_cdn web_h3 web_browser web_object web_render','A second connection to the same test origin after learning a usable h3 alternative. Authenticate the original name. QUIC handles the transport and integrates the TLS handshake.',
      [[0,'Discovery','An authenticated Alt-Svc response or suitable HTTPS record identifies the alternative.'],[1,'Handshake','A new connection over UDP negotiates h3 with TLS 1.3.'],[3,'Request stream','Send HTTP/3 HEADERS. Receive the final status, DATA and end of stream.'],[7,'Use the response','The HTTP caching rules apply independently of the transport.']])
    T('HTTP cache · fresh reuse','web_browser web_object web_render','The browser has a fresh reusable representation matching the request. No packet needs to leave the workstation.')
    T('HTTP cache · 304 validation','web_browser web_object hosting_cdn web_object web_render','The stale stored object has a validator. A matching 304 response supplies new metadata. The browser reuses the saved body instead of receiving another representation.',
      [[0,'Look up','A cache entry has become stale.'],[1,'Conditional request','Use If-None-Match with the saved entity tag.'],[2,'304 Not Modified','Receive headers without a representation body. Update applicable metadata.'],[3,'Display','Use the stored representation. A changed object would instead require a replacement response.']])
    return s

def full_web(T):
    """Expand the transport and application path in both directions. A reverse path is chosen, never inferred."""
    stops=['access_ont']
    hints={}
    phases=[]
    def add(seq,title,detail,via=None):
        j=len(stops)-1
        phases.append([j,title,detail])
        for i,k in enumerate(seq.split()):
            if via and i in via:hints[j+i]=via[i]
            stops.append(k)
    add('o_bng','Discover and negotiate','PADI → PADO → PADR → PADS creates a PPPoE session across the PON and aggregation VLAN. LCP negotiates the link. The CPE supplies the configured authentication response.',{0:'fixed.ppp'})
    add('o_aaa o_bng','Authorise the line','The BNG sends a RADIUS Access-Request to FreeRADIUS. An Access-Accept selects the subscriber profile. An Access-Reject would stop this example before IP service starts.')
    add('access_ont','Enable network protocols','Complete PPP authentication. IPv6CP negotiates interface identifiers for link-local IPv6. IPCP can supply IPv4 in this dual-stack example. The delegated prefix comes later.',{0:'fixed.ppp'})
    add('o_bng o_dhcp o_bng access_ont','Delegate a /56','The BNG relays DHCPv6 between the home router and Kea. Solicit and Advertise identify an available prefix. Request and Reply confirm the lease. The BNG installs a route for 2001:db8:5100:ab00::/56 toward this session.',{0:'fixed.pd',3:'fixed.pd'})
    add('access_home','Configure the LAN','Advertise 2001:db8:5100:ab01::/64 on the LAN. The workstation forms 2001:db8:5100:ab01::23, checks for duplicates and learns the default router. The example uses a preconfigured recursive resolver.',{0:'fixed.lan'})
    add('web_browser web_stub web_rec','Start the request','Open https://www.atlas.example/report. The browser has no usable cached entry. The stub asks the configured test resolver for AAAA and A. DNS traffic uses existing IP connectivity.')
    add('web_root web_rec web_tld web_rec web_auth web_rec','Follow referrals','The isolated root delegates example. and the parent delegates atlas.example. Follow the referrals and obtain the authoritative RRsets. The two questions can reuse referrals.')
    add('web_stub web_browser web_race','Choose a destination','The stub returns 2001:db8:20::80 and 192.0.2.80. Happy Eyeballs staggers connection attempts so the browser can use IPv4 if the preferred IPv6 path is slow or unreachable.')
    add('web_tcp hosting_cdn web_tcp','Establish TCP','The IPv6 connection succeeds first. The client uses port 49152 to reach TCP port 443 on the edge. SYN and SYN-ACK establish the initial sequence numbers. The client sends the final ACK before application data.')
    add('web_tls hosting_cdn web_tls','Negotiate TLS 1.3','ClientHello offers www.atlas.example through SNI and h2 through ALPN. The test edge replies with ServerHello, encrypted parameters, its certificate, CertificateVerify and Finished.')
    add('web_trust web_tls','Check the service identity','Validate the chain to the preinstalled private root, the current time, SAN for www.atlas.example, CertificateVerify and Finished. Abort on any error.')
    add('hosting_cdn web_tls web_h2 web_browser','Finish and open stream 1','Send client Finished. Exchange the HTTP/2 connection preface and SETTINGS over the protected channel. Prepare GET /report on the first request stream. Client and edge are the TLS peers.')
    access='access_home access_ont access_drop access_split access_feeder access_olt access_metro o_bng'
    orange='o_agg o_waw o_krk o_ktw o_peer o_mix o_opt'
    fabric='ix_mix ix_lan ix_mx ix_cf hosting_cf hosting_cdn'
    origin='hosting_tier hosting_pni hosting_fra hosting_nginx'
    def back(seq,prev):return ' '.join(list(reversed(seq.split()[:-1]))+[prev])
    add(access,'Carry the GET over FTTH','The browser hands the encrypted HTTP/2 stream to TCP and IPv6. The workstation uses the LAN next hop. The CPE forwards through PPPoE. The PON carries access frames to the OLT and the BNG terminates PPP.',{1:'10GBASE-T'})
    add(orange,'Cross Orange Polska','The BNG forwards native IPv6 through AS5617 to its direct interconnect with AS29535. In this example the IP/MPLS backbone carries the packet through Warsaw, Kraków and Katowice. Native IPv6 bypasses the AFTR.')
    add(fabric,'Reach the lower tier','The router follows a route learned at TPIX. The exchange switches Ethernet frames directly to the peer. The CDN edge decrypts the request and finds no reusable copy of the report.')
    add(origin,'Fetch on a second miss','The upper cache also misses. In this example it opens a separate TLS connection to origin.atlas.example via Frankfurt. The client’s TCP and TLS sessions still end at the first CDN edge.')
    add('hosting_app hosting_sql hosting_app hosting_nginx','Generate the body','NGINX terminates origin TLS. Gunicorn handles the request and queries PostgreSQL using local Unix sockets. Return the rows and construct a public, cacheable response with an ETag.')
    add(back(origin,'hosting_cdn'),'Return through the tiers','Send the origin response to the upper tier and then to the lower tier. Each proxy owns separate connection state. A 60-second freshness lifetime and cache key govern reuse independently of the DNS TTL.')
    add(back(fabric,'o_opt'),'Send 200 OK','The edge sends HTTP/2 HEADERS and DATA on stream 1. The source is now [2001:db8:20::80]:443. This example chooses a mirrored return for readability. Real BGP, ECMP and traffic engineering can select other paths.')
    add(back(orange,'o_bng'),'Route to the subscriber','AS29535 forwards toward AS5617. Deliver the subscriber destination to the BNG using the installed delegated-prefix route. The upstream and downstream forwarding tables are independent.')
    add(back(access,'web_browser'),'Deliver over the PON','Use the downstream session and subscriber VLAN. The CPE forwards to 2001:db8:5100:ab01::23 on the LAN. The host processes TCP, TLS and the HTTP/2 stream. ACK traffic and retransmissions are implicit.',{6:'10GBASE-T'})
    add('web_object web_render','Verify and display','The browser has a complete 200 response on the correct stream. Apply the HTTP cache rules, retain the representation if permitted and render the report.')
    desc='Follow a worked FTTH example from PPPoE login and IPv6 delegation to GET /report over HTTP/2. Two CDN cache misses take the request to NGINX, Gunicorn and PostgreSQL. The example uses private DNS, reserved addresses and a mirrored return path.'
    T('FTTH · sign-in to displayed response',' '.join(stops),desc,phases,hints)
