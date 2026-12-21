"""Add 3GPP control procedures, mobility, inter-PLMN roaming and radio access."""
from evidence import reference

def extend(s):
    def name(k):return 'mob_'+k
    def N(k,x,y,t,u,icon,body,refs,e='standard'):
        s['nodes'].append([name(k),x,y,t,u,icon,e,body,refs])
    def E(a,b,layer,label,body,refs,e='standard',**opts):
        s['edges'].append([name(a),name(b),layer,e,label,body,refs,opts])
    def C(a,b,t,d,r,**opts):E(a,b,'control',t,d,r,both=True,**opts)
    for tag,title,src,desc in [
        ('security','TS 33.501 §6 · 5G authentication and roaming security','133500_133599/133501/18.08.00_60/ts_133501v180800p.pdf','Primary authentication, home and serving network responsibilities and SEPP protection across the PLMN boundary.'),
        ('rrc','TS 38.331 §5.3 · NR RRC procedures','138300_138399/138331/18.06.00_60/ts_138331v180600p.pdf','Connection establishment, RRCSetupComplete with NAS information, reconfiguration and release.'),
        ('ngap','TS 38.413 · NGAP procedures','138400_138499/138413/18.10.00_60/ts_138413v181000p.pdf','Initial UE Message, PDU session resource setup, N2 handover and path switch procedures.'),
        ('sdap','TS 37.324 · SDAP','137300_137399/137324/18.00.00_60/ts_137324v180000p.pdf#page=10','QoS flow to data radio bearer mapping, SDAP entity and QFI handling.')]:
        reference(s,'mob_'+tag,'3GPP via ETSI',title,'https://www.etsi.org/deliver/etsi_ts/'+src,desc)
    # Place the extra roles next to their serving functions without changing the existing cells.
    s['boxes'][-1]=[5,7,3,3,'Inter-PLMN roaming   /   home routing & local breakout','group']
    s['boxes'] += [[0,8,5,1,'Handover, quality of service and traffic accounting','group'],
                   [0,9,5,1,'Subscriber identity, authentication and session policy','group']]
    # Keep explanations in the JSON so each radio leg has one source of text.
    for raw in s['edges']:
        a,b,layer,e,label,d,r=raw[:7]
        if layer=='control':raw.append({'both':True})
        if label=='LTE MCG':raw[4]='LTE leg'
        if label=='NR SCG':raw[4]='NR leg'
        if label in ['N6 lab','RF jumper']:raw[3]='fact'
        if label in ['SGi','N6'] and b in ['mob_eps_ip','mob_sa_ip']:raw[3]='standard'
    for v in s['nodes']:
        if v[0]in ['mob_sa_ip','mob_eps_ip']:
            v[6]='standard'
            v[4]='N6  ·  external DN' if v[0]=='mob_sa_ip'else 'SGi  ·  external PDN'
        if v[0]=='mob_test':v[6]='fact'
        if v[0]in ['mob_vsepp','mob_hsepp']:v[8]+=['mob_security']
        if v[0]=='mob_homeupf':v[4]='H-UPF  ·  N9 in  /  N6 out'
    C('enb','engnb','X2-C','The master eNB requests secondary-node addition and coordinates bearer resources with the en-gNB. X2AP control uses SCTP over IP. X2-U is the separate user-plane leg for the split cases.',['mob_mr',132],id='endc.x2c')
    C('lte','mme','EPS NAS','Logical UE–MME NAS exchange. The actual Attach Request is carried by LTE RRC to the eNB, then inside the S1AP Initial UE Message to the MME. NAS and access-stratum security have separate endpoints.',[132,133])
    C('nr','cuc','RRC','Logical NR RRC termination at the CU-CP. The actual lower-layer air transmission uses the DU and the initial UL RRC message crosses F1-C. A Registration Request is carried as NAS data.',[126,127,'mob_rrc'])
    C('lte','enb','LTE RRC','The UE establishes an RRC connection and sends the initial NAS payload in RRCConnectionSetupComplete. The eNB later configures the radio bearer and forwards NAS messages.',[132,133],id='eps.rrc')
    C('nr','du','NR setup','Random access and initial radio control pass through the DU. The RRC entity at the CU-CP receives the container on F1-C. This is the radio leg, distinct from the user-plane path.',[127,'mob_rrc'],id='sa.setup')
    C('endc','enb','RRC config','The master carries the initial secondary-node configuration on an MCG signalling bearer. This control leg is independent of the eventual PDCP split.',['mob_mr',132],id='endc.rrc')
    E('bbu','enb','admin','Role example','In this LTE example the radio and baseband unit together implement the eNodeB. It schedules radio access and sends subscriber traffic towards the serving gateway.',[68,132,'mob_vogla'],'example')
    E('pge','endc','admin','NSA option','A stadium phone with dual connectivity can use LTE for control and add an NR radio leg for data. The serving network selects the bearer configuration for each session.',['mob_pge','mob_mr'],'example')
    E('lublin','endc','admin','NSA trial','Orange used non-standalone 5G in the Lublin trial. In this architecture LTE controls the connection while NR supplies additional radio capacity.',['mob_lub','mob_mr'],'fact')
    E('opl','fiber','admin','Trial sites','Orange used fibre to carry aggregated radio traffic from its trial sites in Warsaw and Lublin.',[68,134],'fact')
    E('fiber','microwave','admin','Alternative','Fibre and point-to-point radio can both carry traffic from a base station. In Lublin the microwave span provided 3.2 Gb/s shared across services.',[68,134],'fact')
    N('vsmf',5,8,'Visited session manager','V-SMF  ·  N16 / N4','rr','The serving network supports a home-routed session through the V-SMF. It selects and controls a visited UPF and exchanges session information with the home SMF. The visited access and subscriber’s home network can apply different policies.',[128,129])
    N('hsmf',6,8,'Home session manager','H-SMF  ·  home policy','rr','The H-SMF controls the home anchor and handles the home data network and session policy. In the home-routed procedure the two SMFs exchange tunnel endpoints over N16. N16 is a logical reference point and its inter-operator messages pass through SEPPs.',[128,129,'mob_security'])
    N('homedn',7,8,'Home data network','N6  ·  home breakout','wan','The home UPF removes the N9 tunnel header and forwards the inner packet over N6. The DNN and operator policy select an enterprise network or Internet service. The UPF uses the session’s downlink rules to tunnel replies back to the visited network.',[128,129,131])
    N('vamf',5,9,'Mobility manager','Visited AMF · registration','gateway','The visited AMF handles serving access and mobility and arranges authentication against the home network. For a home-routed PDU session it interacts with the visited SMF. The service-based control interface is independent of the N9 user plane.',[128,129,'mob_security'])
    N('lbo',6,9,'Local breakout','Visited SMF + anchor','upf','The visited SMF selects a local anchor UPF when the subscription and roaming agreement allow it. The UPF sends traffic directly to the visited data network over N6, saving the N9 trip home.',[128,129])
    N('vdn',7,9,'Visited data network','N6  ·  local breakout','wan','The visited anchor reaches a local data network over N6. Local breakout can shorten the route to a nearby service. It can also change the address pool, filtering policy and traffic inspection point.',[128,129])
    C('vamf','vsmf','N11','Session-management requests pass from the visited AMF to the visited SMF and responses return through the serving AMF.',[128,129])
    C('vsmf','hsmf','N16','Logical V-SMF to H-SMF service exchange for home routing. It coordinates the two session-control domains. SEPP protection of the inter-PLMN crossing is shown separately.',[128,129,'mob_security'])
    C('vsmf','vsepp','SBI out','The visited SMF sends a request towards the visited SEPP for delivery to the home network. A service communication proxy can route the request within the visited network.',[128,129,'mob_security'])
    C('hsepp','hsmf','SBI in','The home SEPP processes the inter-PLMN exchange and routes the authorised service message to the home side. N32 is between SEPPs, separate from the logical N16 relationship.',[128,129,'mob_security'])
    C('vsmf','iupf','N4 visited','PFCP installs forwarding and reporting rules on the visited UPF. Its user-plane peers are the visited gNB and the home UPF.',[128,129,130])
    C('hsmf','homeupf','N4 home','The home SMF installs N9 and N6 rules on the home UPF using PFCP.',[128,129,130])
    E('homeupf','homedn','data','N6 home','The home UPF forwards the decapsulated packet to the home data network. N9 GTP-U ends at the home anchor.',[128,129,131])
    C('vamf','lbo','N11 local','The visited AMF exchanges session messages with the local session manager for the authorised local-breakout case.',[128,129])
    E('cuu','lbo','data','N3 local','The visited gNB sends the user-plane tunnel to a visited PDU session anchor when the roaming service allows local breakout.',[128,129,131])
    E('lbo','vdn','data','N6 local','Local breakout reaches the visited data network directly from the visited anchor.',[128,129])
    N('target',0,8,'Target base station','gNB · Xn handover','ran','The target gNB reserves radio resources for the incoming handset during Xn handover. Once the handset connects, the target requests an N2 path switch. The same UPF now sends downlink traffic to the new gNB and the old gNB can release its resources.',[126,127,129,'mob_ngap'])
    N('sdap',1,8,'SDAP mapping','QoS flows to radio bearers','app','SDAP maps a QoS flow to a data radio bearer. A QoS flow identifier applies within its PDU session. More than one flow can use the same radio bearer. SDAP header presence depends on the radio configuration.',['mob_sdap',126])
    N('qfi',2,8,'QoS flow','QFI  ·  5QI  ·  ARP','holder','The QoS flow identifier (QFI) selects a flow within the session. The 5QI points to its quality requirements. Allocation and retention priority (ARP) helps decide which flows to admit or retain when resources are scarce. The SMF supplies policy and the radio network assigns resources.',[128,129,'mob_sdap'])
    N('rules',3,8,'PFCP rules','PDR  ·  FAR  ·  QER','rr','Packet detection rules classify traffic. Forwarding action rules select actions such as forwarding and tunnel encapsulation. QoS enforcement rules apply gates or limits. These objects are installed through N4 and remain in the UPF.',[130,128])
    N('usage',4,8,'Usage reporting','URR  ·  report triggers','bill','A usage reporting rule can trigger a report after a volume or time threshold. The UPF sends the measured usage to the SMF over PFCP. The SMF can then request more quota from the charging service.',[130,128,129])
    C('cuc','target','Xn-C','The source prepares a target gNB over Xn. A handover command then reaches the UE through the source radio network. Direct data forwarding, if used, is separate from Xn-C.',[127,129])
    C('target','amf','Path switch','After radio execution, the target gNB sends NGAP Path Switch Request to the AMF, including the new downlink tunnel information.',[129,'mob_ngap'])
    C('target','nr','Target RRC','The UE completes access at the target, following source-cell RRC reconfiguration. This leg is logical radio signalling.',[126,129,'mob_rrc'])
    E('target','psa','data','New N3','Downlink traffic follows the new gNB tunnel after the path switch. There is no UPF relocation in this case.',[129,131])
    E('sdap','cuu','admin','PDCP side','In the split gNB the SDAP and user-plane PDCP functions are in the CU-UP.',[127,'mob_sdap'])
    C('smf','qfi','QoS profile','The session manager derives the QoS profile and flow identifiers using policy and session context. The RAN receives relevant N2 information via the AMF.',[128,129])
    E('qfi','sdap','admin','Mapping','The bearer mapping uses the QoS flow identity within the session. This line describes the mapping and carries no application traffic.',['mob_sdap',128])
    E('rules','psa','admin','Installed','PFCP session rules are applied to packets in the anchor data path.',[130,128])
    E('rules','usage','admin','Usage rule','A packet detection rule can reference multiple usage reporting rules.',[130])
    C('smf','rules','N4 rules','Session establishment and modification supply packet detection, forwarding and QoS enforcement rules to a user-plane function.',[130,129])
    C('usage','smf','PFCP report','The UPF reports measured usage under a configured rule to the session manager. The control object is a logical view of the N4 exchange.',[130,128])
    N('usim',0,9,'USIM profile','Subscriber identity','mobile','The USIM supplies the handset with a subscriber identity and authentication material. When the handset lacks a usable temporary identity, it can send a concealed subscription identifier (SUCI) for the home network to resolve.',['mob_security',128])
    N('arpf',1,9,'Home credentials','UDM  ·  ARPF / SIDF','auth','The home network’s SIDF recovers the subscriber identity from the concealed identifier. The ARPF processes the home authentication credentials. During 5G-AKA, the UDM supplies authentication data to the AUSF, which works with the serving AMF to authenticate the handset.',['mob_security',128,129])
    N('aaa',2,9,'3GPP AAA server','SWm / SWx  ·  EPC','auth','For untrusted Wi-Fi access to the EPC the ePDG uses the 3GPP AAA server over SWm. The server interacts with the HSS over SWx. The example uses GTP-based S2b for the bearer. This is distinct from 5G standalone non-3GPP access.',['mob_wifi'])
    N('policy',3,9,'Session policy','PCF  ·  SM policy','standards','Session management policy associates service requirements, subscription data and policy rules. The PCF advises the SMF, which translates decisions into appropriate controls. Bearer establishment still requires resources in the RAN and UPF.',[128,129])
    N('release',4,9,'Release & cleanup','PDU session lifecycle','assure','The handset asks to release a session through the AMF. The SMF removes the session’s forwarding rules from the UPF, collects any final usage reports and coordinates release of radio resources. The handset can remain registered and use other sessions.',[129,130])
    E('usim','nr','admin','UE profile','The UE uses a subscription credential. This is a local dependency, separate from NAS signalling.',['mob_security',128])
    E('udm','arpf','admin','Home role','The ARPF handles home authentication material. SIDF processing is a distinct home-network function.',['mob_security'])
    C('epdg','aaa','SWm','The ePDG exchanges access authentication and authorisation messages with the 3GPP AAA server.',['mob_wifi'])
    C('aaa','hss','SWx','The 3GPP AAA server accesses HSS subscriber information over SWx.',['mob_wifi'])
    C('epdg','pgwc','S2b-C','GTP-based S2b control establishes the EPC PDN connection. User packets follow the S2b-U bearer.',['mob_wifi','mob_cups'])
    E('pcf','policy','admin','SM policy','The PCF provides policy control decisions for PDU sessions.',[128,129])
    E('smf','release','admin','Release','Deletion of a session requires the SMF to coordinate control-plane and user-plane resources.',[129,130])
