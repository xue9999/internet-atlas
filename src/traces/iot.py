"""One device controlled through a broker, another directly on a local link."""


def _rfc(title, number):
    return f'{title} · RFC {number}', f'https://www.rfc-editor.org/rfc/rfc{number}'


_TLS = _rfc('TLS 1.3 handshakes and records', 8446)
_TCP = _rfc('TCP sequence numbers and acknowledgements', 9293)
_ETH = 'Ethernet FCS · CRC-32'
_TAG = ' · TLS AES-GCM tag 16 B'


def _tcp(up, local, remote, numbers, size, flags='ACK'):
    """Advance the sending side only. A SYN occupies one sequence number."""
    sender, peer = (0, 1) if up else (1, 0)
    ports = (local, remote) if up else (remote, local)
    ack = f' · ack {numbers[peer]}' if 'ACK' in flags else ''
    result = f'TCP {ports[0]} → {ports[1]} · {flags} · seq {numbers[sender]}{ack} · {size} B'
    numbers[sender] += size + int('SYN' in flags)
    return result


def _ip(src, dst, ttl):
    return f'IPv4 · {src} → {dst} · TTL {ttl}'


def _remote():
    # Uplink order. A subscriber IP router decrements TTL once when forwarding.
    # Neither a GTP tunnel switch nor an optical bridge routes the inner packet.
    phone = 'phone cell serving packet cgn edge broker'.split()
    fixed = 'plug home olt bng broker'.split()
    routes = {'phone': phone, 'plug': fixed}
    routers = {'packet', 'cgn', 'edge', 'bng', 'home'}
    addresses = {'phone': ('100.64.10.24', 51432, '198.51.100.10', 44001),
                 'plug': ('192.168.10.52', 49620, '203.0.113.17', 61020)}
    broker = '192.0.2.80'
    seq = {'phone': [4101, 8201], 'plug': [3061, 5091]}
    interfaces = {'cell':'eNodeB', 'serving':'S-GW', 'packet':'P-GW', 'cgn':'CGN',
                  'edge':'edge router', 'broker':'broker', 'bng':'BNG'}
    tunnels = {
        ('cell', 'serving'): ('S1-U', '10.0.1.1', '10.0.1.2', '0x0011'),
        ('serving', 'packet'): ('S5-U', '10.0.2.1', '10.0.2.2', '0x0021'),
        ('packet', 'serving'): ('S5-U', '10.0.2.2', '10.0.2.1', '0x0022'),
        ('serving', 'cell'): ('S1-U', '10.0.1.2', '10.0.1.1', '0x0012'),
    }
    # The receiver explains the next operation, including the NAT boundary.
    processing = {
        ('phone', 'cell'): 'The base station removes radio protection and wraps the phone’s IP packet in the uplink S1-U tunnel. The app’s TLS protection survives.',
        ('cell', 'serving'): 'The serving gateway looks up the incoming tunnel ID and builds a new S5-U header. The phone’s inner IP packet has not taken a routed hop.',
        ('serving', 'packet'): 'The packet gateway removes GTP-U and routes the inner IPv4 packet through SGi. The subscriber IP and TCP headers remain readable. TLS still hides the application data.',
        ('packet', 'cgn'): 'Carrier NAT maps 100.64.10.24 port 51432 to 198.51.100.10 port 44001. It updates the IP and TCP checksums.',
        ('cgn', 'edge'): 'Orange AS5617 routes the translated packet towards Amazon AS16509. The MQTT topic stays encrypted.',
        ('broker', 'edge'): 'The reply from AWS reaches Orange AS5617. Its edge router forwards the packet for 198.51.100.10 to the carrier’s address translator.',
        ('edge', 'cgn'): 'The open TCP mapping turns destination port 44001 back into 100.64.10.24 port 51432. The translator fixes both checksums.',
        ('cgn', 'packet'): 'The packet gateway finds the phone’s bearer, routes the packet and adds the serving gateway’s downlink S5-U tunnel ID.',
        ('packet', 'serving'): 'The serving gateway replaces the outer tunnel with the S1-U tunnel to the current cell. Downlink tunnel IDs differ from uplink IDs.',
        ('serving', 'cell'): 'The base station removes the tunnel header and protects the subscriber packet on the radio bearer.',
        ('plug', 'home'): 'The home gateway removes Wi-Fi protection. It maps the plug’s source 192.168.10.52 port 49620 to 203.0.113.17 port 61020 and adjusts checksums.',
        ('home', 'olt'): 'The line terminal extracts the Ethernet frame from its optical channel and bridges it onto the subscriber VLAN. IP TTL stays unchanged.',
        ('olt', 'bng'): 'The INEA gateway recognises the subscriber circuit and routes the packet from AS13110 towards Amazon AS16509.',
        ('broker', 'bng'): 'The reply from AWS reaches INEA AS13110. Its broadband gateway selects the subscriber line for 203.0.113.17 and forwards the frame towards the home router.',
        ('bng', 'olt'): 'The line terminal maps the subscriber VLAN to the home’s GPON channel. It bridges the Ethernet traffic without changing the IP addresses.',
        ('olt', 'home'): 'The router matches the broker’s reply to the existing outbound session. It rewrites the destination to 192.168.10.52 port 49620 and fixes checksums.',
    }
    packets = []

    def send(client, up, phase, name, story, message, length, action):
        # One MQTT packet per unpadded TLS 1.3 record. The ACK-only segments
        # omit a record. NAT changes ports, never the endpoints' sequence space.
        size = length + 5 + 1 + 16 if length else 0
        local, port, public, mapped = addresses[client]
        tcp = _tcp(up, port, 8883, seq[client], size)
        route = routes[client][::1 if up else -1]
        nat = 'cgn' if client == 'phone' else 'home'
        ttl, translated = 64, not up
        hops = []
        for a,b in zip(route, route[1:]):
            if a in routers:
                ttl -= 1
            # The broker span shows the receiving link after six example routers.
            if 'broker' in (a,b):
                ttl -= 6
            if a == nat:
                translated = up
            addr = public if translated else local
            ip = _ip(addr, broker, ttl) if up else _ip(broker, addr, ttl)
            transport = tcp.replace(str(port), str(mapped), 1) if translated else tcp
            link = 'Ethernet · ' + interfaces.get(a, a) + ' MAC → ' + interfaces.get(b, b) + ' MAC · 0x0800'
            integrity = _ETH
            if (a,b) in tunnels:
                label, src, dst, teid = tunnels[a,b]
                ip = f'Outer IPv4 · {src} → {dst} · TTL 64 · Inner {ip}'
                transport = f'{label} · UDP 2152 → 2152 · GTP-U G-PDU · TEID {teid} · {transport}'
            elif 'phone' in (a,b):
                link = 'LTE-Uu · DRB 3 · PDCP ciphering · RLC AM · ' + ('uplink' if up else 'downlink')
                integrity = 'LTE transport block CRC'
            elif 'plug' in (a,b):
                link = '802.11 · CCMP · ' + ('To DS · plug → gateway AP' if up else 'From DS · gateway AP → plug')
                integrity = 'Wi-Fi CCMP MIC · frame FCS'
            elif 'home' in (a,b):
                link = 'GPON · GEM Port-ID 312 · IPoE · ' + ('home → BNG' if up else 'BNG → home')
                integrity = 'GEM header error control · Ethernet FCS'
            elif 'olt' in (a,b):
                link = '802.1Q · VLAN 312 · ' + ('home MAC → BNG MAC' if up else 'BNG MAC → home MAC')
            elif 'broker' in (a,b):
                link = 'Last Ethernet link · previous router MAC → ' + interfaces[b] + ' MAC · 0x0800'
            if length:
                payload = f'TLS 1.3 · {size} B encrypted record'
                integrity += _TAG
                if b == route[-1]:
                    payload += ' · Receiver decrypts MQTT 5 · ' + message
            else:
                payload = 'TCP acknowledgement only · no TLS record'
            why = action if b == route[-1] else processing[a,b]
            if b == 'broker':
                why = 'The packet reaches Amazon AS16509. ' + why
            if not length and (a,b) in {('phone','cell'), ('serving','packet'), ('cgn','edge')}:
                why = why.split('. ',1)[0] + '.'
            hops.append((a,b,link,ip,transport,payload,integrity,why))
        packets.append(dict(phase=phase, name=name, story=story, hops=hops))

    def publish(client, up, phase, name, story, number, topic, body, action):
        # MQTT 5, short Remaining Length, QoS 1, no properties, no topic alias.
        length = 2 + 2 + len(topic.encode()) + 2 + 1 + len(body.encode())
        assert length - 2 < 128
        send(client, up, phase, name, story,
             f'PUBLISH · QoS 1 · ID {number} · {topic} · {body}', length, action)

    def ack(client, up, phase, name, story, number, action):
        # A success PUBACK can omit the reason code and property length.
        send(client, up, phase, name, story, f'PUBACK · ID {number} · success', 4, action)

    command = '{"id":42,"power":"on"}'
    report = '{"id":42,"relay":"closed"}'
    phase = 'Reach the plug'
    send('plug', True, phase, 'Keep a path open',
         'Before you tap, the plug sends a keepalive over INEA fibre to a message relay, called a broker, on AWS. The plug opened this connection from inside your home.',
         'PINGREQ', 2, 'The broker checks the TLS record and reads the plug’s keepalive. It can read application messages because this encrypted connection ends here.')
    send('plug', False, phase, 'Check the return path',
         'The broker replies inside that same connection. No port forwarding rule is needed at home.',
         'PINGRESP', 2, 'The plug receives the keepalive reply. Its existing subscription to flat/plug/set can now carry a remote command.')
    send('plug', True, phase, 'Acknowledge the bytes',
         'The plug’s TCP stack confirms the reply has arrived. The connection stays open.',
         '', 0, 'TCP can retire the acknowledged bytes. This segment carries no MQTT command.')
    phase = 'Send the command'
    publish('phone', True, phase, 'Tap On over LTE',
            'Your phone publishes command 42 over Orange LTE to the AWS broker. “Set power on” requests the same state even if the command arrives twice.',
            17, 'flat/plug/set', command,
            'The broker decrypts the message, checks that this user can control the plug and matches the topic to the plug’s subscription.')
    ack('phone', False, phase, 'Confirm broker receipt',
        'The broker accepts responsibility for this publication. The app still shows “Waiting for plug”.',
        17, 'The phone reads PUBACK 17. TCP has acknowledged bytes, and MQTT has acknowledged acceptance by the broker. The relay could still be open.')
    send('phone', True, phase, 'Return a TCP ACK',
         'The phone acknowledges the encrypted record as it waits for a separate state report.',
         '', 0, 'The broker releases the acknowledged TCP bytes. No application response is pending on this packet.')
    phase = 'Operate the relay'
    publish('plug', False, phase, 'Deliver over home Wi-Fi',
            'AWS sends a new publication through INEA over the plug’s separate TLS connection. Its MQTT packet number changes to 83. The application command stays 42.',
            83, 'flat/plug/set', command,
            'The plug verifies the TLS record, checks the topic and queues command 42. Its software uses the command number to recognise retries.')
    ack('plug', True, phase, 'Acknowledge delivery',
        'The plug acknowledges the message before its relay finishes moving. This is the second MQTT exchange.',
        83, 'The broker retires publication 83 for this subscriber. It still needs an independent report from the plug to learn the relay position.')
    phase = 'Verify the result'
    publish('plug', True, phase, 'Read the relay contact',
            'The plug closes the relay, reads back its contact position and publishes that state with command number 42.',
            29, 'flat/plug/state', report,
            'The broker verifies which device sent the report. It finds the phone’s subscription to the state topic.')
    ack('plug', False, phase, 'Accept the state report',
        'The broker acknowledges the plug’s new report. The TCP ACK also covers the plug’s earlier PUBACK.',
        29, 'The plug retires the pending state publication and can reuse packet ID 29. The phone still needs to receive its own copy.')
    send('plug', True, phase, 'Keep the home session ready',
         'The plug confirms receipt of the broker’s bytes and keeps the connection for future commands.',
         '', 0, 'The broker can discard the acknowledged bytes from this TCP send buffer.')
    publish('phone', False, phase, 'Update your screen',
            'The broker encrypts the report for the phone. The carrier finds your handset through its existing translation and LTE bearer.',
            94, 'flat/plug/state', report,
            'The app matches command 42, reads “closed” and changes the display to On. A closed contact alone cannot establish that an attached lamp is working.')
    ack('phone', True, phase, 'Confirm report delivery',
        'The app acknowledges publication 94 on its own MQTT connection.',
        94, 'The broker now knows this client accepted the state report. It can release MQTT packet identifier 94.')
    send('phone', False, phase, 'Finish the exchange',
         'A final TCP acknowledgement returns over LTE. Both encrypted connections stay available.',
         '', 0, 'The handset’s TCP stack frees the acknowledged bytes. The last confirmed state remains On.')
    return dict(
        id='lte-smart-plug', title='Switch on a smart plug over LTE', category='Smart home',
        intro='You tap On in Gdańsk. Your smart plug is at home in Poznań. How can the command reach a private Wi-Fi address from another region?',
        assumptions='The phone uses Orange AS5617 and the plug uses INEA AS13110. Each has a separate MQTT 5 session to AWS IoT Core in Frankfurt, modeled in Amazon AS16509. Both use client certificates, TLS on TCP 8883 and QoS 1. Each inferred Internet span shows the last link after six example routers. Transit providers and return paths can vary.',
        outcome='The plug reports that its relay closed. Command 42 joins the two conversations even though TCP sequences, NAT mappings, TLS keys and MQTT packet IDs differ.',
        sources=[
            ('Orange · TPNET AS5617', 'https://hurt-orange.pl/operatorzy-krajowi/uslugi/dostep-do-internetu/internet-tpnet/'),
            ('INEA · AS13110 and Poznań facilities', 'https://www.peeringdb.com/asn/13110'),
            ('Amazon · AS16509 peering policy', 'https://aws.amazon.com/peering/policy/'),
            ('AWS IoT Core · Frankfurt Region', 'https://docs.aws.amazon.com/general/latest/gr/iot-core.html'),
            ('AWS IoT Core · MQTT, certificates and port 8883', 'https://docs.aws.amazon.com/iot/latest/developerguide/protocols.html'),
            ('AWS IoT Core · MQTT 5 and QoS', 'https://docs.aws.amazon.com/iot/latest/developerguide/mqtt.html'),
            ('LTE user plane · 3GPP TS 23.401 §5.1.2', 'https://www.etsi.org/deliver/etsi_ts/123400_123499/123401/18.08.00_60/ts_123401v180800p.pdf#page=132'),
            ('GTP-U tunnels · 3GPP TS 29.281', 'https://www.etsi.org/deliver/etsi_TS/129200_129299/129281/18.01.00_60/ts_129281v180100p.pdf'),
            ('MQTT 5.0 · OASIS §§3–4', 'https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html'),
            _rfc('Address and port translation', 3022), _TLS, _TCP,
            ('GPON encapsulation · ITU-T G.984.3', 'https://www.itu.int/rec/T-REC-G.984.3/en'),
        ],
        nodes={'phone':('Phone in Gdańsk','mob_lte'), 'cell':('LTE base station','mob_enb'),
               'serving':('Serving gateway','mob_sgw'), 'packet':('Packet gateway','mob_pgw'),
               'cgn':('Carrier NAT','mob_eps_ip'), 'edge':('Orange edge','o_mobile'),
               'broker':('AWS IoT broker',''), 'bng':('INEA gateway','access_bng'),
               'olt':('GPON line terminal','access_fx'), 'home':('Home Wi-Fi router','access_echo'),
               'plug':('Plug in Poznań','')},
        packets=packets)


def _printer():
    packets = []
    seq = [12000, 46000]
    mobile, printer = '192.168.20.21', '192.168.20.35'
    mac = {'phone':'02:00:00:00:20:21', 'printer':'02:00:00:00:20:35'}
    groups = {'mdns':'01:00:5e:00:00:fb', 'broadcast':'ff:ff:ff:ff:ff:ff'}

    def bridge(up, phase, name, story, ip, transport, body, result, destination='',
               encrypted='', arp=False):
        # The Wi-Fi station uses the AP as its immediate radio receiver, even
        # when the bridged destination is a multicast or broadcast address.
        route = ['phone', 'ap', 'switch', 'printer'][::1 if up else -1]
        src = mac[route[0]]
        dst = groups.get(destination, mac[route[-1]])
        protocol = '0x0806' if arp else '0x0800'
        hops = []
        for a,b in zip(route, route[1:]):
            if 'phone' in (a,b):
                if up:
                    link = f'802.11 · To DS · RA access point · TA {src} · DA {dst}'
                else:
                    link = f'802.11 · From DS · RA {dst} · TA access point · SA {src}'
                key = 'group key' if not up and destination else 'pairwise key'
                integrity = f'CCMP MIC · {key} · Wi-Fi FCS'
            else:
                vlan = '802.1Q VLAN 20' if 'ap' in (a,b) else 'Untagged'
                link = f'{vlan} · Ethernet {src} → {dst} · {protocol}'
                integrity = _ETH
            if b == 'ap':
                if up:
                    why = 'The access point verifies the Wi-Fi frame and bridges its contents onto VLAN 20. The original source and destination MAC addresses survive.'
                elif destination:
                    why = 'The access point removes the VLAN tag and sends this group frame over Wi-Fi using the network’s group key.'
                else:
                    why = 'The access point removes the VLAN tag and protects a unicast frame for this phone with their pairwise key.'
            elif b == 'switch':
                if destination:
                    why = ('The switch forwards the multicast within VLAN 20.' if destination == 'mdns'
                           else 'The switch floods the ARP broadcast within VLAN 20.')
                    why += ' The animation follows one copy.'
                elif up:
                    why = 'The switch matches the printer’s MAC address, removes the VLAN tag and forwards to the printer’s Ethernet port.'
                else:
                    why = 'The switch finds the phone’s MAC behind the access point. It adds VLAN tag 20 for the uplink.'
            else:
                why = result
            payload = body
            if encrypted:
                integrity += _TAG
                if b == route[-1]:
                    payload += ' · After decryption · ' + encrypted
            hops.append((a,b,link,ip,transport,payload,integrity,why))
        packets.append(dict(phase=phase, name=name, story=story, hops=hops))

    def tcp(up, name, story, size, payload, result, flags='ACK', encrypted=''):
        ip = _ip(mobile, printer, 64) if up else _ip(printer, mobile, 64)
        transport = _tcp(up, 51720, 631, seq, size, flags)
        if 'SYN' in flags:
            transport += ' · MSS 1460'
        bridge(up, phase, name, story, ip, transport, payload, result, encrypted=encrypted)

    phase = 'Find the printer'
    group = '224.0.0.251'
    udp = 'UDP 5353 → 5353 · mDNS'
    bridge(True, phase, 'Ask the local network',
           'Your phone browses for secure Internet Printing Protocol services. The phone addresses the question to the local multicast group for discovery.',
           _ip(mobile, group, 255), udp, 'Query · ID 0 · PTR _ipps._tcp.local. · IN · multicast reply requested',
           'The printer recognises the service type and prepares a multicast reply. Its service name has already passed the name conflict checks.',
           destination='mdns')
    bridge(False, phase, 'Locate the queue',
           'The printer includes its host, port, resource path and IPv4 address with the service name. One response can answer all four questions.',
           _ip(printer, group, 255), udp,
           'Answer · ID 0 · PTR → Studio._ipps._tcp.local. · SRV 0 0 631 studio.local. · TXT rp=ipp/print · A 192.168.20.35',
           'The phone builds ipps://studio.local:631/ipp/print and recognises the queue for job 73. The advertisement locates the printer. TLS will check its identity.',
           destination='mdns')
    phase = 'Reach its MAC address'
    bridge(True, phase, 'Find the Ethernet address',
           'The /24 mask puts the printer on the phone’s own subnet. Its neighbour cache has no entry, so the phone asks who owns 192.168.20.35.',
           'ARP · Ethernet / IPv4 · request 1', 'No IP or transport header',
           f'Sender {mobile} · {mac["phone"]} · Target {printer} · MAC unknown',
           'The printer owns the target address. It learns the phone’s IP and MAC from the request and can reply directly.',
           destination='broadcast', arp=True)
    bridge(False, phase, 'Learn the next hop',
           'The answer is unicast. The phone can now address the printer directly, even though its radio frames still pass through the access point.',
           'ARP · Ethernet / IPv4 · reply 2', 'No IP or transport header',
           f'Sender {printer} · {mac["printer"]} · Target {mobile} · {mac["phone"]}',
           'The phone caches the mapping. The default router is outside this conversation.', arp=True)
    phase = 'Open a reliable connection'
    tcp(True, 'Open the secure printing port',
        'The phone initiates TCP to the port learned from the service record. IPPS normally uses 631.',
        0, 'No application bytes', 'The printer has a listener on port 631. It allocates TCP connection state and chooses an initial sequence number.', 'SYN')
    tcp(False, 'Accept the connection',
        'The printer returns its own starting sequence number and acknowledges the phone’s SYN.',
        0, 'No application bytes', 'The phone checks ack 12001. The SYN consumed one sequence number even though it carried no data.', 'SYN, ACK')
    tcp(True, 'Complete the three-way handshake',
        'The phone acknowledges the printer’s SYN. There is now a reliable byte stream for TLS.',
        0, 'No application bytes', 'The printer enters the established TCP state and awaits the TLS handshake.')
    phase = 'Verify the printer'
    tcp(True, 'Offer TLS 1.3',
        'The phone sends a ClientHello naming the printer. The service name and these negotiation fields are visible on the wired LAN.',
        310, 'ClientHello · SNI studio.local · TLS 1.3 · X25519 share · ALPN http/1.1',
        'The printer chooses a mutually supported suite and prepares its public key share for the reply.')
    tcp(False, 'Choose handshake keys',
        'The ServerHello carries the printer’s public key share. Further handshake messages use encrypted records.',
        127, 'ServerHello · TLS 1.3 · X25519 share · TLS_AES_128_GCM_SHA256',
        'The phone derives handshake keys. It still needs to authenticate the printer.')
    tcp(False, 'Prove the printer’s identity',
        'The printer sends its certificate and proves it holds the corresponding private key. The local certificate authority is already trusted on this phone.',
        963, 'TLS 1.3 · encrypted handshake record',
        'The phone checks the certificate chain and studio.local identity, then verifies the signature and Finished value. A spoofed service advertisement alone cannot pass these checks.',
        encrypted='EncryptedExtensions · ALPN http/1.1 · Certificate · CertificateVerify · Finished')
    tcp(True, 'Confirm the handshake',
        'The phone authenticates the handshake transcript to the printer. The next request will carry the user’s queue credentials inside TLS.',
        58, 'TLS 1.3 · encrypted handshake record',
        'The printer validates Finished. Both ends can now process application records with their traffic keys.',
        encrypted='Finished · 32 B verify_data')
    phase = 'Cancel job 73'
    tcp(True, 'Send Cancel-Job',
        'The phone sends an authenticated HTTP POST. The binary IPP request identifies both the printer and your queued job.',
        430, 'TLS 1.3 · encrypted application record',
        'The printer checks the credentials and job ownership. It removes the pending job from the runnable queue and records its cancellation.',
        encrypted='POST /ipp/print · application/ipp · IPP 2.0 Cancel-Job 0x0008 · request 41 · printer-uri ipps://studio.local:631/ipp/print · job-id 73')
    tcp(False, 'Read the operation result',
        'HTTP success means a response arrived. Its IPP status separately tells the phone that the cancellation request succeeded.',
        204, 'TLS 1.3 · encrypted application record',
        'The phone matches request 41. A printer already moving paper could take time to stop, so the app also asks for the final job state.',
        encrypted='HTTP 200 · application/ipp · IPP successful-ok 0x0000 · request 41')
    phase = 'Verify cancellation'
    tcp(True, 'Ask for the final state',
        'On the same TLS connection, the phone requests the retained job record.',
        462, 'TLS 1.3 · encrypted application record',
        'The printer looks up job 73 in its recent history and reads the job-state attribute.',
        encrypted='POST /ipp/print · application/ipp · Get-Job-Attributes 0x0009 · request 42 · printer-uri ipps://studio.local:631/ipp/print · job-id 73 · requested-attributes job-state')
    tcp(False, 'Show Canceled',
        'The printer reports a terminal state. The phone uses this response to update the queue.',
        226, 'TLS 1.3 · encrypted application record',
        'The app checks request 42 and displays Canceled for job 73. The printer handled the operation on the local network.',
        encrypted='HTTP 200 · IPP successful-ok · request 42 · job-state 7 (canceled)')
    tcp(True, 'Acknowledge the response',
        'The phone acknowledges the last encrypted bytes and keeps the connection available for other queue actions.',
        0, 'No application bytes', 'The printer’s TCP stack releases the acknowledged bytes. Its job history retains the cancellation.')
    return dict(
        id='wifi-printer', title='Cancel a print job over Wi-Fi', category='Local network',
        intro='You tap Cancel for job 73 on your phone. The office printer has a new IP address, so the app first finds the right queue on your LAN.',
        assumptions='The phone and wired printer share VLAN 20. Discovery and cancellation stay on this LAN, so there is no AS handoff. The phone takes the office laptop’s Wi-Fi role on the map. It remembers the queue and job ID, trusts the local CA and has valid credentials. The printer retains recent jobs. Extra multicast copies, link ACKs and optional TLS messages are omitted.',
        outcome='The printer confirms job 73 was canceled before printing. Discovery used local multicast. The control messages then ran directly over an authenticated TLS connection.',
        sources=[_rfc('Multicast DNS', 6762), _rfc('DNS-based service discovery', 6763),
                 ('Printer service discovery · IPP Everywhere 1.1 §4.2', 'https://ftp.pwg.org/pub/pwg/candidates/cs-ippeve11-20200515-5100.14.pdf#page=20'),
                 _rfc('ARP', 826), _TCP, _TLS, _rfc('IPP over HTTPS', 7472),
                 _rfc('IPP message encoding', 8010), _rfc('IPP job control and states', 8011)],
        nodes={'phone':('Wi-Fi phone','access_user'), 'ap':('Access point','access_ap'),
               'switch':('LAN switch','access_lan'), 'printer':('Studio printer','')},
        packets=packets)


def stories():
    return [_remote(), _printer()]
