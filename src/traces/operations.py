"""Operations walkthroughs on the Atlas backbone, FRR exchange and IPv6 metro."""

def _rfc(number, title):
    return (f'{title} · RFC {number}', f'https://www.rfc-editor.org/rfc/rfc{number}.html')


def _packet(nodes, path, phase, name, story, network, transport, payload, arrival,
            *, budget=64, ipv6=False, virtual=False, integrity='', via=None):
    """Emit the view on each link, before the next device processes the frame.

    An IX bridge connects two ports on one LAN. Its egress frame still carries
    the routers' MACs, and only the routers spend the forwarding budget.
    """
    route = path.split()
    assert len(route) > 1 and budget > 0
    ether_type = '0x86DD' if ipv6 else '0x0800'
    ttl = 'Hop Limit' if ipv6 else 'TTL'
    medium = 'veth' if virtual else 'Ethernet II'
    trailer = 'Virtual Ethernet · no physical FCS' if virtual else 'Ethernet FCS · CRC-32'
    if integrity:
        trailer += ' · ' + integrity
    # Distinct locally administered sample address for each end of a LAN.
    # At the exchange the two router interfaces are on a single bridged LAN.
    number = {key:i for i,key in enumerate(nodes,1)}
    def mac(local,remote):
        return f'02:00:00:00:{number[local]:02x}:{number[remote]:02x}'
    hops = []
    for i, (a, b) in enumerate(zip(route, route[1:])):
        last = i == len(route)-2
        if a == 'ix' or b == 'ix':
            # A frame can enter a bridge whose only useful egress has failed.
            left = route[i-1] if a == 'ix' else a
            right = {'west':'host','host':'west'}[left]
        else:
            left,right = a,b
        frame = f'{medium} · {mac(left,right)} → {mac(right,left)} · {ether_type}'
        header = f'{network} · {ttl} {budget}'
        if last:
            detail = arrival
        elif b == 'ix':
            detail = ('The bridge looks up the destination MAC and sends the frame out the other port. '
                      'The MAC addresses and IP time to live stay unchanged.')
        else:
            assert budget >= 2
            next_hop = route[i+2]
            if next_hop == 'ix':
                next_hop = {'west':'host','host':'west'}[b]
            action = (via or {}).get(b, f'{nodes[b][0]} selects {nodes[next_hop][0]} as the next hop.')
            change = 'rewrites the link addresses' if ipv6 else 'updates the IP checksum and replaces the link addresses'
            detail = f'{action} It reduces {ttl} to {budget-1}, then {change}.'
            budget -= 1
        hops.append((a, b, frame, header, transport, payload, trailer, detail))
    return dict(phase=phase, name=name, story=story, hops=hops)


def _traceroute():
    nodes = {
        'edge': ('Enterprise edge', 'o_pe'), 'lodz': ('Łódź', 'o_lodz'),
        'waw': ('Warsaw', 'o_waw'), 'krk': ('Kraków', 'o_krk'),
        'poz': ('Poznań', 'o_poz'), 'ktw': ('Katowice', 'o_ktw')
    }
    source, target = '192.0.2.10', '203.0.113.21'
    path = 'edge lodz waw krk ktw'.split()
    # Each source address belongs to the interface used to send the answer.
    replies = [
        ('lodz edge', '192.0.2.11', '0.44', 'The first reply identifies the edge router’s neighbour.'),
        ('waw lodz edge', '198.51.100.11', '2.80', 'The second reply comes from Warsaw, one router farther along.'),
        ('krk poz lodz edge', '198.51.100.21', '7.60', 'Kraków sends its answer through Poznań. Its source address belongs to that outgoing interface.'),
        ('ktw krk poz lodz edge', target, '9.20', 'Katowice sends a port error back. This is the signal that the UDP probe reached the destination.')
    ]
    packets = []
    for count,(back, address, rtt, response) in enumerate(replies, 1):
        port = 33433 + count
        last = count == len(replies)
        step = 'Reach the destination' if last else 'Find the routers'
        receiver = nodes[path[count]][0]
        explanation = (
            'The edge sets a time to live (TTL) of one. This probe can reach the first router but cannot pass it.',
            'The edge sends a fresh datagram with room for one more hop. A new UDP port distinguishes this probe from the first.',
            'A third probe follows the same outward route. This time it can leave Warsaw and cross the link to Kraków.',
            'A fourth probe can pass Kraków. Traceroute uses an unlikely UDP port so the target can report it closed.'
        )[count-1]
        arrival = (f'{receiver} owns {target} and delivers the packet locally with TTL 1. No socket listens on UDP {port}, so it generates an ICMP Port Unreachable.'
                   if last else
                   f'{receiver} receives TTL 1. Forwarding would reduce it to zero. The router discards the datagram and creates a new ICMP Time Exceeded message.')
        packets.append(_packet(
            nodes, ' '.join(path[:count+1]), step, f'Send probe {count} with TTL {count}', explanation,
            f'IPv4 · {source} → {target} · protocol 17 · 60 B',
            f'UDP · 49200 → {port} · length 40 B', f'Probe {count} · 32 B of test data', arrival, budget=count))
        kind = 'Port Unreachable' if last else 'Time Exceeded'
        code = 'type 3 · code 3' if last else 'type 11 · code 0'
        result = f'The edge matches quoted port {port} to probe {count} and displays {address} at {rtt} ms.'
        if last:
            result += ' The destination’s port error ends the trace.'
        else:
            result += ' It increases the starting TTL for the next probe.'
        packets.append(_packet(
            nodes, back, step, f'{receiver} replies', response,
            f'IPv4 · {address} → {source} · protocol 1 · 88 B',
            f'ICMP · {kind} · {code} · checksum',
            f'Quoted 60 B probe · IPv4 {source} → {target} · UDP 49200 → {port}', result,
            via={'krk':'Kraków’s route to the source points through Poznań.',
                 'poz':'Poznań carries the reply to Łódź. No outward probe passed through this router.'}))
    return dict(
        id='udp-traceroute', title='Trace a route to Katowice', category='Operations',
        intro='You run UDP traceroute from the enterprise edge. Which routers reply, and can you tell how their answers got back?',
        assumptions='The outward and return routes stay inside Orange AS5617 in this IPv4 example, with known neighbour addresses and no MPLS labels. Each TTL gets one probe. The routes, addresses and times are examples.',
        outcome='The four rows show Łódź, Warsaw, Kraków and Katowice. The last two replies passed through Poznań on the way back. Each time measures the whole round trip. Traceroute alone cannot reveal that return path.',
        sources=[('Orange Polska · TPNET AS5617', 'https://hurt-orange.pl/operatorzy-krajowi/uslugi/dostep-do-internetu/internet-tpnet/'),
                 ('UDP probe behaviour · Linux traceroute', 'https://man7.org/linux/man-pages/man8/traceroute.8.html'),
                 _rfc(792,'ICMP error messages'),_rfc(1812,'Router TTL and ICMP source addresses')],
        nodes=nodes, packets=packets)


def _failover():
    nodes = {
        'pc': ('Client', 'lab_pc'), 'reg': ('Access router', 'lab_reg'),
        'west': ('West', 'lab_west'), 'ix': ('Exchange bridge', 'lab_ix'),
        'east': ('East', 'lab_east'), 'up': ('Transit router', 'lab_up'),
        'host': ('Hosting gateway', 'lab_host'), 'srv': ('Web server', 'lab_srv')
    }
    direct = 'pc reg west ix host srv'
    transit = 'pc reg west east up host srv'
    ip = {'pc':'192.0.2.10','srv':'203.0.113.10','west':'198.51.100.2','reg':'198.51.100.1'}
    packets = []

    def data(phase, title, story, tcp, body, arrival, *, reverse=False, alternate=False, lost=False):
        route = (transit if alternate else direct).split()
        if reverse:
            route.reverse()
        src,dst = route[0],route[-1]
        if lost:
            assert reverse and not alternate
            route = route[:route.index('ix')+1]
        via = {
            'reg': ('The access router has a connected route to the client LAN.' if reverse else
                    'The access router forwards packets for the server subnet to West in AS65020.'),
            'west': ('West uses the customer route through the access router.' if reverse else
                     'West uses its internal BGP route via East.' if alternate else
                     'West prefers its direct peer and addresses the frame to the hosting gateway across the exchange.'),
            'host': ('The gateway forwards packets for the client through transit at 198.51.100.13.' if alternate and reverse else
                     'The gateway still selects West at 198.51.100.17. Its own exchange link looks healthy.' if lost else
                     'The gateway sends the reply directly to West across the exchange.' if reverse else
                     'The gateway forwards onto the directly connected server LAN.'),
            'east': ('East forwards within AS65020 to West.' if reverse else
                     'East passes the packet to the transit network in AS65030.'),
            'up': ('The transit router knows the path to the client through East.' if reverse else
                   'The transit router hands the request to its AS65040 neighbour.')
        }
        ports = '8080 → 49312' if reverse else '49312 → 8080'
        packets.append(_packet(
            nodes, ' '.join(route), phase, title, story, f'IPv4 · {ip[src]} → {ip[dst]} · protocol 6',
            f'TCP · {ports} · {tcp}', body, arrival, virtual=True, via=via))

    start = 'Direct peering'
    data(start,'Open the download connection',
         'The client already knows the address of www.atlas.test. It asks the web server to open a TCP connection on port 8080.',
         'SYN · seq 1000 · MSS 1460', 'No application bytes',
         'A listener accepts the connection request. The server records 1001 as the next client sequence number.')
    data(start,'Choose a server sequence number',
         'The server acknowledges the client’s SYN and starts its own sequence space.',
         'SYN ACK · seq 5000 · ack 1001 · MSS 1460', 'No application bytes',
         'The client checks the acknowledgement and expects the first server byte at 5001.', reverse=True)
    data(start,'Finish the handshake',
         'Both directions cross the exchange bridge. Only the three IP routers reduce the TTL.',
         'ACK · seq 1001 · ack 5001', 'No application bytes',
         'The server accepts the final acknowledgement. The socket is ready for the HTTP request.')
    request = b'GET / HTTP/1.1\r\nHost: www.atlas.test\r\nAccept-Encoding: identity\r\n\r\n'
    assert len(request)==67
    data(start,'Request the lab page',
         'The lab uses plain HTTP, so a packet capture could show the requested name and path.',
         'PSH ACK · seq 1001 · ack 5001 · 67 B', 'GET / HTTP/1.1 · Host www.atlas.test · Accept-Encoding identity',
         'The server selects index.html, consumes 67 request bytes and prepares a short response.')
    data(start,'Receive the response headers',
         'The first segment carries the status and the promised body length. The 22 bytes of the page follow separately.',
         'ACK · seq 5001 · ack 1068 · 185 B', 'HTTP/1.0 200 OK · Content-Length 22 · other headers',
         'The client parses the status and length. It still needs all 22 body bytes.', reverse=True)
    data(start,'Acknowledge the headers',
         'The acknowledgement gives the server a precise point from which to resume if the next segment disappears.',
         'ACK · seq 1068 · ack 5186', 'No application bytes',
         'The server can discard the acknowledged header bytes. Byte 5186 starts the response body.')

    cut = 'Peering link down'
    body = 'HTTP body · “Internet Atlas online” and a newline · 22 B'
    segment = 'PSH FIN ACK · seq 5186 · ack 1068 · 22 B'
    data(cut,'Lose the body at the exchange',
         'You disable West’s exchange port just as the server sends the page and closes its sending side. The hosting gateway still believes it can reach West directly.',
         segment,body,
         'The bridge has no working port to West. The frame dies here. The client cannot acknowledge bytes it never received.',
         reverse=True,lost=True)
    # A replacement route with four-octet ASNs, no optional attributes.
    # BGP header + two length fields + ORIGIN + AS_PATH + NEXT_HOP + /24 NLRI.
    update_bytes = 19 + 4 + 4 + (3+2+3*4) + 7 + 4
    assert update_bytes == 55
    packets.append(_packet(
        nodes, 'west reg', cut, 'Replace the route to the server',
        'West sees its local port fail. It drops the direct BGP session, selects the route already learned from East at 198.51.100.6 and sends a replacement advertisement to the access router.',
        'IPv4 · 198.51.100.2 → 198.51.100.1 · protocol 6',
        'TCP · 38512 → 179 · ACK · seq 7001 · ack 3001 · 55 B',
        'BGP UPDATE · 203.0.113.0/24 · ORIGIN IGP · AS_PATH 65020 65030 65040 · NEXT_HOP 198.51.100.2',
        'The access router accepts the longer AS path in place of 65020 65040. Its next hop remains West. West and East contribute a single AS number.',
        budget=1,virtual=True))
    packets.append(_packet(
        nodes, 'reg west', cut, 'Confirm the routing message',
        'This acknowledgement belongs to the routers’ existing TCP session. The HTTP stream still has missing bytes.',
        'IPv4 · 198.51.100.1 → 198.51.100.2 · protocol 6',
        'TCP · 179 → 38512 · ACK · seq 3001 · ack 7056',
        'BGP session · TCP acknowledgement only',
        'West marks its routing message as delivered to the peer’s TCP stack. The hosting gateway must still change its own return route.',
        budget=1,virtual=True))
    data(cut,'Retry before the return route changes',
         'The server’s retransmission timer expires. This attempt represents the early retries while the far end of the peering session waits for BGP messages.',
         segment,body,
         'The same port is still down. With no acknowledgement, the server backs off and waits longer before retrying.',
         reverse=True,lost=True)

    recover = 'Recovery through transit'
    data(recover,'Deliver the same bytes via transit',
        'The hosting gateway’s six-second BGP hold timer expires. It removes the direct route and selects transit through AS65030. The next TCP retry now has a working route to the client.',
         segment,body,
         'The client gets bytes 5186–5207 and the FIN at 5208. It displays the complete page and expects 5209 next.',
         reverse=True,alternate=True)
    data(recover,'Acknowledge the download and close',
         'The client acknowledges the 22 bytes plus the FIN and closes its side. Addresses and ports have stayed the same across the route change.',
         'FIN ACK · seq 1068 · ack 5209', 'No application bytes',
         'The server stops its retransmission timer. The client’s FIN consumes one more sequence number.',alternate=True)
    data(recover,'Confirm the client’s close',
         'The last acknowledgement also uses the transit route. BGP restored reachability and TCP recovered the missing data.',
         'ACK · seq 5209 · ack 1069', 'No application bytes',
         'The client receives the final acknowledgement and releases the connection. The server keeps temporary TIME-WAIT state.',
         reverse=True,alternate=True)
    return dict(
        id='peering-failover', title='Keep a download alive after a cut', category='Operations',
        intro='You download the test page and disable direct peering mid-transfer. Can the same connection survive a change of route?',
        assumptions='The IPv4 lab verified both routes with separate requests. AS65010–65040 are private numbers here. The exchange bridge adds no AS. This example keeps one connection open with a longer client timeout. DNS and ARP are warm, BGP is up and four-octet ASNs are negotiated. Packet timing, segmentation and retries are illustrative.',
        outcome='Transit adds two routers and one AS to the direct route. The client receives the full page on its original connection. A longer outage could exceed the application timeout.',
        sources=[_rfc(6996,'Private AS numbers'), ('FRRouting 8.4 · BGP selection and link failure','https://docs.frrouting.org/en/stable-8.4/bgp.html'),
                 _rfc(4271,'BGP route replacement and hold timers'),_rfc(6793,'Four-octet AS numbers'),
                 _rfc(9293,'TCP acknowledgements and close'),_rfc(6298,'Retransmission timer')],
        nodes=nodes, packets=packets)


def _mtu():
    nodes = {
        'client': ('Upload client', 'metro_hosta'), 'a': ('Access router A', 'metro_a'),
        'x': ('Transit router X', 'metro_x'), 'c': ('Hosting router C', 'metro_c'),
        'server': ('Upload service', 'metro_hostc')
    }
    source, target, router = '2001:db8:10:a::10', '2001:db8:40:c::10', '2001:db8:40::1'
    packets = []
    forward = 'client a x c server'
    backward = 'server c x a client'
    # TLS 1.3, unpadded AES-GCM application data. The tag belongs to the record.
    overhead = 5 + 1 + 16
    record = 1418 + overhead
    reply = len(b'HTTP/1.1 201 Created\r\nContent-Length: 0\r\n\r\n') + overhead
    limit = 1400 - 40 - 20
    assert (record, limit, record-limit, reply)==(1440,1340,100,65)
    authentication = 'TLS 1.3 · 16 B GCM tag at end of record'

    def tcp(phase, title, story, path, seq, ack, length, body, arrival, tail=''):
        outbound = path.startswith('client ')
        src,dst,ports = (source,target,'50112 → 443') if outbound else (target,source,'443 → 50112')
        via = {
            'a': ('Router A selects the hosting prefix through carrier X.' if outbound else
                  'Router A finds the client on its local subnet.'),
            'x': ('Carrier X chooses the direct link to router C.' if outbound else
                  'Carrier X selects the route to the client prefix through A.'),
            'c': (f'Router C checks the {60+length}-byte packet against its 1,400-byte server link. It fits.' if outbound else
                  'Router C routes the response back through X.')
        }
        packets.append(_packet(
            nodes,path,phase,title,story,
            f'IPv6 · {src} → {dst} · NH 6 · payload {20+length} B · total {60+length} B',
            f'TCP · {ports} · ACK · seq {seq} · ack {ack} · data {length} B',
            body,arrival,ipv6=True,virtual=True,integrity=tail,via=via))

    start = 'Discover the bottleneck'
    tcp(start,'Send the last upload record',
        'The client encrypts the final 1,418 bytes of the file. The TLS header, inner content type and tag bring the record to 1,440 bytes. It fits in one TCP segment on the client LAN.',
        'client a x c',20001,8001,record,
        'TLS 1.3 · application_data · 5 B header plus 1,435 B protected content',
        'Router C cannot put a 1,500-byte packet on its 1,400-byte server link. IPv6 routers cannot fragment it, so C discards it and sends an error.',authentication)
    packets.append(_packet(
        nodes,'c x a client',start,'Report the smaller link',
        'C sends a new ICMPv6 Packet Too Big message to the client. The quoted headers identify the affected TCP connection, even though its application data is encrypted.',
        f'IPv6 · {router} → {source} · NH 58 · payload 1,240 B · total 1,280 B',
        'ICMPv6 · type 2 · code 0 · MTU 1400 · checksum',
        'First 1,232 B of the dropped IPv6 packet · TCP 50112 → 443 · seq 20001 · partial TLS ciphertext',
        'The client matches the quoted addresses, ports and outstanding sequence number. It lowers its path MTU to 1,400. Subtracting 40 bytes of IPv6 and 20 of TCP leaves 1,340 bytes for data.',
        ipv6=True,virtual=True,via={'x':'X routes the error to the client’s network through A.',
                                 'a':'A forwards the error to the originating client.'}))

    adapt = 'Resend in smaller segments'
    tcp(adapt,'Resend the first 1,340 bytes',
        'TCP reuses the original sequence number and sends a shorter portion of the same encrypted record. The original TCP handshake and TLS session still apply.',
        forward,20001,8001,limit,
        'TLS record bytes 1–1,340 · 5 B header and 1,335 B of ciphertext',
        'The server accepts bytes 20001–21340. TLS waits for the rest of the record and its authentication tag. TCP can acknowledge these bytes independently.',
        'TLS tag follows in the next segment')
    tcp(adapt,'Acknowledge the first part',
        'The server sends an immediate acknowledgement in this example. Its acknowledgement number is the next TCP byte it expects.',
        backward,8001,21341,0,'No application bytes',
        'The client now knows the new size works in the upload direction. It still owes 100 bytes of this record.')
    tcp(adapt,'Deliver the remaining 100 bytes',
        'The second segment starts exactly where the first stopped. Its data includes the original record’s authentication tag.',
        forward,21341,8001,record-limit,
        'TLS record bytes 1,341–1,440 · 84 B of ciphertext plus the 16 B tag',
        'TCP completes the record. The server verifies the tag, decrypts the application bytes and finishes storing the new file.',authentication)
    finish = 'Confirm the result'
    tcp(finish,'Return the application result',
        'The server acknowledges all 1,440 TCP bytes. Its encrypted HTTP response also tells the client that the file was created.',
        backward,8001,21441,reply,
        'TLS 1.3 · application_data · 65 B encrypted record',
        'The client verifies and decrypts the response. HTTP 201 Created confirms the upload succeeded. The TCP acknowledgement alone could not tell it that.',authentication)
    tcp(finish,'Acknowledge the server response',
        'The client acknowledges 65 bytes of the response stream. This connection can now carry another request.',
        forward,21441,8066,0,'No application bytes',
        'The server can release the acknowledged response bytes. No IPv6 fragments or second TLS handshake were needed.')
    return dict(
        id='ipv6-path-mtu',title='Rescue a stalled IPv6 upload',category='Operations',
        intro='You upload a file over HTTPS. The last large packet hits a link with a smaller maximum transmission unit (MTU). How can the upload finish without starting over?',
        assumptions='The metro lab tested a 1,400-byte link at C with ICMPv6 Echo. AS64499, AS64500 and AS64502 are reserved for examples. This example uses that topology for an HTTP PUT. Neighbours, TCP and TLS 1.3 are ready. The new bottleneck affects the last record. Assume no IPv6 extension headers or TCP options on data, a 1,440-byte peer MSS and unpadded AES-128-GCM records.',
        outcome='The client learned a smaller path limit. Two TCP segments carried the same TLS record, the server stored the file and the client received HTTP 201. The forward and return paths can have different size limits.',
        sources=[_rfc(5398,'Documentation AS numbers'), _rfc(8201,'Path MTU discovery'),_rfc(4443,'ICMPv6 Packet Too Big'),
                 _rfc(8200,'IPv6 forwarding'),_rfc(6691,'TCP segment sizing'),
                 _rfc(8446,'TLS 1.3 records'),_rfc(5116,'AES-GCM tag length'),_rfc(9110,'HTTP PUT and 201 Created')],
        nodes=nodes, packets=packets)


def stories():
    return [_traceroute(), _failover(), _mtu()]
