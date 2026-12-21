"""Illustrative standalone 5G packet walks. Each tuple describes one directed span."""

RAN = ('3GPP TS 38.401 · split base station and bearer setup',
       'https://www.etsi.org/deliver/etsi_ts/138400_138499/138401/18.01.00_60/ts_138401v180100p.pdf')
GTP = ('3GPP TS 29.281 · GTP-U tunnel headers and forwarding',
       'https://www.etsi.org/deliver/etsi_TS/129200_129299/129281/18.01.00_60/ts_129281v180100p.pdf')
QOS = ('3GPP TS 38.415 · QoS flow identifiers on N3',
       'https://www.etsi.org/deliver/etsi_ts/138400_138499/138415/18.02.00_60/ts_138415v180200p.pdf')
FCS = 'Ethernet FCS · CRC-32'
CRC = 'NR physical layer · transport block CRC'
RADIO = dict(du=('Radio scheduler', 'mob_du'), up=('Base station · data', 'mob_cuu'),
             anchor=('Session anchor', 'mob_psa'))
IP = dict(du='10.24.0.2', up='10.24.0.3', anchor='10.24.0.4', cp='10.24.0.5',
          amf='10.24.0.6', ausf='10.24.0.7', udm='10.24.0.8', smf='10.24.0.9')


def packet(phase, name, story, hops):
    return dict(phase=phase, name=name, story=story, hops=hops)


def _outer(a, b):
    return f'IPv4 · {IP[a]} → {IP[b]} · TTL 64'


def _eth(a, b, version=4):
    return f'Ethernet · {a} MAC → {b} MAC · 0x' + ('86DD' if version == 6 else '0800')


def _radio(network, transport, payload, sn, down=False, received='', tag=''):
    """The DU terminates RLC. F1-U transports a PDCP PDU, N3 an IP packet."""
    direction = 'DL' if down else 'UL'
    radio = f'NR {direction} · DRB 1 · RLC AM · PDCP SN {sn}'
    f1 = 'UDP 2152 → 2152 · GTP-U G-PDU · F1-U TEID '
    n3 = 'UDP 2152 → 2152 · GTP-U G-PDU · N3 TEID '
    container = f' · {direction} PDU Session Container · QFI 9'
    inner = f'{network} · {transport} · {payload}'
    pdu = f'PDCP SN {sn} · encrypted radio data · inner IP and transport headers hidden'
    if down:
        return [
            ('anchor', 'up', _eth('UPF','CU-UP'), _outer('anchor','up'),
             n3+'0x2001'+container, inner, FCS+tag,
             'The data unit removes N3. It maps flow 9 to radio bearer 1, adds the PDCP sequence number and encrypts the radio data.'),
            ('up', 'du', _eth('CU-UP','DU'), _outer('up','du'), f1+'0x4101',
             pdu, FCS,
             'The radio scheduler removes the F1 tunnel and places the still-protected data in radio blocks for this phone.'),
            ('du', 'ue', radio, 'At handset after PDCP decryption · '+network, transport, payload, CRC+tag, received)
        ]
    return [
        ('ue', 'du', radio, 'IP header inside PDCP ciphertext', 'Protected by radio encryption',
         'Ciphered user data · the central unit will recover the inner packet', CRC,
         'The scheduler checks the radio block and reassembles the bearer data. The IP packet is still hidden by radio encryption.'),
        ('du', 'up', _eth('DU','CU-UP'), _outer('du','up'), f1+'0x3101',
         pdu, FCS,
         'The central unit unwraps F1-U and ends radio encryption at PDCP. It can read the IP header and choose the session tunnel. Any app encryption stays intact.'),
        ('up', 'anchor', _eth('CU-UP','UPF'), _outer('up','anchor'),
         n3+'0x1001'+container, inner, FCS+tag,
         'The user plane function (UPF) matches tunnel 0x1001, checks the subscriber flow and removes the outer IPv4, UDP and GTP headers. It routes the inner packet onto N6.')
    ]


def _whatsapp():
    nodes = dict(ue=('Your iPhone','mob_nr'), **RADIO,
                 n6=('N6 Ethernet','mob_sa_ip'), edge=('Orange mobile','o_mobile'),
                 border=('Orange border','o_arl'), transit=('Arelion transit','transit_arl'),
                 meta=('Meta edge','net_meta'), alt=('Meta return edge','net_return'),
                 service=('WhatsApp service','net_chat'),
                 isp=('Orange fibre','o_bng'), home=('Home router','access_ont'),
                 peer=('Linked desktop','access_home'))
    addresses = dict(ue='2001:db8:5::7', service='2001:db8:9::2', peer='2001:db8:8::4')
    ports = dict(ue=51000, service=443, peer=52000)
    names = dict(anchor='UPF', edge='mobile', border='Orange border', transit='Arelion',
                 meta='Meta edge', alt='Meta return', service='WhatsApp',
                 isp='BNG', home='gateway', peer='desktop')
    sequence = {'ue':10500, 'peer':56000, 'from_ue':40000, 'from_peer':19000}
    pdcp = [31, 82]
    packets = []

    def step(phase, title, action, a, b, size, payload, receive):
        # The service has an independent TCP sequence space per client.
        send = a if a != 'service' else 'from_'+b
        ack = b if b != 'service' else 'from_'+a
        tcp = (f'TCP {ports[a]} → {ports[b]} · ACK · seq {sequence[send]} · '
               f'ack {sequence[ack]} · {size} B')
        sequence[send] += size
        tag = ' · Noise authentication tag inside TCP' if size else ''

        def ip(limit):
            return f'IPv6 · {addresses[a]} → {addresses[b]} · HL {limit}'

        def link(x, y, limit, why, via=None):
            return (x,y,_eth(*(via or (names[x],names[y])),6),ip(limit),tcp,payload,FCS+tag,why)

        if a == 'ue':
            hops = _radio(ip(64),tcp,payload,pdcp[0],tag=tag)
            pdcp[0] += 1
            hops += [
                link('anchor','n6',63,'The UPF has spent one hop. The N6 switch relays this Ethernet frame by its destination MAC address.',('UPF','mobile')),
                link('n6','edge',63,'Orange’s mobile router looks up the destination and forwards the packet towards its Internet border.',('UPF','mobile')),
                link('edge','border',62,'Inside Orange Polska, the TPNET border router selects a route to Meta through Arelion. The router lowers the hop limit and builds a new Ethernet frame.')
            ]
        elif b == 'ue':
            hops = [
                link('service','alt',64,'WhatsApp’s reply reaches a different router inside Meta AS32934. The router selects Arelion for the phone’s prefix.'),
                link('alt','transit',63,'The reply leaves Meta for Arelion AS1299. Arelion selects the route to Orange Polska.'),
                link('transit','border',62,'The reply enters Orange AS5617. Its border router forwards the packet towards the mobile network.'),
                link('border','edge',61,'The mobile router looks up the phone prefix and sends the packet towards the UPF on N6.'),
                link('edge','n6',60,'The Ethernet switch looks up the UPF’s MAC address. Switching leaves the IPv6 hop limit unchanged.',('mobile','UPF')),
                link('n6','anchor',60,'The UPF recognises the phone’s destination prefix and selects its downlink tunnel. It decrements the inner hop limit once and adds GTP-U.',('mobile','UPF'))
            ] + _radio(ip(59),tcp,payload,pdcp[1],True,receive,tag)
            pdcp[1] += 1
        elif a == 'service':
            hops = [
                link('service','meta',64,'The packet uses the desktop’s separate TCP connection. Meta’s edge router looks up the desktop’s home IPv6 prefix.'),
                link('meta','transit',63,'Meta AS32934 hands the packet to Arelion AS1299. Arelion’s next hop for this prefix is Orange Polska.'),
                link('transit','border',62,'The packet enters Orange AS5617. The border router chooses the fibre network serving the desktop.'),
                link('border','isp',61,'Orange’s broadband gateway matches the home prefix to the subscriber’s fibre connection.'),
                link('isp','home',60,'The home router recognises the desktop’s established outbound connection and forwards this inbound packet to the LAN.'),
                link('home','peer',59,receive)
            ]
        else:
            hops = [
                link('peer','home',64,'The home router looks up the chat service’s address, lowers the hop limit to 63 and forwards the packet to its provider.'),
                link('home','isp',63,'Orange’s broadband gateway receives the desktop’s native IPv6 packet and forwards it towards the Internet border.'),
                link('isp','border',62,'Orange’s TPNET router selects Arelion as the next hop towards Meta’s network.')
            ]
        # Both access paths reach the same Orange border in this example.
        if b == 'service':
            hops += [
                link('border','transit',61,'Orange AS5617 hands the packet to Arelion AS1299. Arelion looks up the WhatsApp destination and selects its link to Meta.'),
                link('transit','meta',60,'The packet enters Meta AS32934. Its edge router can forward the packet to WhatsApp using the destination IPv6 address alone. The chat stays encrypted.'),
                link('meta','service',59,receive)
            ]
        packets.append(packet(phase,title,action,hops))

    submit = 'Send the message'
    deliver = 'Reach the desktop'
    confirm = 'Confirm delivery'
    empty = 'No TCP data · acknowledgement only'
    step(submit,'Send the encrypted chat',
         'The 5G session is active and both apps are connected. WhatsApp encrypts “Train at six?” for the linked desktop, then wraps it in a second layer of encryption for the trip to the service.',
         'ue','service',176,'Noise ciphertext · routing envelope and encrypted chat inside',
         'The service receives the TCP bytes. It can open the outer Noise channel to route the envelope. The message inside stays encrypted for the linked desktop.')
    step(submit,'Acknowledge the bytes',
         'The server’s TCP stack sends a cumulative acknowledgement. It can do this before the application finishes processing the message.',
         'service','ue',0,empty,
         'After radio decryption the iPhone can free the acknowledged send buffer. TCP has no way to tell whether the recipient received the chat.')
    step(submit,'Confirm submission',
         'In this example the service confirms it accepted the message. This is the application event behind the single grey check.',
         'service','ue',48,'Noise ciphertext · submission confirmation inside',
         'The iPhone removes radio and channel protection, matches the confirmation to the pending chat and shows one grey check.')
    step(submit,'Acknowledge the confirmation',
         'The phone acknowledges the 48 bytes containing the confirmation. The message itself is still in transit to the recipient.',
         'ue','service',0,empty,
         'The service sees ACK 40048 on the sender’s connection. The recipient’s connection has its own independent counters.')
    step(deliver,'Forward a separate copy',
         'The service writes the still-encrypted message to the recipient’s active desktop connection. Its own channel protection changes. The end-to-end ciphertext stays intact.',
         'service','peer',184,'New Noise ciphertext · same end-to-end encrypted message inside',
         'The desktop receives the bytes for its existing connection. It can remove the channel protection and use its own device session to authenticate and decrypt the message.')
    step(deliver,'Acknowledge the desktop bytes',
         'The desktop TCP stack tells the service how many bytes arrived. Delivery to WhatsApp is a separate application event.',
         'peer','service',0,empty,
         'The server can stop retransmitting these bytes. A TCP acknowledgement alone cannot trigger the sender’s second check.')
    step(deliver,'Report delivery',
         'WhatsApp on the desktop accepts the chat and sends a delivery receipt. The conversation can still be unopened.',
         'peer','service',56,'Noise ciphertext · delivery receipt inside',
         'The service receives the receipt for the message and can relay the delivery state to the sender on a different connection.')
    step(deliver,'Acknowledge the receipt bytes',
         'The service completes this part of the desktop TCP exchange.',
         'service','peer',0,empty,
         'The desktop sees that the receipt bytes reached the service. These TCP counters never cross over to the iPhone connection.')
    step(confirm,'Show two grey checks',
         'The service transmits the delivery update through the iPhone’s existing channel. The primary recipient phone can stay offline.',
         'service','ue',64,'Noise ciphertext · delivery update inside',
         'The iPhone removes radio and channel protection, matches the update and displays two grey checks. A read receipt would require its own app event.')
    step(confirm,'Acknowledge the update',
         'The iPhone confirms receipt of the final 64 transport bytes. Both connections stay ready for another message.',
         'ue','service',0,empty,
         'The service sees ACK 40112. There are no outstanding bytes in this example. No read event has occurred.')
    return dict(
        id='whatsapp-5g', title='Send a WhatsApp message from an iPhone', category='Mobile',
        intro='You tap Send on a 5G iPhone. Follow the encrypted chat from Orange through Arelion to Meta, then see WhatsApp deliver a copy to a friend’s linked desktop.',
        assumptions=(
            'Both devices use Orange Polska in this example. The iPhone has an active standalone 5G session and the desktop uses fibre. Your friend’s phone is offline. '
            'Both apps already have keys and open Noise channels. The UPF routes at N6.\n\n'
            'A public DNS lookup for g.whatsapp.net on 21 Dec 2026 returned an address in 2a03:2880:f32e::/48. '
            'Separate RIPE RIS snapshots show Arelion AS1299 next to Meta AS32934 and Orange TPNET AS5617. '
            'We infer one possible route. The snapshots cannot establish the path of a particular chat.\n\n'
            'The addresses in the animation, TCP port 443, sizes, receipt timing and return router are examples. '
            'Each router represents one IP hop here. Ethernet links simplify the carrier backbones and fibre access.'),
        outcome='The linked desktop received the chat. The two grey checks can appear while your friend’s phone is offline. Reading the chat is a separate event.',
        sources=[
            ('PeeringDB · Meta AS32934 and WhatsApp', 'https://www.peeringdb.com/asn/32934'),
            ('Orange Polska · TPNET and Arelion transit', 'https://hurt-orange.pl/operatorzy-krajowi/uslugi/dostep-do-internetu/internet-world/'),
            ('WhatsApp · chat proxy destination', 'https://github.com/whatsapp/proxy/blob/main/FAQ.md'),
            ('Google Public DNS · current IPv6 answer can vary', 'https://dns.google/resolve?name=g.whatsapp.net&type=AAAA'),
            ('RIPE RIS · routes to Meta on 19 Dec 2026', 'https://stat.ripe.net/data/bgp-state/data.json?resource=2a03:2880:f32e::/48&timestamp=2026-12-19T08:00:00'),
            ('RIPE RIS · routes to Orange on 19 Dec 2026', 'https://stat.ripe.net/data/bgp-state/data.json?resource=2a01:1000::/21&timestamp=2026-12-19T08:00:00'),
            ('RFC 8200 · IPv6 hop limit', 'https://www.rfc-editor.org/rfc/rfc8200'),
            ('Meta · device-specific encrypted copies', 'https://engineering.fb.com/2021/07/14/security/whatsapp-multi-device/'),
            ('Meta · Signal and the Noise chat channel', 'https://engineering.fb.com/2024/03/06/security/whatsapp-messenger-messaging-interoperability-eu/'),
            ('WhatsApp · sent, delivered and read indicators', 'https://faq.whatsapp.com/665923838265756/'),
            ('RFC 9293 · TCP sequence and acknowledgement numbers', 'https://www.rfc-editor.org/rfc/rfc9293'),
            RAN,GTP,QOS],nodes=nodes,packets=packets)


def _attach():
    nodes = dict(ue=('Your 5G phone','mob_nr'), **RADIO,
                 cp=('Base station · control','mob_cuc'), amf=('Access manager','mob_amf'),
                 ausf=('Authentication service','mob_ausf'), udm=('Home subscriber data','mob_udm'),
                 smf=('Session manager','mob_smf'), test=('Test server','mob_test'))
    packets = []
    phase = 'Find the cell'

    def send(title, story, *hops):
        packets.append(packet(phase,title,story,list(hops)))

    def air(direction, frame, body, why, integrity=''):
        a,b = ('ue','du') if direction=='UL' else ('du','ue')
        return (a,b,f'NR {direction} · {frame}','Radio control · no subscriber IP header',
                'No TCP or UDP on this air interface',body,CRC+integrity,why)

    def signal(a,b,body,why):
        for x,y,interface,left,right in [
            ('du','cp','F1-C · F1AP',49152,38472), ('cp','amf','N2 · NGAP',49153,38412),
            ('cp','up','E1 · E1AP',49154,38462)
        ]:
            if {x,y}=={a,b}:
                if x!=a:
                    left,right=right,left
                return (a,b,_eth(a,b),_outer(a,b),f'SCTP DATA · {left} → {right} · {interface}',
                        body,FCS+' · SCTP CRC-32C in header',why)
        raise ValueError((a,b))

    def api(a,b,interface,title,action,request,on_request,answer,on_answer,stream=1):
        # One HTTP/2 request on a pre-established service connection and its response.
        p = 53000 + int(IP[a].split('.')[-1])*10 + int(IP[b].split('.')[-1])
        for x,y,ports,body,why,label,intro in [
            (a,b,f'{p} → 443',request,on_request,title,action),
            (b,a,f'443 → {p}',answer,on_answer,title+' · reply',
             nodes[b][0]+' answers the same HTTP/2 request over the protected service connection.')
        ]:
            send(label,intro,(x,y,_eth(x,y),_outer(x,y),f'TCP {ports} · TLS 1.3 · HTTP/2 stream {stream}',
                f'{interface} · TLS ciphertext · endpoints see {body}',FCS+' · TLS record tag',why))

    def uplink(title,story,nas,why,setup=False,secured=False):
        rrc = 'RRCSetupComplete' if setup else 'ULInformationTransfer'
        ngap = 'Initial UE Message' if setup else 'Uplink NAS Transport'
        srb = 'SRB2' if secured else 'SRB1'
        state = 'PDCP ciphertext' if secured else rrc+' · '+nas
        send(title, story,
            air('UL',srb+' · RLC AM',state,'The scheduler reassembles the radio signalling and hands it to the base station control unit.',
                ' · PDCP MAC-I' if secured else ''),
            signal('du','cp','UL RRC Message Transfer · '+state,
                'The control unit terminates the radio protocol. It passes the enclosed phone-to-core signalling (NAS) on to the access manager.'),
            signal('cp','amf',ngap+' · '+nas,why))

    def downlink(title,story,nas,why):
        send(title,story,
            signal('amf','cp','Downlink NAS Transport · '+nas,
                'The base station places the core message in a radio control container. It does not answer on the phone’s behalf.'),
            signal('cp','du','DL RRC Message Transfer · DLInformationTransfer · '+nas,
                'The scheduler looks up the signalling bearer and obtains downlink radio resources.'),
            air('DL','SRB1 · RLC AM','DLInformationTransfer · '+nas,why))

    def rrc_exchange(title,story,body,why):
        send(title,story,
             signal('cp','du','DL RRC Message Transfer · protected RRCReconfiguration',
                    'The scheduler delivers the control unit’s protected reconfiguration on bearer SRB1.'),
             air('DL','SRB1 · RLC AM','PDCP ciphertext · phone opens '+body,why,' · PDCP MAC-I'))
        send('Confirm the radio change','The phone confirms that it applied the configuration.',
             air('UL','SRB1 · RLC AM','PDCP ciphertext · RRCReconfigurationComplete',
                 'The scheduler passes the protected reply to the central control unit.',' · PDCP MAC-I'),
             signal('du','cp','UL RRC Message Transfer · protected RRCReconfigurationComplete',
                    'The central unit checks radio integrity and matches the reply to its configuration transaction.'))

    def pfcp(modify=False):
        seq = 72 if modify else 71
        seid = '0xa1' if modify else '0'
        op = 'Modification' if modify else 'Establishment'
        request = ('Update downlink FAR · create GTP-U to 10.24.0.3 · TEID 0x2001'
                   if modify else 'CP F-SEID 0xc1 · request UPF tunnel · match 10.45.1.2 · forward uplink to N6')
        answer = 'Accepted' if modify else 'Accepted · UP F-SEID 0xa1 · uplink F-TEID 10.24.0.4 / 0x1001'
        send('Install the return path' if modify else 'Program the user plane',
             'The session manager tells the anchor how to wrap traffic for this phone.' if modify else
             'The session manager assigns a private IPv4 address and asks the anchor to create packet detection and forwarding rules.',
             ('smf','anchor',_eth('SMF','UPF'),_outer('smf','anchor'),f'UDP 8805 → 8805 · PFCP SEID {seid} · seq {seq}',
              f'N4 Session {op} Request · '+request,FCS,
              'The anchor installs the downlink forwarding rule. The two directions have different tunnel identifiers.' if modify else
              'The anchor creates a session and allocates an uplink tunnel. It still needs the base station’s return tunnel address.'))
        send('Confirm the forwarding rules','The anchor acknowledges the rule change with the same PFCP sequence number.',
             ('anchor','smf',_eth('UPF','SMF'),_outer('anchor','smf'),f'UDP 8805 → 8805 · PFCP SEID 0xc1 · seq {seq}',
              f'N4 Session {op} Response · '+answer,FCS,
              'The session manager can report a working return path.' if modify else
              'The manager learns where the base station should send user packets. It passes that tunnel endpoint to radio control.'))

    send('Request radio time',
         'You turn off airplane mode. The phone synchronises with a standalone 5G cell, reads its broadcast settings and chooses a random access opportunity.',
         ('ue','du','NR · PRACH preamble 11','No IP packet','No transport header',
          'Random access signal · Msg1','Physical preamble · no transport block CRC',
          'The receiver detects the preamble and estimates the timing correction needed for the phone’s transmissions.'))
    send('Grant an uplink slot','The cell gives this attempt an initial uplink allocation.',
         air('DL','PDSCH · random access response','Msg2 · RAPID 11 · timing advance · UL grant · temporary C-RNTI 0x4321',
             'The phone finds its preamble number, aligns its timing and uses the assigned radio resources.'))
    send('Request a signalling connection','The phone asks for a radio resource control (RRC) connection to start signalling.',
         air('UL','CCCH · SRB0','Msg3 · RRCSetupRequest · randomValue · mo-Signalling',
             'The distributed unit identifies the request and tells the central unit which temporary radio identity it assigned.'),
         signal('du','cp','Initial UL RRC Message Transfer · RRCSetupRequest · C-RNTI 0x4321',
                'The control unit admits the phone and selects a configuration for signalling bearer 1.'))
    send('Resolve contention','The network returns the selected configuration and confirms which phone won this random access attempt.',
         signal('cp','du','DL RRC Message Transfer · RRCSetup · transaction 0',
                'The distributed unit prepares the dedicated signalling channel.'),
         air('DL','CCCH · SRB0','Msg4 · MAC contention resolution identity · RRCSetup · SRB1',
             'The phone recognises its identity and activates signalling bearer 1. It still has no data address.'))

    phase = 'Authenticate'
    uplink('Ask to register','The phone has no valid temporary identity. It encloses a concealed subscription identifier in its radio setup confirmation.',
           'Registration Request · initial · SUCI · UE security capabilities',
           'The mobility manager (AMF) selects the home authentication service. The concealed identifier avoids exposing the permanent subscriber number.',setup=True)
    # The AUSF must obtain a home vector before returning its challenge to the AMF.
    api('amf','ausf','N12','Request authentication','The access manager asks the authentication service (AUSF) to authenticate this subscriber.',
        'POST UE authentication · SUCI · serving network name','The authentication service checks the serving network and requests fresh challenge material.',
        '201 · 5G-AKA · RAND, AUTN, HXRES*','The access manager saves the expected response hash and sends the challenge to the phone.')
    challenge = packets.pop()
    api('ausf','udm','N13','Get a fresh challenge','The home subscription service can recover the permanent identity and consult its credential function.',
        'POST generate authentication data · SUCI','Home functions recover the subscriber identity and generate a fresh authentication vector.',
        '200 · home vector · RAND, AUTN, XRES*, K_AUSF · SUPI',
        'The authentication service retains the expected response and prepares a challenge with a comparison hash for the access manager.')
    packets.append(challenge)
    downlink('Challenge the phone','The network sends a fresh challenge and proof that its home authentication system participated.',
             'Authentication Request · RAND, AUTN, ngKSI, ABBA',
             'The SIM checks the network proof and freshness. The phone computes a response using the SIM’s result. The long-term secret stays in the SIM and home system.')
    uplink('Prove the subscription','The phone sends the response for this challenge.',
           'Authentication Response · RES*','The access manager compares the response hash with HXRES*. The home service must still verify the full response.')
    api('amf','ausf','N12','Confirm the answer','The access manager submits the response for final verification.',
        'PUT 5G-AKA confirmation · RES*','The home authentication service compares RES* with the expected XRES* and records success.',
        '200 · success · SUPI and serving security context','The AMF now has authenticated subscriber context and can activate signalling protection.',3)
    downlink('Protect core signalling','The AMF selects algorithms for the phone-to-core signalling layer.',
             'Integrity-protected NAS Security Mode Command · NEA2 · NIA2',
             'The phone verifies the command and its replayed capabilities before using the selected NAS protection.')
    uplink('Confirm core security','The phone sends its first protected confirmation.',
           'Protected NAS · Security Mode Complete · registration container inside',
           'The AMF verifies integrity and opens the confirmation. It can now trust the enclosed initial request.')
    phase = 'Finish registration'
    api('amf','udm','N8','Record the serving network','The AMF records its responsibility for this phone at the home subscriber service.',
        'PUT AMF 3GPP access registration','The home network stores the serving AMF for this access.',
        '201 · AMF registration created','The AMF can obtain the subscription and permitted access settings.')
    api('amf','udm','N8','Check access rights','The access manager retrieves the subscriber’s mobility profile.',
        'GET access and mobility data','The subscription service selects this customer’s allowed services.',
        '200 · subscribed slices and access restrictions','The AMF applies the allowed slice and prepares a temporary identity for the phone.',3)
    send('Prepare the radio context','The AMF requests radio security and supplies the encrypted registration acceptance for delivery after activation.',
         signal('amf','cp','Initial Context Setup Request · UE security context · protected Registration Accept',
                'The central control unit prepares separate radio keys and stages the NAS message.'))
    send('Activate radio protection','The radio control unit selects the security settings for this cell.',
         signal('cp','du','UE Context Setup Request · SRB configuration · SecurityModeCommand',
                'The scheduler creates the local radio context and transmits the control unit’s command.'),
         air('DL','SRB1 · RLC AM','RRC SecurityModeCommand · NEA2 · NIA2',
             'The phone checks integrity before enabling radio protection. This layer ends at the base station.',' · PDCP MAC-I'))
    send('Confirm the local context','The scheduler reports its local setup result.',
         signal('du','cp','UE Context Setup Response · admitted signalling resources',
                'The control unit waits for the phone to confirm radio security.'))
    send('Confirm radio security','The phone returns an integrity-protected radio control response.',
         air('UL','SRB1 · RLC AM','RRC SecurityModeComplete','The scheduler passes the control response onward.',' · PDCP MAC-I'),
         signal('du','cp','UL RRC Message Transfer · SecurityModeComplete',
                'The control unit verifies the response. It can send encrypted radio control messages.'))
    rrc_exchange('Deliver the registration','Protected radio signalling now carries the core’s registration decision to the phone.',
                 'RRCReconfiguration · SRB2 · protected NAS Registration Accept',
                 'The phone opens both protections, stores the new temporary 5G identity and configures a second signalling bearer.')
    send('Report initial setup','The base station confirms that the radio context is ready.',
         signal('cp','amf','Initial Context Setup Response · radio context ready',
                'The AMF knows the base station accepted the radio context. The subscriber still needs a data session.'))
    uplink('Confirm the new identity','The phone acknowledges its new temporary identity to the AMF.',
           'Protected NAS · Registration Complete','The AMF records registration completion. No application packet has crossed the network yet.',secured=True)

    phase = 'Open a data session'
    uplink('Ask for an IPv4 session','The phone requests an IP connection to the test network.',
           'Protected UL NAS Transport · DNN lab · PDU session 1 · IPv4',
           'The AMF selects a session manager for the requested data network and forwards the session management container.',secured=True)
    api('amf','smf','N11','Create the session context','The session manager (SMF) will choose an address and user plane function for this data network.',
        'POST SM contexts · PDU session 1 · DNN lab','The session manager checks subscription permissions before accepting this request.',
        '201 · SM context created · session 1','The AMF keeps the session reference. The SMF continues configuring the forwarding path.')
    created = packets.pop()
    api('smf','udm','N10','Check the data plan','The SMF asks the home network which session types the subscriber may use.',
        'GET session management data · DNN lab','The subscription service looks up the selected data network and slice.',
        '200 · IPv4 permitted · default QoS profile','The SMF accepts the request and applies local policy for this test network.')
    packets.append(created)
    pfcp()
    api('smf','amf','N11','Request radio resources','The SMF supplies a session acceptance for the phone and separate tunnel information for the base station.',
        'POST N1/N2 transfer · session 1 · UPF tunnel · QoS flow 9','The AMF can reach the connected phone through its serving base station.',
        '200 · transfer initiated','The SMF waits for the base station to supply its downlink tunnel endpoint.')
    phase = 'Connect the bearer'
    send('Deliver the tunnel details','The access manager asks the serving base station to connect the session to a data bearer.',
         signal('amf','cp','PDU Session Resource Setup Request · N3 uplink 0x1001 · QFI 9 · NAS accept',
                'The central control unit plans radio bearer 1 and asks its data unit for tunnel endpoints.'))
    for a,b,title,body,why in [
        ('cp','up','Request the data bearer','Bearer Context Setup Request · DRB 1 · QFI 9 · UPF 10.24.0.4 / 0x1001',
         'The data unit stores the UPF destination, creates the flow mapping and allocates its local receive tunnels.'),
        ('up','cp','Return the local endpoints','Bearer Context Setup Response · N3 DL 0x2001 · F1-U UL 0x3101',
         'Control learns where the scheduler must send uplink data and where the core must send downlink data.'),
        ('cp','du','Configure the scheduler','UE Context Modification Request · DRB 1 · F1-U UL 10.24.0.3 / 0x3101',
         'The scheduler assigns radio resources and allocates a receiving tunnel for downlink data.'),
        ('du','cp','Return the radio endpoint','UE Context Modification Response · F1-U DL 10.24.0.2 / 0x4101',
         'The control unit now knows how to send radio-bound packets to the scheduler.'),
        ('cp','up','Complete the local tunnel','Bearer Context Modification Request · F1-U DL 10.24.0.2 / 0x4101',
         'The data unit adds the scheduler’s tunnel identifier to its downlink forwarding context.'),
        ('up','cp','Confirm the bearer','Bearer Context Modification Response · DRB 1 ready',
         'The base station is ready to tell the phone which data bearer to use.')
    ]:
        send(title,{
            ('cp','up'):'Control tells the data unit where to send the phone’s traffic.' if 'Setup' in body else
                         'Control passes the scheduler’s return address to the data unit.',
            ('up','cp'):'The data unit allocates a separate receive identifier for each tunnel.' if 'Setup' in body else
                         'Both directions of the local radio path are now configured.',
            ('cp','du'):'The scheduler learns where to forward data arriving from the phone.',
            ('du','cp'):'The scheduler allocates its own identifier for packets travelling towards the phone.'
        }[a,b],signal(a,b,body,why))
    rrc_exchange('Assign the phone address','The radio configuration and encrypted session acceptance arrive in the same transfer.',
                 'RRCReconfiguration · DRB 1 · NAS PDU Session Establishment Accept · 10.45.1.2',
                 'The phone configures IPv4 address 10.45.1.2 and maps its default flow to radio bearer 1.')
    send('Send the return endpoint','The base station reports the tunnel where its data unit will receive downlink traffic.',
         signal('cp','amf','PDU Session Resource Setup Response · N3 DL 10.24.0.3 / 0x2001',
                'The access manager passes the base station’s endpoint to the session manager.'))
    api('amf','smf','N11','Update the session','The session manager must configure the return path at the anchor.',
        'POST update SM context · session 1 · N2 response','The SMF extracts the downlink tunnel identifier and address.',
        '204 · context updated','The access manager now has confirmation of both forwarding directions.',3)
    updated = packets.pop()
    pfcp(True)
    packets.append(updated)

    phase = 'Test the connection'
    payload = 'ICMP data · 32 test bytes'
    request = 'ICMP Echo Request · type 8 · code 0 · ID 42 · seq 1'
    reply = 'ICMP Echo Reply · type 0 · code 0 · ID 42 · seq 1'
    outgoing = 'IPv4 · 10.45.1.2 → 10.53.1.1 · TTL '
    incoming = 'IPv4 · 10.53.1.1 → 10.45.1.2 · TTL '
    send('Send the first ping','You run a ping to the test server’s numeric address. The data bearer now carries an ordinary IPv4 packet.',
         *_radio(outgoing+'64',request,payload,0),
         ('anchor','test',_eth('UPF','test server'),outgoing+'63',request,payload,FCS,
          'The server accepts the echo request. It copies the identifier, sequence and data into a new reply with its own starting TTL and checksum.'))
    send('Receive the echo','The server has a route to the phone’s private address through the anchor. The return packet uses a different tunnel from the request.',
         ('test','anchor',_eth('test server','UPF'),incoming+'64',reply,payload,FCS,
          'The UPF matches 10.45.1.2 to session 1, decrements TTL and applies the new downlink rule for tunnel 0x2001.'),
         *_radio(incoming+'63',reply,payload,0,True,
                 'The phone removes radio protection and matches ID 42, sequence 1 and the test bytes. It can now report the round-trip time.'))
    return dict(
        id='5g-registration', title='Reconnect to 5G after airplane mode', category='Mobile',
        intro='You switch off airplane mode, enable cellular data and ping a test server. What has to happen before the first reply can reach your phone?',
        assumptions='A fresh, non-roaming 5G standalone registration uses 5G-AKA, a split base station, one routing UPF and local session policy. The test server sits on the private data network behind the UPF. Registration and the ping stay within this deployment. Core links and associations are ready. Addresses and IDs are examples. Each control step tracks a message, condensing radio scheduling, segmentation, lower-layer ACKs and ancillary subscription updates. Protected fields show the endpoint view.',
        outcome='The phone registered, obtained an IPv4 address and received an echo reply over a new bearer. This tests the route to the lab server. Other destinations may follow different policies.',
        sources=[
            ('3GPP TS 23.502 · registration and PDU sessions, §§4.2.2 and 4.3.2',
             'https://www.etsi.org/deliver/etsi_ts/123500_123599/123502/18.07.00_60/ts_123502v180700p.pdf'),
            ('3GPP TS 33.501 · 5G-AKA, §6.1.3.2',
             'https://www.etsi.org/deliver/etsi_ts/133500_133599/133501/18.08.00_60/ts_133501v180800p.pdf'),
            ('3GPP TS 29.244 · PFCP session messages',
             'https://www.etsi.org/deliver/etsi_ts/129200_129299/129244/16.13.00_60/ts_129244v161300p.pdf'),
            ('3GPP TS 23.501 · UPF and N6 data network',
             'https://www.etsi.org/deliver/etsi_ts/123500_123599/123501/18.05.00_60/ts_123501v180500p.pdf'),
            RAN,GTP,QOS,('RFC 792 · ICMP echo exchange','https://datatracker.ietf.org/doc/html/rfc792')],
        nodes=nodes,packets=packets)


def stories():
    return [_whatsapp(), _attach()]
