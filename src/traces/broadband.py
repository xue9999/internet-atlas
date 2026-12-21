"""Access stories. Tunnel spans show the entry frame, Internet spans the receiving link."""


_TPNET = ('Orange · TPNET AS5617', 'https://hurt-orange.pl/operatorzy-krajowi/uslugi/dostep-do-internetu/internet-tpnet/')
_NEOSTRADA = ('Orange · Neostrada IPv6 and DS-Lite, 2014 · pp. 7, 13, 15',
              'https://www.data.proidea.org.pl/plnog/12edycja/day1/track4/04_ipv6_dslite_neostrada.pdf#page=7')


def _rfc(number, title):
    return f'{title} · RFC {number}', f'https://www.rfc-editor.org/rfc/rfc{number}'


def _packet(phase, name, story, *hops):
    return dict(phase=phase, name=name, story=story, hops=list(hops))


def _hop(a, b, frame, network, protocol, data, why):
    return a, b, frame, network, protocol, data, 'Ethernet FCS · CRC-32 on this link', why


def _office():
    """The distribution switch terminates the client VLAN and relays DHCP."""
    pc = '02:00:00:10:00:42'
    gw = '02:00:00:10:00:01'
    all_mac = 'ff:ff:ff:ff:ff:ff'
    host = '10.20.10.42'
    router = '10.20.10.1'
    kea = '10.20.90.10'
    xid = 'xid 0x7ad04e21'
    packets = []

    def lan(up, broadcast, net, proto, data, why, arp=False):
        a, b = ('pc', 'gw') if up else ('gw', 'pc')
        src, dst = (pc, gw) if up else (gw, pc)
        target = all_mac if broadcast else dst
        eth = f'{src} → {target} · ' + ('0x0806' if arp else '0x0800')
        access = 'Ethernet · ' + eth
        trunk = '802.1Q · VLAN 10 · ' + eth
        action = 'floods this broadcast within the staff VLAN' if broadcast else 'looks up the destination MAC in VLAN 10'
        change = 'adds tag 10 for the trunk' if up else 'removes tag 10 for the PC port'
        return (
            _hop(a, 'sw', access if up else trunk, net, proto, data,
                 f'The switch learns the source port, {action} and {change}. ' +
                 ('ARP stays on this LAN.' if arp else 'Switching leaves the IP header intact.')),
            _hop('sw', b, trunk if up else access, net, proto, data, why)
        )

    def client(name, story, kind, options, goal):
        body = f'DHCP{kind} · {xid} · broadcast flag 1 · chaddr {pc} · {options}'
        packets.append(_packet('Get a lease', name, story, *lan(
            True, True, 'IPv4 · 0.0.0.0 → 255.255.255.255 · TTL 64', 'UDP · 68 → 67',
            body + ' · giaddr 0.0.0.0',
            'The gateway accepts the broadcast on VLAN 10. Its DHCP relay prepares a separate datagram for the server.')))
        packets.append(_packet('Get a lease', 'Relay the ' + kind.lower(),
            'The gateway tells the server which subnet the PC is on. The transaction ID still belongs to the PC.',
            _hop('gw', 'kea', 'Ethernet · gateway server port → Kea MAC · 0x0800',
                 f'IPv4 · {router} → {kea} · TTL 64', 'UDP · 67 → 67',
                 body + f' · giaddr {router} · hops 1', goal)))

    def server(name, story, kind, goal):
        body = (f'DHCP{kind} · {xid} · yiaddr {host} · giaddr {router} · server ID {kea} · '
                f'mask 255.255.255.0 · router {router} · DNS 10.20.90.53 · lease 28800 s')
        packets.append(_packet('Get a lease', name, story,
            _hop('kea', 'gw', 'Ethernet · Kea MAC → gateway server port · 0x0800',
                 f'IPv4 · {kea} → {router} · TTL 64', 'UDP · 67 → 67', body,
                 'The relay recognises its own address in giaddr. It selects VLAN 10 and honours the PC’s broadcast flag.')))
        packets.append(_packet('Get a lease', 'Deliver the ' + kind.lower(),
            'The relay sends a new broadcast on the staff LAN. The PC can receive it before configuring its own address.',
            *lan(False, True, f'IPv4 · {kea} → 255.255.255.255 · TTL 64', 'UDP · 67 → 68', body, goal)))

    client('Find a DHCP server',
           'Your PC has no lease. It broadcasts a request for configuration and asks for broadcast replies.',
           'DISCOVER', 'request mask, router and DNS',
           'Kea uses giaddr to select the 10.20.10.0/24 pool and picks an available address for this client.')
    server('Offer an address',
           'Kea offers 10.20.10.42 for eight hours. The offer still needs the client’s acceptance.',
           'OFFER', 'The PC checks the transaction ID and client address, then selects this offer.')
    client('Choose the offer',
           'The PC broadcasts its choice so any other DHCP servers know which offer it accepted.',
           'REQUEST', f'requested IP {host} · server ID {kea} · request mask, router and DNS',
           'Kea checks its server ID and the selected address. It records the binding and prepares an acknowledgement.')
    server('Confirm the lease',
           'Kea commits the address and returns the subnet mask, default gateway and DNS server.',
           'ACK', 'The PC matches the acknowledgement. It checks for an address conflict before using the lease.')

    def arp(title, story, sender, target, why, reply=False):
        src, dst = (gw, pc) if reply else (pc, '00:00:00:00:00:00')
        packets.append(_packet('Learn local addresses', title, story, *lan(
            not reply, not reply, 'ARP · Ethernet / IPv4 · no IP header', 'No transport header',
            ('Reply 2' if reply else 'Request 1') + f' · sender {sender} / {src} · target {target} / {dst}', why, arp=True)))

    arp('Check for a conflict',
        'The PC probes the offered address before claiming it. This frame represents three spaced probes.',
        '0.0.0.0', host,
        'The gateway does not own this address and stays silent. The PC hears no conflicting reply or competing probe during the check.')
    arp('Announce the address',
        'After the quiet interval the PC can use its address. It broadcasts this announcement twice to refresh stale neighbour entries.',
        host, host, 'The gateway can update an existing address entry. An announcement needs no acknowledgement.')
    arp('Find the gateway’s MAC',
        'You test the default gateway. The PC knows its IP address but needs the Ethernet destination for the first frame.',
        host, router, 'The gateway owns 10.20.10.1. It learns the sender’s mapping and builds a unicast ARP reply.')
    arp('Return the MAC address',
        'The gateway answers directly. Later traffic for other networks can use this same next-hop MAC.',
        router, host, 'The PC stores the gateway’s IPv4-to-MAC mapping in its ARP cache.', reply=True)

    for reply in (False, True):
        src, dst = (router, host) if reply else (host, router)
        packets.append(_packet('Check the gateway', 'Echo reply' if reply else 'Echo request',
            'The gateway returns the original test bytes in a fresh IP packet.' if reply else
            'The PC sends a ping to 10.20.10.1. The access switch carries it without using a routing table.',
            *lan(not reply, False, f'IPv4 · {src} → {dst} · TTL 64 · protocol 1',
                 f'ICMP · type {0 if reply else 8} · code 0 · ID 0x3012 · sequence 1', 'Echo data · 8 bytes · ATLAS001',
                 'The PC matches the identifier, sequence and data. Its gateway is reachable.' if reply else
                 'The gateway is the IP destination. It checks the ICMP checksum and generates an Echo Reply.')))

    return dict(
        id='office-dhcp', title='Plug in an office PC', category='Access',
        intro='You connect a PC by Ethernet. It has no IPv4 address yet. How does it find and reach its first router?',
        assumptions='The authorised staff port is in VLAN 10. The relay reaches Kea on another campus subnet and preserves the server IP in replies. Crossing this subnet boundary stays inside the office network. There is no AS handoff.',
        outcome='The PC holds 10.20.10.42/24 and the gateway answers. Internet access and the configured DNS service still need their own tests.',
        sources=[_rfc(2131, 'DHCPv4 leases'), _rfc(1542, 'Relay behaviour'), _rfc(5227, 'Address conflicts'),
                 _rfc(826, 'ARP'), _rfc(792, 'ICMP echo')],
        nodes={'pc': ('Office PC', 'access_user'), 'sw': ('Access switch', 'access_lan'),
               'gw': ('Gateway & relay', 'access_dist'), 'kea': ('Kea DHCPv4', 'access_kea')},
        packets=packets)


def _fibre():
    """PPP and the routed LAN are two distinct IPv6 links."""
    prefix = '2001:db8:3400:ab00::/56'
    lan = '2001:db8:3400:ab01::/64'
    pc = '2001:db8:3400:ab01:8c4:56e1:19a2:71b0'
    target = '2001:db8:40::1'
    pc_mac = '02:00:00:20:00:0a'
    home_mac = '02:00:00:20:00:01'
    multicast = 'ff02::1:ffa2:71b0'
    group_mac = '33:33:ff:a2:71:b0'
    packets = []

    def wan(up, addresses, transport, payload, why, limit=1):
        a, b = ('home', 'bng') if up else ('bng', 'home')
        macs = 'home → BNG' if up else 'BNG → home'
        return _hop(a, b, f'Ethernet · {macs} · 0x8864 · PPPoE 0x2041 · PPP 0x0057',
                    f'IPv6 · {addresses} · hop limit {limit}', transport, payload, why)

    packets.append(_packet('Reach the provider', 'Learn the upstream router',
        'The fibre gateway has a working PPP link. A Router Advertisement tells it where to send traffic beyond the home.',
        wan(False, 'fe80::b → ff02::1', 'ICMPv6 · Router Advertisement · type 134 · code 0',
            'Router lifetime 1800 s · O=1 · no LAN prefix',
            'The home gateway learns the provider’s link-local next hop. It still needs an address block for the devices behind it.', 255)))

    def delegation(phase, title, story, message, xid, options, upstream, why):
        flags = 'elapsed 0 · ORO 82 · ' if upstream else ''
        inner = f'{message} · xid {xid} · client DUID C1 · {flags}IA_PD ID 7 · {options}'
        relay = (f'hops 0 · link {target} · peer fe80::2 · interface line-41 · relay message [ {inner} ]')
        if upstream:
            packets.append(_packet(phase, title, story,
                wan(True, 'fe80::2 → ff02::1:2', 'UDP · 546 → 547', inner,
                    'The broadband gateway receives this link-local multicast. Its relay records the subscriber interface and the client’s source address.')))
            packets.append(_packet(phase, 'Relay the ' + message.lower(),
                'The relay wraps the DHCPv6 message in a new packet. Line 41 tells the server which subscriber circuit made the request.',
                _hop('bng', 'kea', 'Ethernet · BNG → Kea · 0x86dd',
                     'IPv6 · 2001:db8:aa::1 → 2001:db8:aa::53 · hop limit 64', 'UDP · 547 → 547',
                     'Relay-forward · ' + relay, why)))
        else:
            packets.append(_packet(phase, title, story,
                _hop('kea', 'bng', 'Ethernet · Kea → BNG · 0x86dd',
                     'IPv6 · 2001:db8:aa::53 → 2001:db8:aa::1 · hop limit 64', 'UDP · 547 → 547',
                     'Relay-reply · ' + relay,
                     'The gateway removes the relay envelope and selects line 41. ' +
                     ('It also installs a route for the delegated /56 down this subscriber session.' if message == 'Reply'
                      else 'An offer alone does not install a subscriber route.'))))
            packets.append(_packet(phase, 'Deliver the ' + message.lower(),
                'Only the enclosed DHCPv6 message crosses the subscriber link. It goes to the requesting router’s link-local address.',
                wan(False, 'fe80::b → fe80::2', 'UDP · 547 → 546', inner, why)))

    lease = f'server DUID S1 · {prefix} · T1 3600 s · T2 5760 s · preferred 7200 s · valid 14400 s'
    delegation('Ask for a prefix', 'Solicit a block',
               'The router asks for a prefix it can divide among home networks. A /56 is a size preference.',
               'Solicit', '0x6a728b', 'prefix hint ::/56', True,
               'Kea selects a free /56 from the pool for this circuit and builds an Advertise message.')
    delegation('Ask for a prefix', 'Offer the /56',
               'The server proposes a block large enough for 256 separate /64 networks and states how long the offer would last once leased.',
               'Advertise', '0x6a728b', lease, False,
               'The home router recognises its transaction ID and selects server S1. It starts a new exchange to commit the prefix.')
    delegation('Confirm delegation', 'Request the block',
               'A fresh transaction ID distinguishes this request from the earlier search. The client and prefix association stay the same.',
               'Request', '0x4c0ab1', f'server DUID S1 · {prefix}', True,
               'Kea checks the client, the server identifier and the available prefix, then records the lease.')
    delegation('Confirm delegation', 'Commit the lease',
               'Kea confirms which block belongs to this router. The provider also needs a return route to it.',
               'Reply', '0x4c0ab1', lease, False,
               'The router accepts the /56. It selects subnet 01 for the home LAN and schedules renewal in one hour.')

    def nd(up, dst_mac, addresses, kind, body, why):
        a, b = ('pc', 'home') if up else ('home', 'pc')
        return _hop(a, b, f'Ethernet · {pc_mac if up else home_mac} → {dst_mac} · 0x86dd',
                    f'IPv6 · {addresses} · hop limit 255', f'ICMPv6 · {kind} · code 0', body, why)

    packets.extend([
        _packet('Configure the PC', 'Ask for a router',
                'The PC already has a link-local address. It asks all routers on its own Ethernet segment for configuration.',
                nd(True, '33:33:00:00:00:02', 'fe80::a → ff02::2', 'Router Solicitation 133',
                   'Source link-layer address · ' + pc_mac,
                   'The home gateway learns the PC’s link-local mapping and prepares a Router Advertisement for the LAN.')),
        _packet('Configure the PC', 'Advertise a LAN subnet',
                'The home router advertises only the selected /64. It tells hosts they can form their own addresses using SLAAC.',
                nd(False, '33:33:00:00:00:01', 'fe80::1 → ff02::1', 'Router Advertisement 134',
                   f'Lifetime 1800 s · source MAC {home_mac} · prefix {lan} · L=1 A=1 · preferred 7100 s · valid 14300 s',
                   'The PC adds fe80::1 as its default router and saves its MAC. L marks the subnet on-link. A permits autonomous address configuration.')),
        _packet('Configure the PC', 'Check the candidate address',
                'The PC combines the prefix with a locally generated interface identifier. It checks for a duplicate before using the address.',
                nd(True, group_mac, ':: → ' + multicast, 'Neighbor Solicitation 135',
                   f'DAD · target {pc} · no source link-layer option',
                   'The LAN bridge handles this multicast locally. No other host claims the target. After the detection interval the PC can use its address.')),
    ])

    def echo(up, local, why):
        src, dst = (pc, target) if up else (target, pc)
        addresses = f'{src} → {dst}'
        icmp = f'ICMPv6 · Echo {"Request 128" if up else "Reply 129"} · code 0 · ID 0x54 · sequence 1'
        data = 'Echo data · 8 bytes · ATLAS006'
        if not local:
            return wan(up, addresses, icmp, data, why, 63 if up else 64)
        a, b = ('pc', 'home') if up else ('home', 'pc')
        macs = f'{pc_mac} → {home_mac}' if up else f'{home_mac} → {pc_mac}'
        return _hop(a, b, f'Ethernet · {macs} · 0x86dd',
                    f'IPv6 · {addresses} · hop limit {64 if up else 63}', icmp, data, why)

    packets.extend([
        _packet('Test both directions', 'Ping the provider gateway',
                'You ping the provider gateway’s global address. The PC uses the home router’s MAC because the target lies outside the LAN subnet.',
                echo(True, True, 'The router selects the PPP session, reduces the hop limit by one and keeps the PC’s global source address.'),
                echo(True, False, 'The destination belongs to the broadband gateway. It verifies the ICMPv6 message and creates an Echo Reply.')),
        _packet('Test both directions', 'Route the reply home',
                'The /56 route installed at delegation sends the answer back through the same subscriber session.',
                echo(False, False, 'The home router has a route to the LAN, but its cache only knows the PC’s link-local address. It queues the reply while it resolves the global address.')),
        _packet('Test both directions', 'Find the PC on Ethernet',
                'The router asks which neighbour owns the global address. This time the sender has an address and expects an answer.',
                nd(False, group_mac, f'fe80::1 → {multicast}', 'Neighbor Solicitation 135',
                   f'Target {pc} · source MAC {home_mac}',
                   'The PC recognises its assigned address and prepares a solicited advertisement for the router.')),
        _packet('Test both directions', 'Confirm the destination MAC',
                'The PC returns its Ethernet address directly to the home router.',
                nd(True, home_mac, f'{pc} → fe80::1', 'Neighbor Advertisement 136',
                   f'Target {pc} · target MAC {pc_mac} · S=1 O=1 R=0',
                   'The router records the mapping and takes the waiting Echo Reply out of its queue.')),
        _packet('Test both directions', 'Deliver the queued reply',
                'The same reply resumes its trip. The router reduces the hop limit once and sends a fresh Ethernet frame to the PC.',
                echo(False, True, 'The PC matches the echo identifier, sequence and bytes. Its new address works in both directions.')),
    ])
    return dict(
        id='fibre-prefix', title='Bring a fibre router online', category='Access',
        intro='You power up a fibre router. Before the PC can reach the provider over IPv6, the router needs a network of its own.',
        assumptions='Orange documented /56 delegation in its 2014 Neostrada design. Here the broadband gateway relays to an example Kea server inside Orange AS5617. The test stops at that gateway, before any AS handoff. The PPPoE session and IPv6CP are up. The optical span is one logical PPP link. DUID labels abbreviate device identifiers.',
        outcome='The provider routes a /56 to the home. The PC used one address from a /64 inside it and received the answer without address translation.',
        sources=[_TPNET, _NEOSTRADA, _rfc(9915, 'DHCPv6 and prefix delegation'), _rfc(7084, 'Home IPv6 routers'),
                 _rfc(2516, 'PPPoE'), _rfc(5072, 'IPv6 over PPP'), _rfc(4861, 'Neighbor Discovery'),
                 _rfc(4862, 'Address autoconfiguration'), _rfc(4443, 'ICMPv6 echo')],
        nodes={'home': ('Fibre router', 'access_ont'), 'bng': ('Orange gateway', 'o_bng'),
               'kea': ('Kea DHCPv6', 'o_dhcp'), 'pc': ('Home PC', 'access_home')},
        packets=packets)


def _game():
    """The single tunnel hop shows the entry frame, not an end-to-end MAC."""
    b4 = '2001:db8:41::2'
    aftr = '2001:db8:64::1'
    resolver = '2001:db8:41::53'
    player = '192.168.1.23'
    public = '198.51.100.27'
    game = '192.0.2.80'
    service = 'aftr.isp.example.'
    packets = [
        _packet('Find the tunnel exit', 'Ask for the AFTR name',
                'The home router contains the DS-Lite tunnel endpoint, called the B4. It asks for the name of the provider’s translation gateway.',
                _hop('b4', 'dhcp', 'Ethernet · B4 → 33:33:00:01:00:02 · 0x86dd',
                     'IPv6 · fe80::2 → ff02::1:2 · hop limit 1', 'UDP · 546 → 547',
                     'DHCPv6 Information-request · xid 0x48ae17 · client DUID C2 · elapsed 0 · ORO 32, 64, 83',
                     'The on-link DHCPv6 server sees option 64 in the request list and supplies the AFTR domain name.')),
        _packet('Find the tunnel exit', 'Return the service name',
                'The router already has IPv6 connectivity. It needs only configuration information in this exchange.',
                _hop('dhcp', 'b4', 'Ethernet · DHCPv6 server → B4 · 0x86dd',
                     'IPv6 · fe80::1 → fe80::2 · hop limit 1', 'UDP · 547 → 546',
                     f'DHCPv6 Reply · xid 0x48ae17 · client DUID C2 · server DUID S2 · refresh 86400 s · option 64 {service}',
                     'The B4 validates the name and prepares a DNS query for the gateway’s IPv6 address.')),
        _packet('Find the tunnel exit', 'Look up an IPv6 endpoint',
                'The router asks its configured resolver for the AFTR’s AAAA record. The game server’s address remains IPv4.',
                _hop('b4', 'dns', 'Ethernet · B4 → resolver · 0x86dd',
                     f'IPv6 · {b4} → {resolver} · hop limit 64', 'UDP · 51000 → 53',
                     f'DNS · ID 0x1aba · RD=1 · AAAA {service}',
                     'The resolver finds an unexpired answer in its cache and builds a reply.')),
        _packet('Find the tunnel exit', 'Select the tunnel endpoint',
                'The home router now knows where to send IPv4 packets inside IPv6. This tunnel needs no connection handshake.',
                _hop('dns', 'b4', 'Ethernet · resolver → B4 · 0x86dd',
                     f'IPv6 · {resolver} → {b4} · hop limit 64', 'UDP · 53 → 51000',
                     f'DNS · ID 0x1aba · QR=1 RD=1 RA=1 · {service} AAAA {aftr} · TTL 300 s',
                     'The B4 selects this IPv6 destination for its DS-Lite tunnel. It can now forward the next game datagram.')),
    ]

    def outbound(phase, title, story, body, allocate, why):
        private_ports = 'UDP · 53000 → 31000'
        mapping = (f'It assigns {public} port 62001 to this B4, private IP, UDP and port combination.'
                   if allocate else 'It finds the existing port mapping and refreshes the outbound activity timer.')
        packets.append(_packet(phase, title, story,
            _hop('pc', 'b4', 'Ethernet · PC → home router · 0x0800',
                 f'IPv4 · {player} → {game} · TTL 64 · protocol 17', private_ports, body,
                 'The home router forwards the packet into its tunnel. It decreases the IPv4 TTL and keeps the private source address and port.'),
            _hop('b4', 'aftr', 'Ethernet at entry · B4 → ISP next hop · 0x86dd',
                 f'IPv6 · {b4} → {aftr} · hop limit 64 at entry · next header 4',
                 f'Inner IPv4 · {player} → {game} · TTL 63 · {private_ports}', body,
                 'Transit routers count down the outer hop limit. The AFTR strips IPv6 and looks up the inner flow using the tunnel source too. ' + mapping),
            _hop('aftr', 'game', 'Last Ethernet link · OVHcloud router → game server · 0x0800',
                 f'IPv4 · {public} → {game} · TTL 58 · protocol 17', 'UDP · 62001 → 31000',
                 body, 'The packet leaves Orange AS5617 and reaches OVHcloud AS16276. The server sees the translated address and port. ' + why)))

    def inbound(phase, title, story, body, why):
        private_ports = 'UDP · 31000 → 53000'
        packets.append(_packet(phase, title, story,
            _hop('game', 'aftr', 'Last Ethernet link · Orange router → AFTR · 0x0800',
                 f'IPv4 · {game} → {public} · TTL 60 · protocol 17', 'UDP · 31000 → 62001', body,
                 'The reply from OVHcloud reaches Orange AS5617. The AFTR checks the peer and mapping, restores the private destination and port, updates checksums and selects this home’s tunnel.'),
            _hop('aftr', 'b4', 'Ethernet at entry · AFTR → ISP next hop · 0x86dd',
                 f'IPv6 · {aftr} → {b4} · hop limit 64 at entry · next header 4',
                 f'Inner IPv4 · {game} → {player} · TTL 59 · {private_ports}', body,
                 'The B4 verifies the tunnel source, removes the IPv6 header and routes the restored IPv4 packet onto the LAN.'),
            _hop('b4', 'pc', 'Ethernet · home router → PC · 0x0800',
                 f'IPv4 · {game} → {player} · TTL 58 · protocol 17', private_ports, body, why)))

    outbound('Join a match', 'Send the join request',
             'Your first UDP datagram crosses Orange’s IPv6 network inside a tunnel. Look for the translated IPv4 source on the way to the OVHcloud game server in Warsaw.',
             'Game · JOIN · request 41 · room 7', True,
             'It accepts request 41 and sends the room assignment back to port 62001.')
    inbound('Join a match', 'Receive a player slot',
            'The server answers the public address. The provider’s saved mapping gets the reply to the right home even if another player uses the same private IP.',
            'Game · ACCEPT · reply to 41 · player 3',
            'The UDP socket on port 53000 receives the reply. The game associates it with request 41 and assigns you slot 3.')
    outbound('Play the first turn', 'Send your first move',
             'You move forward. The game confirms the slot and sends the input on the same socket, so the provider can reuse its mapping.',
             'Game · READY · player 3 · input 42 · forward', False,
             'It processes input 42 and prepares the next world update.')
    inbound('Play the first turn', 'Display the result',
            'The game server includes the last input it processed. UDP itself provides no delivery acknowledgements.',
            'Game · STATE · tick 805 · last input 42 · position (8, 3)',
            'The PC sees input 42 in the returned state. It reconciles the predicted position with the server’s result and redraws your player.')
    return dict(
        id='ds-lite-game', title='Join an IPv4 game over IPv6', category='Access',
        intro='You click Join on an IPv4-only game. The router has just come online with IPv6 access. It finds the provider’s shared IPv4 gateway just before the game sends its first packet.',
        assumptions='This example uses Orange’s 2014 Neostrada DS-Lite design. DHCPv6, DNS and the AFTR stay within Orange AS5617. The game runs on an example OVHcloud server in Warsaw, AS16276. The inferred Internet leg shows the last link after four example routers each way. Transit networks can vary. The lobby supplied the server IP. Game messages are invented and unencrypted.',
        outcome='Your first move appeared in the server’s world update. Encapsulation carried IPv4 across the provider’s IPv6 network. The AFTR alone translated addresses and ports.',
        sources=[_TPNET, _NEOSTRADA,
                 ('OVHcloud · AS16276', 'https://peering.ovh.net/'),
                 ('OVHcloud · Game servers in Warsaw', 'https://www.ovhcloud.com/pl/bare-metal/regions-availability/'),
                 _rfc(6333, 'Dual-Stack Lite'), _rfc(6334, 'AFTR discovery'), _rfc(2473, 'IPv6 tunnels'),
                 _rfc(4787, 'UDP translation'), _rfc(9915, 'DHCPv6')],
        nodes={'pc': ('Gaming PC', 'sub_v4host'), 'b4': ('Home B4 router', 'sub_b4'),
               'dhcp': ('DHCPv6 service', 'sub_pd'), 'dns': ('DNS resolver', 'web_rec'),
               'aftr': ('Orange AFTR', 'o_v4'), 'game': ('OVHcloud game', 'sub_ipv4')},
        packets=packets)


def stories():
    return [_office(), _fibre(), _game()]
