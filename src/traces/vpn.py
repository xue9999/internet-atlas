"""Remote-access IPsec and a routed private WAN use different services on the same trunk."""


def _rfc(number, title):
    return f'{title} · RFC {number}', f'https://www.rfc-editor.org/rfc/rfc{number}.html'


_ORANGE_AS = ('Orange Polska · registered networks', 'https://cert.orange.pl/czym-jest-cert/')
_OFFICE = {
    'pc': ('Office laptop', 'access_user'),
    'ap': ('Wi-Fi access point', 'access_ap'),
    'sw': ('Access switch', 'access_lan'),
    'gw': ('Campus gateway', 'access_dist'),
    'fw': ('Office firewall', 'access_fw'),
    'ce': ('Office router', 'access_ce'),
    'pe': ('Provider edge', 'o_pe'),
}
_FCS = 'Ethernet FCS · CRC-32'
_RADIO = 'CCMP integrity tag · 802.11 FCS'
_LAPTOP = '10.20.10.42'
_NAT = '198.51.100.40'
_REMOTE = '203.0.113.8'
_VIRTUAL = '10.90.0.23'
_DNS = '10.40.0.53'
_CLOCK = '10.40.0.123'


def _eth(addresses, vlan=None, kind='0x0800'):
    tag = f'802.1Q VLAN {vlan} · ' if vlan else ''
    return f'Ethernet · {addresses} · {tag}{kind}'


def _ip(source, destination, ttl):
    return f'IPv4 · {source} → {destination} · TTL {ttl}'


def _wlan(reply, vlan, headers, received, arp=False):
    """The AP bridges the WLAN to a tagged LAN. No router hop occurs here."""
    kind = '0x0806' if arp else '0x0800'
    if reply:
        wire = _eth('gateway MAC → laptop MAC', vlan, kind)
        air = f'802.11 · From DS · AP → laptop · source gateway · CCMP · SNAP {kind}'
        return [
            ('gw', 'sw', wire, *headers, _FCS,
             f'The switch finds the laptop’s MAC address in VLAN {vlan} and selects the access point’s port.'),
            ('sw', 'ap', wire, *headers, _FCS,
             'The access point removes the VLAN tag, builds a Wi-Fi frame and protects it with the laptop’s link key.'),
            ('ap', 'pc', air, *headers, _RADIO, received),
        ]
    dest = 'broadcast' if arp else 'gateway MAC'
    air = f'802.11 · To DS · laptop → AP · destination {dest} · CCMP · SNAP {kind}'
    wire = _eth(f'laptop MAC → {dest}', vlan, kind)
    switching = (f'The switch learns the laptop’s port. It floods the broadcast only within VLAN {vlan}.'
                 if arp else 'The switch looks up the gateway’s MAC address in this VLAN. Bridging leaves the IP lifetime unchanged.')
    return [
        ('pc', 'ap', air, *headers, _RADIO,
         f'The access point verifies and decrypts the Wi-Fi frame, then bridges the contents to Ethernet VLAN {vlan}.'),
        ('ap', 'sw', wire, *headers, _FCS, switching),
        ('sw', 'gw', wire, *headers, _FCS, received),
    ]


def _arp():
    return [
        dict(phase='Office Wi-Fi', name='Find the local gateway',
             story='You select Connect. The VPN address is off the local subnet, so the laptop first asks which device owns its default gateway address.',
             hops=_wlan(False, 10, (
                 'ARP · request 1 · IPv4 protocol type 0x0800', 'Link-local exchange · no UDP or TCP',
                 'Who has 10.20.10.1? Tell 10.20.10.42 · sender MAC 02:00:00:00:10:42'),
                 'The distribution switch owns 10.20.10.1. It learns the sender’s address and prepares a direct reply.', arp=True)),
        dict(phase='Office Wi-Fi', name='Learn the first hop',
             story='The gateway returns its hardware address. The laptop will use it as the local destination even though the VPN server is in another building.',
             hops=_wlan(True, 10, (
                 'ARP · reply 2 · IPv4 protocol type 0x0800', 'Link-local exchange · no UDP or TCP',
                 '10.20.10.1 is at 02:00:00:00:10:01 · target 10.20.10.42'),
                 'The laptop caches the mapping. Its VPN client can now contact 203.0.113.8 through this gateway.', arp=True)),
    ]


def _internet(reply, port, upper, body, integrity, received):
    """Seven spans, four routed forwards, one address/port translation per direction."""
    mapped = 61000 if port == 500 else 61001

    def headers(ttl, public):
        address, local = (_NAT, mapped) if public else (_LAPTOP, port)
        network = _ip(_REMOTE, address, ttl) if reply else _ip(address, _REMOTE, ttl)
        ports = f'{port} → {local}' if reply else f'{local} → {port}'
        return network, f'UDP · {ports} · {upper}', body

    def span(a, b, addresses, ttl, public, why, vlan=None):
        return a, b, _eth(addresses, vlan), *headers(ttl, public), _FCS, why

    if reply:
        hops = [
            span('vpn', 'pe', 'VPN MAC → PE MAC', 64, True,
                 'The provider looks up the office’s public address and selects the office Internet circuit.'),
            span('pe', 'ce', 'PE MAC → office router MAC', 63, True,
                 'The office router accepts VLAN 110 and routes the public destination towards the firewall.', 110),
            span('ce', 'fw', 'office router MAC → firewall MAC', 62, True,
                 f'The firewall matches UDP port {mapped} to its saved mapping. It restores destination {_LAPTOP} port {port} and adjusts checksums.'),
            span('fw', 'gw', 'firewall MAC → gateway MAC', 61, False,
                 'The campus gateway recognises the directly attached Wi-Fi subnet. It builds a frame for the laptop.'),
            *_wlan(True, 10, headers(60, False), received),
        ]
    else:
        hops = [
            *_wlan(False, 10, headers(64, False),
                   'The campus gateway removes the Ethernet frame, decrements the IP lifetime and routes the packet to the firewall.'),
            span('gw', 'fw', 'gateway MAC → firewall MAC', 63, False,
                 f'The firewall permits this flow. Its address translation maps {_LAPTOP} port {port} to {_NAT} port {mapped} and adjusts checksums.'),
            span('fw', 'ce', 'firewall MAC → office router MAC', 62, True,
                 'The office router chooses its Internet route and tags the next Ethernet frame with VLAN 110.'),
            span('ce', 'pe', 'office router MAC → PE MAC', 61, True,
                 'VLAN 110 selects the global routing table. The VPN server sits on another customer circuit of this Orange router, so the packet stays in AS5617.', 110),
            span('pe', 'vpn', 'PE MAC → VPN MAC', 60, True, received),
        ]
    if integrity:
        hops = [(*hop[:6], integrity + ' · ' + hop[6], hop[7]) for hop in hops]
    return hops


def _ike():
    init = 'IKEv2 · IKE_SA_INIT · ID 0'
    auth = '00000000 marker · IKEv2 · IKE_AUTH · ID 1'
    tag = 'IKE encrypted pad length · 16-byte GCM tag'
    return [
        dict(phase='Key exchange', name='Propose a secure channel',
             story='Internet Key Exchange (IKEv2) starts with a proposal and a fresh public key share. Address checks let both ends detect translation by the office firewall.',
             hops=_internet(False, 500, init + ' · request',
                            'SPIi 0x1818181818181818 · SPIr 0 · SAi1 · KEi · nonce Ni · NAT detection notifications', '',
                            'The server sees a translated source, detected by the address check. It selects a proposal and creates its own key share.')),
        dict(phase='Key exchange', name='Detect address translation',
             story='The reply supplies the server’s contribution. Both sides can protect the next exchange. They still need to verify each other’s identities.',
             hops=_internet(True, 500, init + ' · response',
                            'SPIi 0x1818181818181818 · SPIr 0x7272727272727272 · SAr1 · KEr · nonce Nr · NAT detection notifications', '',
                            'The laptop derives the IKE keys. The server observed a different address and port for this laptop, so the client switches to UDP 4500.')),
        dict(phase='Authentication', name='Prove the laptop’s identity',
             story='Inside an encrypted IKE message the laptop sends its device certificate and a signature, requests a private address and proposes which traffic to protect.',
             hops=_internet(False, 4500, auth + ' · request',
                            'Encrypted IKE payload · identity, certificate, AUTH, configuration request, ESP proposal and traffic selectors hidden', tag,
                            'Four zero bytes identify IKE on this shared port. The server decrypts, validates the certificate and signature, and authorises access to the private subnet.')),
        dict(phase='Authentication', name='Install the VPN routes',
             story='The gateway proves its identity and agrees to protect data with Encapsulating Security Payload (ESP). Each direction gets its own keys and sequence numbers.',
             hops=_internet(True, 4500, auth + ' · response',
                            'Encrypted IKE payload · gateway identity, certificate, AUTH, address assignment, ESP choice and accepted selectors hidden', tag,
                            'The laptop checks the server identity and signature. It installs 10.90.0.23, DNS 10.40.0.53 and a tunnel route for 10.40.0.0/16. Other destinations keep their normal routes.')),
    ]


def _protected(reply, sequence, server, ports, message, done):
    """The inside leg is clear IP. NAT changes only the outside UDP/IP envelope."""
    spi = '0xb101' if reply else '0xa201'
    esp = f'ESP · SPI {spi} · seq {sequence}'
    body = 'Ciphertext · inner IPv4 header, UDP ports and application data hidden by ESP'
    tag = 'Encrypted ESP padding, pad length and next header 4 · 16-byte GCM tag'
    addr = _DNS if server == 'dns' else _CLOCK
    label = 'DNS' if server == 'dns' else 'clock'
    if reply:
        first = (server, 'vpn', _eth(f'{label} MAC → VPN MAC'),
                 _ip(addr, _VIRTUAL, 64), 'UDP · ' + ports, message, _FCS,
                 f'The return route for 10.90.0.23 goes through the VPN gateway. It decrements the inner TTL to 63 and encrypts the reply under the return association, SPI {spi}.')
        return [first, *_internet(True, 4500, esp, body, tag,
                                  'The laptop verifies the ESP tag and sequence number, checks the inner addresses and removes the tunnel. ' + done)]
    last = ('vpn', server, _eth(f'VPN MAC → {label} MAC'),
            _ip(_VIRTUAL, addr, 63), 'UDP · ' + ports, message, _FCS, done)
    return [*_internet(False, 4500, esp, body, tag,
                       'A nonzero security parameter index identifies ESP. The gateway checks for replay, verifies the tag, decrypts and checks the inner addresses. It routes the inner packet with TTL 64 reduced to 63.'), last]


def _office_vpn():
    packets = _arp() + _ike() + [
        dict(phase='Private DNS', name='Find the company clock',
             story='The time client needs the address of time.corp.example. The laptop encrypts the DNS query and its inner IP header with ESP, then adds UDP to cross the firewall.',
             hops=_protected(False, 1, 'dns', '52924 → 53',
                             'DNS · ID 0x6492 · RD=1 · A time.corp.example.',
                             'The private resolver finds a fresh answer in its cache. It copies the query ID into a new DNS reply.')),
        dict(phase='Private DNS', name='Return the internal address',
             story='Only the internal network and the tunnel endpoints can see the DNS answer in this example. The two directions have their own ESP sequence numbers.',
             hops=_protected(True, 1, 'dns', '53 → 52924',
                             'DNS · ID 0x6492 · QR=1 RD=1 RA=1 · NOERROR · A 10.40.0.123 · TTL 120 s',
                             'The resolver on the laptop matches the DNS reply to its query and hands 10.40.0.123 to the time client.')),
        dict(phase='Clock check', name='Send a time sample',
             story='The laptop asks the private clock for the time. This new inner UDP flow fits the same VPN policy and uses the next ESP sequence number.',
             hops=_protected(False, 2, 'clock', '54218 → 123',
                             'NTPv4 · client mode 3 · transmit T1 12:00:00.100',
                             'The time server records receipt at 12:00:00.111 on its clock. It copies the client timestamp and adds its own receive and transmit times.')),
        dict(phase='Clock check', name='Compare four timestamps',
             story='The answer travels back through the tunnel. The laptop combines the three times in the reply with the local arrival time to estimate the clock difference.',
             hops=_protected(True, 2, 'clock', '123 → 54218',
                             'NTPv4 · server mode 4 · stratum 2 · originate 12:00:00.100 · receive 12:00:00.111 · transmit 12:00:00.112',
                             'Arrival at 12:00:00.117 gives 16 ms round trip after subtracting 1 ms at the server. With equal outward and return delays the server clock is 3 ms ahead.')),
    ]
    return dict(
        id='office-vpn', title='Connect to a corporate VPN over Wi-Fi', category='Work',
        intro='You click Connect on a work laptop at a satellite office. The office offers Internet access. The company time service is reachable only through your VPN.',
        assumptions='Both sites use one Orange AS5617 edge in this example. The corporate VPN ends on the second circuit. Private DNS and time traffic stays inside the tunnel until that endpoint. Staff Wi-Fi and DHCP are ready. Radio fields show the decrypted endpoint view. The VPN profile has the server IP and trusted certificates. Only the private subnet uses this tunnel. The resolver has a cached answer.',
        outcome='The VPN is up. The time client received a valid sample from a private server. It can compare further samples before adjusting the clock.',
        sources=[_ORANGE_AS, ('Orange · TPNET access', 'https://hurt-orange.pl/operatorzy-krajowi/uslugi/dostep-do-internetu/internet-tpnet/'),
                 _rfc(826, 'ARP'), _rfc(7296, 'IKEv2'), _rfc(5282, 'Authenticated encryption in IKEv2'),
                 _rfc(3948, 'UDP encapsulation for ESP'), _rfc(4301, 'IPsec tunnel processing'), _rfc(4303, 'ESP'),
                 _rfc(4106, 'AES-GCM in ESP'), _rfc(1035, 'DNS messages'), _rfc(5905, 'NTPv4'), _rfc(9109, 'NTP client ports')],
        nodes={**_OFFICE, 'vpn': ('Corporate VPN', ''), 'dns': ('Private DNS', 'web_rec'), 'clock': ('Time server', '')},
        packets=packets,
    )


def _label_path(reply):
    """Expand the Atlas's logical VPN transport into example P-router hops.

    Uniform TTL for both labels. The penultimate hop copies the decremented
    transport TTL to the exposed VPN label. Each PE counts as one router.
    """
    if reply:
        routers = ('branchpe', 'krk', 'poz', 'lodz', 'pe')
        macs = ('branch PE', 'Kraków', 'Poznań', 'Łódź', 'HQ PE')
        transport, service, ttl = (18112, 18606, 18899), 30178, 62
        choice = 'Its path to headquarters goes through Poznań. Each direction has its own next-hop decision.'
        site = 'headquarters'
    else:
        routers = ('pe', 'lodz', 'waw', 'krk', 'branchpe')
        macs = ('HQ PE', 'Łódź', 'Warsaw', 'Kraków', 'branch PE')
        transport, service, ttl = (17110, 17505, 17808), 30177, 60
        choice = 'The provider has chosen Warsaw as the next stop towards the branch.'
        site = 'the branch'
    for i, (a, b) in enumerate(zip(routers, routers[1:])):
        if i < 3:
            frame = f'MPLS · transport {transport[i]} S=0 TTL {ttl-i} · VPN {service} S=1 TTL {ttl}'
            if i < 2:
                action = f'The router swaps outer label {transport[i]} for {transport[i+1]} and reduces its TTL by one. '
                action += choice if i == 0 else f'The inner service label {service} stays in place. The core needs no customer routes.'
            else:
                action = (f'The last core router pops transport label {transport[i]}. It copies the reduced TTL of {ttl-3} '
                          f'into the exposed service label {service}.')
        else:
            frame = f'MPLS · VPN {service} S=1 TTL {ttl-i}'
            action = (f'At {site}, service label {service} selects the company routing table. The edge removes the label '
                      f'and forwards a plain IP packet with the updated TTL of {ttl-4}.')
        wire = _eth(f'{macs[i]} MAC → {macs[i+1]} MAC', kind='0x8847')
        yield a, b, wire + ' · ' + frame + ' · TC=0', ttl, action


def _branch_hops(reply):
    if reply:
        source, destination = '10.77.0.61', '10.78.0.42'
        udp = 'UDP · 5683 → 52371'
        body = 'CoAP · ACK 2.05 Content · MID 0x84a1 · token 0x39 · text/plain · 0xff · 21.4 C'
    else:
        source, destination = '10.78.0.42', '10.77.0.61'
        udp = 'UDP · 52371 → 5683'
        body = 'CoAP · CON 0.01 GET · MID 0x84a1 · token 0x39 · Uri-Path temperature'

    def headers(ttl):
        return _ip(source, destination, ttl), udp, body

    def span(a, b, wire, ttl, why):
        return a, b, wire, *headers(ttl), _FCS, why

    core = [span(*fields) for fields in _label_path(reply)]
    if reply:
        return [
            span('sensor', 'blan', _eth('sensor MAC → branch router MAC'), 64,
                 'The branch switch recognises the sensor’s access port. It adds VLAN 77 on the uplink to the firewall.'),
            span('blan', 'branch', _eth('sensor MAC → branch router MAC', 77), 64,
                 'The firewall matches the request state and forwards the response on the private WAN with both addresses intact.'),
            span('branch', 'branchpe', _eth('branch router MAC → PE MAC'), 63,
                 'The branch edge looks up 10.78.0.42 in the tenant routing table. It pushes VPN label 30178 for headquarters and transport label 18112.'),
            *core,
            span('pe', 'ce', _eth('PE MAC → office router MAC', 210), 58,
                 'The office router accepts the private VLAN tag and routes the packet back to the same campus firewall.'),
            span('ce', 'fw', _eth('office router MAC → firewall MAC'), 57,
                 'The UDP endpoints match the original session in reverse. The firewall permits the reply without translation.'),
            span('fw', 'gw', _eth('firewall MAC → gateway MAC'), 56,
                 'The gateway routes the reading onto the office VLAN using the laptop’s cached hardware address.'),
            *_wlan(True, 78, headers(55),
                   'The laptop matches the message ID to the pending request and the token to the reading. This combined acknowledgement and answer completes the exchange.'),
        ]
    return [
        *_wlan(False, 78, headers(64),
               'The gateway finds a route for 10.77.0.0/24 through the campus firewall. It replaces the link header and decrements the IP lifetime.'),
        span('gw', 'fw', _eth('gateway MAC → firewall MAC'), 63,
             'The firewall permits this telemetry request, saves the flow for the reply and preserves the private addresses.'),
        span('fw', 'ce', _eth('firewall MAC → office router MAC'), 62,
             'The office router selects its private route. It puts VLAN 210 on the same trunk that carries Internet traffic on VLAN 110.'),
        span('ce', 'pe', _eth('office router MAC → PE MAC', 210), 61,
             'VLAN 210 selects a private routing table called a VRF. The provider edge pushes VPN label 30177 for the branch and then transport label 17110 on top.'),
        *core,
        span('branchpe', 'branch', _eth('PE MAC → branch router MAC'), 56,
             'The branch firewall checks that the office may reach the sensor. It forwards to the sensor’s hardware address on VLAN 77.'),
        span('branch', 'blan', _eth('branch router MAC → sensor MAC', 77), 55,
             'The switch removes the VLAN tag for the sensor’s access port. It leaves the IP packet unchanged.'),
        span('blan', 'sensor', _eth('branch router MAC → sensor MAC'), 55,
             'The sensor receives a confirmable CoAP request for its temperature. A recent reading is ready, so it can return the value and acknowledge the request together.'),
    ]


def _branch_vpn():
    return dict(
        id='branch-mpls', title='Read a branch sensor over an MPLS VPN', category='Work',
        intro='You check the temperature in a branch equipment room from headquarters. A small CoAP request crosses the provider’s private routed service.',
        assumptions='Orange carries the private VPN on a shared IP/MPLS backbone. AS5617 labels the example core routers only. The actual VPN routing domain is unknown. Both directions stay with Orange, via Warsaw on the way out and Poznań on the return. Wi-Fi, leases and neighbour entries are ready. The edges learned site routes through MP-BGP. The model uses uniform TTL and illustrative addresses, labels and VLANs.',
        outcome='The dashboard shows 21.4 °C. Both directions used the same private routing service despite taking different core paths. MPLS separates customer routes. The application bytes travel in clear after Wi-Fi decryption.',
        sources=[_ORANGE_AS, ('Orange · shared IP/MPLS backbone', 'https://www.orange.pl/duze-firmy/biznesowy-vpn'),
                 _rfc(4364, 'BGP/MPLS IP VPNs'), _rfc(3032, 'Label stack encoding'),
                 _rfc(3443, 'Uniform TTL and penultimate hop popping'), _rfc(7252, 'CoAP acknowledgements')],
        nodes={**_OFFICE, 'lodz': ('Łódź router', 'o_lodz'), 'waw': ('Warsaw router', 'o_waw'),
               'krk': ('Kraków router', 'o_krk'), 'poz': ('Poznań router', 'o_poz'),
               'branchpe': ('Branch provider edge', 'o_branch'), 'branch': ('Branch firewall', 'access_branchce'),
               'blan': ('Branch switch', 'access_blan'), 'sensor': ('Room sensor', 'access_branch')},
        packets=[
            dict(phase='Private request', name='Ask for the temperature',
                 story='The dashboard uses the Constrained Application Protocol (CoAP) to ask for a reading and confirmation of receipt. Follow the private packet through Warsaw.',
                 hops=_branch_hops(False)),
            dict(phase='Return path', name='Receive the reading via Poznań',
                 story='The sensor sends a fresh packet with its answer and the original token. The return tunnel has its own labels and the route through Poznań reaches the same office firewall.',
                 hops=_branch_hops(True)),
        ],
    )


def stories():
    return [_office_vpn(), _branch_vpn()]
