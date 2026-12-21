"""A public DNS lookup and a private site visited over TCP and QUIC."""


def _rfc(number, topic):
    return (f'{topic} · RFC {number}', f'https://www.rfc-editor.org/rfc/rfc{number}.html')


_CACHE = _rfc(9111, 'HTTP caching')
_TLS = _rfc(8446, 'TLS 1.3')
_IPV6 = _rfc(8200, 'IPv6 forwarding')
_FCS = 'Ethernet FCS · CRC-32'
_TAG = 'TLS record · 16-byte authentication tag'
_CLIENT = '2001:db8:5100:ab01::10'
_EDGE = '2001:db8:20::80'
_NAME = 'www.atlas.example'
_CDN = ('Cloudflare edge', 'hosting_cdn')
_TPIX = ('Orange · AS5617 to MIX2 and Cloudflare at TPIX',
         'https://hurt-orange.pl/tpix/informacje-techniczne/konfiguracja-uslug/')


def _packet(phase, name, story, hops):
    return dict(phase=phase, name=name, story=story, hops=hops)


def _ethernet(src, dst):
    return f'Ethernet · MAC {src} → {dst} · 0x86DD'


# Only IP forwarding decrements the hop limit. A passive splitter, an
# Ethernet port or a service label cannot.
_FIBRE = {
    'pc': ('Fibre laptop', 'access_home'),
    'home': ('Home gateway', 'access_ont'),
    'drop': ('Drop fibre', 'access_drop'),
    'split': ('Optical splitter', 'access_split'),
    'feeder': ('Shared feeder', 'access_feeder'),
    'olt': ('Line terminal', 'access_olt'),
    'switch': ('Metro switch', 'access_metro'),
    'bng': ('Subscriber gateway', 'o_bng'),
    'metro': ('Metro router', 'o_agg'),
    'waw': ('Warsaw core', 'o_waw'),
    'krk': ('Kraków core', 'o_krk'),
    'ktw': ('Katowice core', 'o_ktw'),
    'peer': ('Orange border', 'o_peer'),
    'border': ('MIX2 border', 'o_mix'),
    'mix': ('Transit service', 'o_opt'),
    'ix': ('MIX2 edge', 'ix_mix'),
    'lan': ('Exchange LAN', 'ix_lan'),
    'port': ('Member port', 'ix_mx'),
    'cdn': ('CDN peer', 'ix_cf'),
    'ingress': ('Anycast router', 'hosting_cf'),
    'edge': _CDN,
}

_FIBRE_RX = {
    'home': (
        'The gateway removes the LAN header, routes the IPv6 packet without NAT and wraps it for the existing PPP session.',
        'The optical terminal recovers its flow. The gateway removes PPPoE, checks the returning flow and addresses a new frame to the laptop.'),
    'drop': (
        'The home’s fibre carries the terminal’s scheduled burst to the passive splitter. The packet stays intact.',
        'This branch carries a copy of the downstream light to the home. The optical terminal will select its own flow.'),
    'split': (
        'The splitter combines light from different homes. The line terminal assigns upstream time slots so their bursts do not collide.',
        'The splitter divides optical power among the branches. It has no forwarding table and sees no web addresses.'),
    'feeder': (
        'The shared feeder carries the scheduled burst towards the line terminal. The Ethernet frame is still inside the optical transport.',
        'The feeder carries the downstream signal to the splitter. No routing happens along the fibre.'),
    'olt': (
        'The line terminal recovers the Ethernet frame from XGEM and tags it for the metro switch. The subscriber’s PPP session continues.',
        'The line terminal uses the service tags to choose a subscriber flow, removes the tags and sends the frame over XGS-PON.'),
    'switch': (
        'The switch reads the service tags and forwards the frame to the broadband gateway without changing the IPv6 hop limit.',
        'The switch uses the VLAN mapping and destination MAC to choose the line terminal serving this home.'),
    'bng': (
        'The broadband gateway matches the session to a subscriber, checks the source prefix and removes PPPoE and PPP. It routes the IPv6 packet onwards.',
        'The subscriber route selects a live PPP session. The gateway adds the session ID and VLAN tags needed to reach the home.'),
    'metro': (
        'The metro router selects a next hop in Warsaw and builds a new Ethernet frame. The TCP endpoints stay the same.',
        'The metro router matches the subscriber prefix and sends the packet towards the broadband gateway.'),
    'waw': (
        'This example takes a southern path through Kraków. The router uses the destination prefix and its installed next hop.',
        'The Warsaw router follows its route to the subscriber network and hands the packet to the metro router.'),
    'krk': (
        'The next hop is Katowice. The core changes the link addresses and decrements the hop limit. The request remains encrypted.',
        'The Kraków router forwards the returning packet towards Warsaw. It only needs the routing information.'),
    'ktw': (
        'Katowice forwards the packet to the ISP’s chosen interconnection router. The site name is unnecessary for that decision.',
        'Katowice selects the internal route towards Kraków and replaces the frame header for that link.'),
    'peer': (
        'Orange selects a route through MIX2 AS29535 and forwards to its border over their direct link.',
        'The packet re-enters Orange AS5617. Its border router follows the internal route to the subscriber prefix.'),
    'border': (
        'The MIX2 border selects its TPIX-facing router for the Cloudflare prefix. The next frame is addressed to that router.',
        'The MIX2 border forwards the response across the direct interconnect to Orange.'),
    'mix': (
        'This symbol names the transit service between two routers. The frame continues on the same link without another IP lookup.',
        'The service label describes the return link. The frame keeps the same destination MAC and hop limit.'),
    'ix': (
        'The exchange-facing router already knows the CDN peer’s MAC from IPv6 Neighbour Discovery. It sends a frame to that peer.',
        'The MIX2 router removes the exchange frame and routes the packet to the border facing the subscriber’s ISP.'),
    'lan': (
        'The exchange bridges the frame to the CDN member port. A route server can distribute routes but never receives this request.',
        'The exchange looks up the MIX2 port by MAC address. The IP hop limit is unchanged on this switched LAN.'),
    'port': (
        'The member port transmits the same frame to the CDN peer. Switching does not expose the TLS content.',
        'The CDN port admits a frame addressed to the MIX2 router. The destination IPv6 address still belongs to the laptop.'),
    'cdn': (
        'The CDN router accepts the frame and follows an internal route to the anycast service in Warsaw.',
        'The CDN has selected a return route via MIX2. It builds an Ethernet frame for the exchange LAN.'),
    'ingress': (
        'The ingress router selects a local server for this flow. The service IPv6 address remains the destination.',
        'The ingress router routes the reply towards the exchange. Its source is the same anycast address the browser contacted.'),
}


def _fibre_hops(back, ips, transport, payload, integrity, final, *, laptop='pc', protocol=6):
    # Each tuple describes one Ethernet adjacency. The middle nodes carry
    # the same frame, with access-specific encapsulation as indicated.
    spans = ('pc home', 'home drop split feeder olt switch bng', 'bng metro',
             'metro waw', 'waw krk', 'krk ktw', 'ktw peer', 'peer border',
             'border mix ix', 'ix lan port cdn', 'cdn ingress', 'ingress edge')
    # Short views show the first frame of each span and both AS changes.
    # Count the hidden routers too, so IPv6 fields agree with the expanded GET.
    route = ['pc', 'peer', 'border', 'edge']
    if back:
        route.reverse()
    brief = dict(zip(route, route[1:]))
    result = []
    for routed, span in enumerate(reversed(spans) if back else spans):
        path = span.split()
        if back:
            path.reverse()
        src, dst = path[0], path[-1]
        network = f'IPv6 · {ips} · NH {protocol} · hop limit {64-routed}'
        if laptop != 'pc':
            if src in brief:
                a,b = (laptop if k == 'pc' else k for k in (src, brief[src]))
                note = final if b in ('edge',laptop) else _FIBRE_RX[b][back]
                link = _ethernet(src,dst)+' · sender side'
                result.append((a,b,link,network,transport,payload,_FCS+' · '+integrity,note))
            continue
        for a,b in zip(path, path[1:]):
            link = _ethernet(src,dst)
            trailer = _FCS
            if 'olt' in path:
                ppp = f'Ethernet {src} → {dst} · 0x8864 · PPPoE 0x0241 · PPP 0x0057'
                if 'switch' in (a,b):
                    link = 'S-VLAN 2100 · C-VLAN 104 · ' + ppp
                else:
                    link = 'XGS-PON · XGEM port 1028 · ' + ppp
                    trailer = 'PON forward error correction · Ethernet FCS inside XGEM'
            note = final if b in ('edge','pc') else _FIBRE_RX[b][back]
            result.append((a,b,link,network,transport,payload,trailer+' · '+integrity,note))
    return result


class _TCP:
    """Track bytes independently in each direction and on each TLS connection."""

    def __init__(self, packets, pair, ips, port, seq):
        self.packets, self.pair, self.ips, self.port = packets, pair, ips, port
        self.seq = list(seq)

    def send(self, phase, name, story, back, size, payload, final, *, syn=False, clear=False, expand=False):
        i = int(back)
        j = 1-i
        ips = f'{self.ips[i]} → {self.ips[j]}'
        ports = f'443 → {self.port}' if back else f'{self.port} → 443'
        flags = ('SYN, ACK' if back else 'SYN') if syn else 'ACK'
        ack = '' if syn and not back else f' · ack {self.seq[j]}'
        tcp = f'TCP {ports} · {flags} · seq {self.seq[i]}{ack} · {size} B'
        if syn:
            tcp += ' · MSS 1432'
        self.seq[i] += size + int(syn)
        protected = size > 0 and not clear
        if protected:
            payload = 'TLS ciphertext · endpoints decode ' + payload
        integrity = _TAG if protected else 'TCP checksum'
        if expand:
            hops = _fibre_hops(back,ips,tcp,payload,integrity,final)
        elif self.pair[0] == 'pc':
            hops = _fibre_hops(back,ips,tcp,payload,integrity,final,laptop='tls' if size else 'tcp')
        else:
            a,b = self.pair
            src, dst = (b,a) if back else (a,b)
            network = f'IPv6 · {ips} · NH 6 · initial hop limit 64'
            trailer = _FCS + ' · '+integrity
            if a == 'tier':
                # Two private peering routers, one on each side.
                route = ['tier','pni','fra','origin']
                if back:
                    route.reverse()
                hops = []
                for h,(x,y) in enumerate(zip(route, route[1:])):
                    note = final
                    if y == 'pni':
                        note = ('The CDN border routes the reply back to the upper cache using its internal prefix.'
                                if back else 'The CDN border forwards this new flow over private peering to the hosting network.')
                    if y == 'fra':
                        note = ('The hosting border looks up the route to the upper cache and sends the reply across the private link.'
                                if back else 'The hosting border routes the packet towards NGINX. Its internal backbone is condensed to a single link here.')
                    hops.append((x,y,_ethernet(x,y),f'IPv6 · {ips} · NH 6 · hop limit {64-h}',tcp,payload,trailer,note))
            else:
                link = _ethernet(src,'CDN backbone')
                hops = [(src,dst,link+' · sender side',network,tcp,payload,trailer,final)]
        self.packets.append(_packet(phase,name,story,hops))

    def open(self, host, alpn, phase, client, server):
        self.send(phase, 'Open a TCP connection',
                  f'{client} needs a reliable byte stream to {server} on port 443. A SYN proposes a starting sequence number.',
                  False, 0, 'No data · synchronize sequence numbers',
                  'The listener allocates connection state and chooses its own starting sequence number.', syn=True)
        self.send(phase, 'Accept the connection',
                  'The server answers from port 443. A SYN consumes one sequence number even though it carries no page data.',
                  True, 0, 'No data · acknowledge the client SYN',
                  'The client checks the acknowledgement and records the server’s starting number.', syn=True)
        self.send(phase, 'Acknowledge the server SYN',
                  'The third segment completes the TCP handshake. The two directions have their own byte counters.',
                  False, 0, 'No data · final handshake ACK',
                  'The server accepts the acknowledgement and enters the established state. It still needs a TLS handshake.')
        self.send(phase, 'Offer TLS 1.3',
                  'The client offers a key share and an application protocol. The server name is visible in this example. The path is sent later.',
                  False, 320, f'ClientHello · SNI {host} · X25519 share · ALPN {alpn}',
                  'The server selects a matching certificate, a key share and compatible TLS parameters.', clear=True)
        self.send(phase, 'Agree on handshake keys',
                  'The server sends its key share. Both sides can now derive the keys that protect the rest of the handshake.',
                  True, 127, 'ServerHello · TLS 1.3 · X25519 · TLS_AES_128_GCM_SHA256',
                  'The client derives handshake keys. It still has to verify who is at the other end.', clear=True)
        self.send(phase, 'Verify the server',
                  f'The server selects {alpn} and proves its identity. This lab uses a small certificate signed by a locally trusted authority.',
                  True, 960, f'EncryptedExtensions ({alpn}), Certificate, CertificateVerify, Finished',
                  f'The client checks the certificate chain, time and DNS name {host}, then verifies the signature and Finished.')
        self.send(phase, 'Finish the protected channel',
                  'The client confirms the handshake transcript. Further application records use separate traffic keys.',
                  False, 58, 'Client Finished · handshake keys',
                  f'The server verifies Finished and can process {alpn} requests on this connection.')


def _page():
    packets = []
    front = _TCP(packets, ('pc','edge'), (_CLIENT,_EDGE), 52144, (11000,72000))
    front.open(_NAME,'h2','Connect to the edge','Your laptop','the Warsaw cache')
    phase = 'Request the page'
    front.send(phase, 'Start HTTP/2',
               'The browser identifies HTTP/2 inside TLS with a fixed 24-byte preface followed by its connection settings.',
               False, 55, 'HTTP/2 client preface · SETTINGS on stream 0 · empty settings list',
               'The proxy verifies the preface and accepts the default settings.')
    front.send(phase, 'Exchange settings',
               'The proxy sends its own settings and acknowledges the browser’s in a second HTTP/2 frame.',
               True, 40, 'HTTP/2 stream 0 · SETTINGS followed by SETTINGS ACK',
               'The browser applies the settings. It can acknowledge them and request the page together.')
    front.send(phase, 'Follow the GET across the fibre network',
               'The browser requests the report on stream 1. Follow this segment from the laptop through the optical network and the exchange.',
               False, 106, 'SETTINGS ACK · HEADERS stream 1 · GET https://www.atlas.example/report · END_HEADERS, END_STREAM',
               'The Warsaw edge decrypts the request and checks the cache key. Its copy is missing, so it must fetch the report.', expand=True)
    front.send(phase, 'Confirm the request bytes',
               'The edge confirms delivery at the TCP layer while the browser waits for an HTTP response.',
               True, 0, 'No data · cumulative TCP ACK',
               'The laptop can retire the transmitted bytes. Stream 1 still needs a response.')

    # The inter-cache connection was already open, with stream 7 available.
    fill = _TCP(packets, ('edge','tier'), ('2001:db8:21::80','2001:db8:30::80'), 54321, (9031,13020))
    fill.send('Check the upper cache', 'Ask Frankfurt for a copy',
              'The edge acts as a new client. It reuses an existing encrypted HTTP/2 connection to the upper cache.',
              False, 96, 'HEADERS stream 7 · GET https://www.atlas.example/report · END_HEADERS, END_STREAM',
              'The upper cache also misses. It will contact the origin with a separate TCP connection and its own TLS keys.')
    fill.send('Check the upper cache', 'Acknowledge the cache request',
              'Frankfurt acknowledges TCP bytes on its own TCP connection while it starts the origin fetch.',
              True, 0, 'No data · cumulative TCP ACK',
              'The edge keeps the link between upstream stream 7 and browser stream 1.')

    origin = _TCP(packets, ('tier','origin'), ('2001:db8:31::80','2001:db8:40::10'), 55012, (3000,44000))
    origin.open('origin.atlas.example','http/1.1','Connect to the origin','The upper cache','NGINX')
    phase = 'Fetch and fill'
    origin.send(phase, 'Request a static file',
                'The proxy rewrites the host for the configured backend. This connection uses HTTP/1.1, so the proxy serializes a request line and headers.',
                False, 112, 'GET /report HTTP/1.1 · Host origin.atlas.example',
                'NGINX decrypts the request and finds the small HTML file on disk. A static response needs no database query.')
    origin.send(phase, 'Return a cacheable response',
                'NGINX supplies a 184-byte report and permits shared caches to reuse it for one minute. TCP acknowledges the request in the same segment.',
                True, 408, 'HTTP/1.1 200 OK · Content-Length 184 · Cache-Control public, max-age=60 · ETag "r7" · HTML',
                'Frankfurt checks the response length and freshness rules. It stores the file with its metadata for later requests.')
    origin.send(phase, 'Acknowledge the origin bytes',
                'The proxy acknowledges the response on the origin socket and keeps that connection available for another request.',
                False, 0, 'No data · cumulative TCP ACK',
                'NGINX can release the acknowledged TCP bytes. It has no connection to the original browser.')
    fill.send(phase, 'Fill the Warsaw cache',
              'Frankfurt returns the same representation in HTTP/2 frames. Each proxy constructs the bytes for its own connection.',
              True, 284, 'Stream 7 · HEADERS status 200 · max-age=60 · ETag "r7" · DATA 184 B · END_STREAM',
              'Warsaw verifies and stores the response. It can now answer the waiting browser and advertise HTTP/3 for later visits.')
    fill.send(phase, 'Confirm the fill',
              'Warsaw acknowledges the inter-cache transfer. The browser has yet to receive the page.',
              False, 0, 'No data · cumulative TCP ACK',
              'The upper cache retires the acknowledged bytes. Its copy stays available until it becomes stale.')

    phase = 'Display the report'
    front.send(phase, 'Follow the encrypted reply home',
               'The edge builds a response for stream 1 and encrypts it with the laptop’s session keys. Here the return route retraces the access path.',
               True, 316, 'Stream 1 · HEADERS status 200 · max-age=60 · ETag "r7" · Alt-Svc h3=":443" · DATA 184 B · END_STREAM',
               'The laptop verifies the TLS record, decodes the HTTP/2 frames and gives the page to the browser. The browser displays the report.', expand=True)
    front.send(phase, 'Confirm the final bytes',
               'The displayed report came from three separate connections. This acknowledgement belongs only to the browser and the edge.',
               False, 0, 'No data · cumulative TCP ACK',
               'The edge retires the acknowledged bytes. The browser may reuse this connection for another request.')
    return dict(
        id='fibre-https', title='Open a web page over fibre', category='Web',
        intro='You open the report on your laptop. Both caches are empty. Watch the browser, two proxies and the origin cooperate to fetch one small page.',
        assumptions='The fibre session and DNS lookup are complete. TCP and TLS run on the same laptop. The GET and reply expand the IPv6 route. Shorter views show the first frame of each span and both AS changes. Orange documents the MIX2 interconnect. The selected path, private origin link, return route and test site are illustrative.',
        outcome='The report appears in the browser. Both caches can reuse it while fresh, and the browser has learned that the edge also supports HTTP/3.',
        nodes={**_FIBRE,'tcp':('Laptop TCP','web_tcp'),'tls':('Laptop TLS','web_tls'),
               'tier':('Frankfurt cache','hosting_tier'),'pni':('CDN border','hosting_pni'),
               'fra':('Hosting border','hosting_fra'),'origin':('NGINX origin','hosting_nginx')},
        packets=packets,
        sources=[_TPIX,_rfc(9293,'TCP'),_TLS,_rfc(9113,'HTTP/2'),_rfc(9112,'HTTP/1.1'),_CACHE,
                 ('Cloudflare · Tiered Cache','https://developers.cloudflare.com/cache/how-to/tiered-cache/'),
                 ('ITU-T · XGS-PON','https://www.itu.int/rec/T-REC-G.9807.1/en'),
                 _rfc(2516,'PPPoE'),_rfc(5072,'IPv6 over PPP'),_IPV6])


def _quic():
    packets = []
    # Independent packet number spaces for each sender at each level.
    numbers = {}

    def send(phase, title, story, back, level, frames, final):
        key = (back, level)
        number = numbers.get(key, 0)
        numbers[key] = number+1
        app = level == '1-RTT'
        local = 'h3' if app else 'quic'
        ips = f'{_EDGE} → {_CLIENT}' if back else f'{_CLIENT} → {_EDGE}'
        ports = '443 → 52991' if back else '52991 → 443'
        dcid = '1ca09a17b76efc80' if back else ('c90ab218471bc980' if len(packets)==0 else 'beef72a1630c1243')
        scid = 'beef72a1630c1243' if back else '1ca09a17b76efc80'
        cid = 'DCID '+dcid+('' if app else ' · SCID '+scid)
        udp = f'UDP {ports} · QUIC {level} · PN {number} · {cid}'
        if level == 'Initial':
            udp += ' · UDP payload 1200 B'
            content = 'Initial protection · '+frames+' · PADDING'
        else:
            content = 'Ciphertext · endpoints decode '+frames
        hops = _fibre_hops(back,ips,udp,content,'QUIC packet authentication tag, 16 B',
                           final,laptop=local,protocol=17)
        packets.append(_packet(phase,title,story,hops))

    phase = 'Start QUIC'
    send(phase, 'Use the HTTP/3 alternative',
         'Your browser remembers the edge offered HTTP/3 on port 443. It sends a UDP datagram padded to 1200 bytes of payload.',
         False,'Initial','v1 · CRYPTO ClientHello · SNI www.atlas.example · ALPN h3 · transport parameters',
         'The edge reads the offer and chooses a connection ID for later packets. QUIC Initial protection alone does not keep the server name secret.')
    send(phase, 'Acknowledge the first packet',
         'The edge confirms the client’s Initial and supplies its TLS key share. QUIC carries TLS messages directly in CRYPTO frames.',
         True,'Initial','v1 · ACK 0 · CRYPTO ServerHello · TLS 1.3 · TLS_AES_128_GCM_SHA256',
         'The browser derives handshake keys and uses the server’s source connection ID as its next destination ID.')
    send(phase, 'Confirm the server Initial',
         'The browser acknowledges the Initial in its own packet number space. This separate datagram also needs padding.',
         False,'Initial','v1 · ACK 0',
         'The edge knows the browser received ServerHello. It can stop retransmitting that handshake data.')
    send(phase, 'Authenticate the site',
         'Handshake packets start their own numbering at zero. The server selects HTTP/3 and sends its certificate and proof of identity.',
         True,'Handshake','CRYPTO · EncryptedExtensions (h3, transport parameters) · Certificate · CertificateVerify · Finished',
         'The browser verifies the chain, the name www.atlas.example and the handshake transcript before sending a request.')
    send(phase, 'Complete the TLS exchange',
         'The browser acknowledges the server’s Handshake packet and confirms that the two sides agree on the transcript.',
         False,'Handshake','ACK 0 · CRYPTO Finished',
         'The edge validates the client address from this Handshake packet and passes Finished to its TLS implementation.')
    send(phase, 'Confirm the client’s Finished',
         'The edge immediately acknowledges the Handshake packet before completing its own TLS checks.',
         True,'Handshake','ACK 0',
         'The client knows its Finished reached the edge. The server will explicitly confirm the handshake at the application encryption level.')

    phase = 'Open HTTP/3 streams'
    send(phase, 'Open the server control stream',
         'After checking Finished, the server confirms the handshake and sends HTTP/3 settings on a one-way stream. Application packets start a new sequence.',
         True,'1-RTT','HANDSHAKE_DONE · STREAM 3 offset 0 · control type 0x00 · SETTINGS',
         'The client confirms the handshake and reads the server’s settings. The server control stream remains open.')
    send(phase, 'Open the browser control stream',
         'The browser sends its own settings. The ACK confirms a QUIC packet. HTTP/3 has no separate SETTINGS acknowledgement.',
         False,'1-RTT','ACK 0 · STREAM 2 offset 0 · control type 0x00 · SETTINGS',
         'The edge reads the browser’s limits. Both endpoints use only static entries and literals for header compression here.')
    send(phase, 'Request the report on stream 0',
         'The browser reuses the authenticated connection and opens its first bidirectional stream. FIN ends only the request side.',
         False,'1-RTT','STREAM 0 offset 0 FIN · HEADERS · GET https://www.atlas.example/report',
         'The edge finds a matching cached report. Its age is 10 seconds, inside the 60-second freshness window.')
    send(phase, 'Request the icon on stream 4',
         'Without waiting for the report, the browser asks for the site icon on another stream over the same UDP socket.',
         False,'1-RTT','STREAM 4 offset 0 FIN · HEADERS · GET https://www.atlas.example/favicon.ico',
         'The edge has a fresh copy of the icon too. It can finish either stream first without asking the origin.')

    phase = 'Use the cached responses'
    send(phase, 'Receive the icon first',
         'The server acknowledges the browser packets in this space and returns the smaller resource first.',
         True,'1-RTT','ACK 0–2 · STREAM 4 offset 0 FIN · HEADERS status 200, Age 8, max-age=60 · DATA 96 B',
         'The browser authenticates the packet and associates the icon with stream 4. It can update the tab while the report is still in flight.')
    send(phase, 'Receive the report',
         'The edge returns the stored HTML on stream 0, with its remaining freshness determined by the response age.',
         True,'1-RTT','STREAM 0 offset 0 FIN · HEADERS status 200, Age 10, max-age=60, ETag "r7" · DATA 184 B',
         'The browser checks the packet tag, decodes the headers and body and displays the report. Independent streams still share congestion control.')
    send(phase, 'Acknowledge both deliveries',
         'One encrypted ACK covers both response packets. UDP provides no delivery receipts of its own.',
         False,'1-RTT','ACK range 0–2 · largest acknowledged 2',
         'The edge can release the acknowledged data. An ACK alone needs no reply. The connection can carry more streams.')

    return dict(
        id='quic-cache', title='Revisit a site over HTTP/3', category='Web',
        intro='You revisit the report ten seconds later. The edge has both the report and the site icon. See how two replies share a connection and finish in a different order.',
        assumptions='The browser kept DNS and Alt-Svc but evicted both objects. QUIC and HTTP/3 share one laptop socket. As in the fibre example, Orange hands traffic to MIX2, then Cloudflare receives it across TPIX. This inferred route shows each span’s first frame. The exchange adds no AS. The cache hit avoids the origin. Endpoints decode packet numbers and frames. We omit early data, Retry and loss.',
        outcome='The icon and report appear from the Warsaw cache. The browser opened two independent request streams without a new TCP connection or origin fetch.',
        nodes={'quic':('Laptop QUIC','web_quic'),'h3':('Laptop HTTP/3','web_h3'),
               'peer':_FIBRE['peer'],'border':_FIBRE['border'],'edge':_CDN},
        packets=packets,
        sources=[_TPIX,('Cloudflare · HTTP/3 at the edge','https://developers.cloudflare.com/speed/optimization/protocol/http3/'),
                 _IPV6,_rfc(9000,'QUIC transport'),_rfc(9001,'TLS in QUIC'),_rfc(9114,'HTTP/3'),
                 _rfc(7838,'Alternative services'),_CACHE])


def _dns():
    packets = []
    # Public DNS roles on distinct routed networks. Keep packet addresses
    # illustrative and put the real prefix evidence in the source list.
    nodes = {
        'stub': ('Laptop resolver','dns_stub'), 'rec': ('Orange resolver','dns_orange'),
        'root': ('K-root','dns_kroot'), 'tld': ('a-dns.pl','dns_pl'),
        'auth': ('kirdan.nask.pl','dns_kirdan')
    }
    ips = dict(stub='192.0.2.10',rec='192.0.2.53',root='198.51.100.1',tld='198.51.100.54',auth='203.0.113.55')
    # client, server, source port, transaction ID, name
    first = ('stub','rec',53603,'0xd071','nask.pl')
    root = ('rec','root',49902,'0x4381','pl')
    tld = ('rec','tld',61821,'0xbe45','nask.pl')
    auth = ('rec','auth',50213,'0x274d','nask.pl')
    repeat = ('stub','rec',57432,'0x115e','nask.pl')

    def send(phase, title, story, exchange, final, reply=''):
        client,server,port,tid,qname = exchange
        a,b = (server,client) if reply else (client,server)
        ports = f'53 → {port}' if reply else f'{port} → 53'
        flags = f'QR={int(bool(reply))} RD={int(client=="stub")}'
        if reply:
            flags += f' RA={int(server=="rec")} AA={int(server=="auth")} · NOERROR'
        content = f'DNS {tid} · {flags} · IN A {qname}.'
        if reply:
            content += ' · '+reply
        link = f'Ethernet · MAC {a} → local gateway · 0x0800 · sender side'
        network = f'IPv4 · {ips[a]} → {ips[b]} · initial TTL 64 · protocol 17'
        packets.append(_packet(phase,title,story,[
            (a,b,link,network,f'UDP {ports} · checksum enabled',content,_FCS,final)]))

    phase = 'Start a cold lookup'
    send(phase, 'Ask for the IPv4 address',
         'Your laptop asks Orange for the A record of nask.pl. RD requests recursion. This query stays on the access network.',
         first,'Orange records the client’s source port and ID. Its answer and delegation caches are empty, so it chooses a root server.')
    send(phase, 'Ask K-root about .pl',
         'Orange sends its own question to RIPE NCC’s K-root. Name minimisation reveals just the top-level label. The server sees a query from the resolver.',
         root,'K-root finds the .pl delegation. One of the listed nameservers is a-dns.pl.')
    send(phase, 'Follow the first referral',
         'K-root replies to Orange with the .pl nameservers and their addresses. The query ends here.',
         root,'Orange caches the delegation. The glue address lets it reach a-dns.pl. The website address is still unknown.',
         f'Authority pl. NS a-dns.pl. · glue a-dns.pl. A {ips["tld"]} · TTL 3600 s')

    phase = 'Find the authoritative server'
    send(phase, 'Ask a-dns.pl about nask.pl',
         'Orange starts a new exchange with NASK’s .pl anycast network. Routing determines which instance of a-dns.pl receives the query.',
         tld,'The parent zone delegates nask.pl to several servers. One name, kirdan.nask.pl, lives inside the child zone.')
    send(phase, 'Learn where the child zone lives',
         'The parent includes glue to break the circular dependency that would arise if the resolver first had to ask the child for its own address.',
         tld,'Orange stores the referral and chooses kirdan.nask.pl for its next query.',
         f'Authority nask.pl. NS kirdan.nask.pl. · glue kirdan.nask.pl. A {ips["auth"]} · TTL 1800 s')
    send(phase, 'Ask kirdan.nask.pl for the answer',
         'Orange sends the same question to the child server with a fresh source port and transaction ID. NASK uses different ASNs for these two DNS services.',
         auth,'The child nameserver finds the requested A record in its own zone and builds an authoritative answer.')
    send(phase, 'Cache the address for five minutes',
         'The authoritative answer sets AA. This small reply fits in one datagram, so there is no need to retry over TCP.',
         auth,'The resolver checks the source, ports, question and ID, then stores the IPv4 answer for up to 300 seconds.',
         'Answer nask.pl. A 203.0.113.80 · TTL 300 s')
    send(phase, 'Return the result to the laptop',
         'The resolver builds a new reply with the laptop’s original ID. RA indicates that recursion is available. The resolver is answering from its cache.',
         first,'The laptop matches the original question and gives the address to the application. This completes the lookup. No web connection has started.',
         'Answer nask.pl. A 203.0.113.80 · TTL 300 s')

    phase = 'Ask again after 45 seconds'
    send(phase, 'Repeat the lookup',
         'A second lookup skips the laptop’s own cache. The laptop chooses a new transaction ID and source port.',
         repeat,'The resolver finds the same name, class and type. Only 45 seconds of the five-minute lifetime have elapsed, so it skips the three upstream queries.')
    send(phase, 'See the remaining lifetime',
         'The DNS record’s lifetime has fallen from 300 to 255 seconds. This new IPv4 packet starts with its own TTL of 64.',
         repeat,'The laptop receives the same IPv4 address. This time one request and one reply inside Orange were enough.',
         'Answer nask.pl. A 203.0.113.80 · TTL 255 s')

    origins = [('Orange resolver', '194.204.159.0/24', 5617),
               ('K-root', '193.0.14.0/24', 25152),
               ('a-dns.pl', '192.102.225.0/24', 211655),
               ('kirdan.nask.pl', '195.187.128.0/17', 8308)]
    ris = [(f'RIPE RIS · {name} · AS{asn} · 19 Dec 2026, 08:00 UTC',
            f'https://stat.ripe.net/data/bgp-state/data.json?resource={prefix}&timestamp=2026-12-19T08:00:00')
           for name,prefix,asn in origins]

    return dict(
        id='dns-referrals', title='Look up a name twice', category='DNS',
        intro='Look up nask.pl twice. On the first attempt Orange contacts three other networks in separate exchanges. On the second it can answer locally.',
        assumptions='We model Orange querying K-root, a-dns.pl and kirdan.nask.pl itself. The 19 December 2026 RIS records identify network origins. Server selection and routes are inferred. Spans omit intermediate carriers and show the sender’s frame. Each referral shows one server. Packet addresses and lifetimes are examples. We omit DNSSEC and bypass the laptop cache.',
        outcome='The resolver needed eight packets to answer the first lookup and just two for the second. The fresh result is still usable for 255 seconds.',
        nodes=nodes, packets=packets,
        sources=[('Orange · Neostrada resolver','https://www.orange.pl/omnibook/konfiguracja-wlasnego-routera-adsl-vdsl'),
                 ('RIPE NCC · K-root anycast','https://hosted-dns.ripe.net/requirements/'),
                 ('IANA · .pl delegation','https://www.iana.org/domains/root/db/pl.html'),
                 ('NASK · nask.pl delegation and glue','https://rdap.dns.pl/domain/nask.pl'),
                 ('Google Public DNS · current nask.pl A record','https://dns.google/resolve?name=nask.pl&type=A'),
                 *ris,_rfc(1034,'Resolvers and delegation'),_rfc(1035,'DNS messages'),
                 _rfc(9156,'Query name minimisation'),_rfc(9471,'Referral glue')])


def stories():
    return [_page(), _quic(), _dns()]
