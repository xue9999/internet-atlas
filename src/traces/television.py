"""One screen, two delivery models. Addresses, topology and packet values are examples."""


_FCS = 'Ethernet FCS · CRC-32'
_TAG = ' · TLS record ends with a 16-byte GCM tag'


def _rfc(number, title):
    return (f'{title} · RFC {number}', f'https://www.rfc-editor.org/rfc/rfc{number}.html')


def _managed():
    """Bridge the receiver onto the TV subnet. Only the IP router decrements TTL."""
    packets = []
    nodes = {
        'box': ('IPTV set-top box', ''),
        'ont': ('Home fibre gateway', 'access_ont'),
        'drop': ('Home drop fibre', 'access_drop'),
        'split': ('Optical splitter', 'access_split'),
        'feed': ('Shared feeder fibre', 'access_feeder'),
        'olt': ('Optical line terminal', 'access_olt'),
        'switch': ('Metro switch', 'access_metro'),
        'router': ('Multicast router', 'o_bng'),
        'control': ('Channel guide', ''),
        'encoder': ('TV headend', ''),
        'screen': ('LG Smart TV', ''),
    }
    group = '239.42.0.7'
    group_mac = '01:00:5e:2a:00:07'
    receiver, guide, video = '192.0.2.42', '198.51.100.10', '198.51.100.20'

    def access(up, mac, network, transport, payload, last, kind='', tag=''):
        # The gateway bridges a dedicated TV port. The OLT selects this home's
        # logical channel for one downstream copy, without changing its IP group.
        route = ['box', 'ont', 'drop', 'split', 'feed', 'olt', 'switch', 'router']
        if not up:
            route.reverse()
        why = ({
            'ont': 'The dedicated TV port bridges the box into VLAN 420. The gateway adds the tag and puts the frame into its next upstream time slot.',
            'drop': 'The drop carries a burst of light from this home. The IP packet stays inside the Ethernet frame.',
            'split': 'The passive splitter combines light from the branches. Scheduling at the line terminal keeps upstream bursts apart.',
            'feed': 'The shared feeder carries this burst to the line terminal without opening any headers.',
            'olt': 'The line terminal reassembles the Ethernet frame and sends it towards the multicast router on VLAN 420.',
            'switch': 'The switch reads the destination MAC and sends the frame on the router uplink. The IP time limit stays unchanged.',
            'router': last,
        } if up else {
            'switch': 'The switch uses VLAN 420 and its forwarding table to select the line terminal uplink.',
            'olt': 'The line terminal maps the Ethernet frame into the logical channel assigned to this home.',
            'feed': 'The feeder carries one optical signal towards the splitter. The service frame is still inside XGEM.',
            'split': 'The splitter distributes optical power to every branch. It cannot read the channel number or choose subscribers.',
            'drop': 'Light reaches this home with the same XGEM port identifier and IP header.',
            'ont': 'The terminal accepts its assigned XGEM port, removes the optical framing and strips the TV VLAN tag for the box.',
            'box': last,
        })
        if kind == 'join':
            why['olt'] = 'The line terminal reads the report, associates this group with the subscriber port and bridges the report upstream.'
            why['switch'] = 'IGMP snooping adds the line terminal port to the group table. The report goes to the router port.'
        elif kind == 'leave':
            why['olt'] = 'The line terminal forwards the change upstream. This example keeps the entry while checking for remaining listeners.'
            why['switch'] = 'The switch sends the report to the router. A second listener on this branch could still need the group.'
        elif kind == 'stream':
            why['switch'] = 'The switch copies the frame only to ports with listeners. Follow the copy going to this line terminal.'
            why['olt'] = 'The line terminal matches the TV group and copies the frame into the subscribed home’s XGEM channel. Other homes can have separate copies.'
        elif kind == 'query':
            why['switch'] = 'The switch passes the router’s group query to the access branch so listeners can refresh their memberships.'
        hops = []
        for a,b in zip(route, route[1:]):
            optical = a in ('drop','split','feed') or b in ('drop','split','feed')
            vlan = 'untagged' if 'box' in (a,b) else 'VLAN 420'
            frame = f'Ethernet · {mac} · {vlan}'
            tail = _FCS
            if optical:
                frame = 'XGS-PON · XGEM port 7420 · ' + frame
                tail = 'XGEM header error check · optical error correction · Ethernet FCS'
            hops.append((a,b,frame,network,transport,payload,tail+tag,why[b]))
        return hops

    def control(name, story, up, tcp, body, end, tag=_TAG):
        src,dst = (receiver,guide) if up else (guide,receiver)
        ports = '49200 → 443' if up else '443 → 49200'
        transport = f'TCP · {ports} · {tcp}'
        ip = f'IPv4 · {src} → {dst} · TTL '
        if up:
            hops = access(True,'box → router',ip+'64',transport,body,
                          'The router strips VLAN 420. It routes the unicast packet to the guide subnet, decreases TTL and updates the IPv4 checksum.',tag=tag)
            hops.append(('router','control','Ethernet · router → guide',ip+'63',transport,body,_FCS+tag,end))
        else:
            hops = [('control','router','Ethernet · guide → router',ip+'64',transport,body,_FCS+tag,
                     'The router finds the box on its TV subnet. It decreases TTL, updates the checksum and addresses a new frame to the box.')]
            hops += access(False,'router → box',ip+'63',transport,body,end,tag=tag)
        packets.append(dict(phase='Choose a channel',name=name,story=story,hops=hops))

    control('Ask for channel 7', 'You choose channel 7 on the set-top box. It uses its existing secure connection to ask the guide where to find the stream.',
            True,'ACK · seq 8101 · ack 32001 · 192 B','TLS 1.3 · ciphertext · channel request visible only at endpoints',
            'The guide authenticates the TLS record, reads GET /channels/7 and checks the account’s channel package.')
    control('Get the multicast address', 'The guide returns a group address and UDP port just to this box. The pictures will come from a different machine.',
            False,'ACK · seq 32001 · ack 8293 · 384 B','TLS 1.3 · encrypted HTTP response · 384 B on TCP',
            f'The box decrypts HTTP 200 and learns group {group}, UDP port 5000 and the RTP format. It can now ask to receive this channel.')
    control('Acknowledge the guide', 'The box confirms that it received the guide bytes. The network has not yet started forwarding live video to this home.',
            True,'ACK · seq 8293 · ack 32385 · 0 B','TCP acknowledgement only',
            'The guide can release the acknowledged bytes from its TCP send buffer. It has no evidence yet that the picture is playing.',tag='')

    def report(join):
        mode = 'CHANGE_TO_EXCLUDE_MODE' if join else 'CHANGE_TO_INCLUDE_MODE'
        end = ('The router adds this TV interface to the channel’s outgoing interfaces. It already receives the feed, so it can forward the next datagram.' if join else
               'The router starts a last-listener check. It needs to know whether anyone else on this TV interface still wants channel 7.')
        packets.append(dict(
            phase='Join the channel' if join else 'Stop watching',
            name='Join the multicast group' if join else 'Leave the multicast group',
            story=('The box asks for every source sending to this group. Its empty exclusion list means it blocks none of them.' if join else
                   'You stop playback. The box now asks to include zero sources. This IGMPv3 state change withdraws its interest in the channel.'),
            hops=access(True,'box → 01:00:5e:00:00:16',
                        f'IPv4 · {receiver} → 224.0.0.22 · TTL 1 · Router Alert',
                        'IGMPv3 · IP protocol 2 · report 0x22 · checksum · no ports',
                        f'One group record · {mode} · {group} · 0 sources',end,'join' if join else 'leave')))
    report(True)

    # Seven 188-byte MPEG transport packets, 12-byte RTP header and 8-byte UDP header.
    transport = 'UDP · 5000 → 5000 · length 1336 B · RTP v2 · PT 33 · seq 42178'
    body = 'RTP · SSRC 0x09AF3421 · timestamp 2736000 at 90 kHz · 7 × 188 B MPEG-TS'
    ip = f'IPv4 · {video} → {group} · 1356 B · TTL '
    hops = [('encoder','router',f'Ethernet · headend → {group_mac}',ip+'16',transport,body,_FCS,
             'The router checks that the datagram arrived on the path back to the source. It makes a copy for the TV interface, decreases TTL and updates the checksum.')]
    hops += access(False,'router → '+group_mac,ip+'15',transport,body,
                   'The box checks the group and UDP port, uses RTP sequence numbers to spot gaps and buffers the transport packets. UDP sends no per-packet acknowledgement.','stream')
    packets.append(dict(phase='Play live video',name='Follow one live datagram',
                        story='The headend sends the programme once. The network copies it where paths to viewers diverge. One datagram carries only a small part of a picture.',hops=hops))
    packets.append(dict(
        phase='Play live video',name='Display the decoded picture',
        story='After many datagrams, the box has found the programme tables and a decodable starting frame. It synchronises audio and video using the stream timing.',
        hops=[('box','screen','HDMI · set-top box output → LG HDMI input',
               'Local display signal · no IP header','No UDP or RTP on this link',
               'Decoded picture and audio · example 1080p50','No Ethernet FCS on HDMI',
               'The LG TV displays the picture and plays the sound. The box handles the group membership, so the TV needs only the HDMI input for this service.')]))
    report(False)
    packets.append(dict(
        phase='Stop watching',name='Check for other viewers',
        story='The router queries this group twice, one second apart. Follow one query. No listener answers on this interface, so forwarding here stops when the timer expires.',
        hops=access(False,'router → '+group_mac,f'IPv4 · 192.0.2.1 → {group} · TTL 1 · Router Alert',
                    'IGMPv3 · IP protocol 2 · query 0x11 · max response 1 s',
                    f'Group {group} · 0 sources · QRV 2',
                    'The box has left the group and stays silent. The router and snooping switches retire the unused forwarding state. Other interfaces can still carry the channel.','query')))
    return dict(
        id='lg-iptv',title='Watch live IPTV on an LG TV',category='Video',
        intro='You tune to a live channel on an LG Smart TV connected by HDMI to a fibre provider’s set-top box. How does one stream serve many homes?',
        assumptions='The provider keeps the guide and multicast group 239.42.0.7 inside its managed TV service. No public AS handoff occurs. The box has an IPv4 lease, a gateway MAC and a secure guide session. Its TV port bridges the example VLAN 420. The router already receives the clear feed. This box is the sole listener on its subnet. Repeat reports, routine queries, RTCP and repeated media packets are condensed.',
        outcome='The box received the multicast stream and supplied the picture over HDMI. Leaving the group freed capacity on this branch without stopping the headend.',
        sources=[
            ('LG · Connect a set-top box over HDMI','https://www.lg.com/uk/support/product-support/troubleshoot/help-library/cs-CT00008333-20153096002102/'),
            ('ITU-T · XGS-PON and multicast','https://www.itu.int/epublications/publication/itu-t-g-9807-1-2023-amd-1-2025-05'),
            _rfc(2365,'Administrative multicast boundaries'), _rfc(9776,'IGMPv3 membership and queries'), _rfc(4541,'IGMP snooping'),
            _rfc(1112,'IPv4 multicast on Ethernet'), _rfc(2250,'MPEG transport packets in RTP'),
            _rfc(3551,'RTP payload type 33'), _rfc(8446,'TLS 1.3')],
        nodes=nodes,packets=packets)


def _hls():
    """Persistent HTTPS. Count actual illustrative TCP bytes, including skipped media."""
    nodes = {
        'tv': ('LG Smart TV app','hosting_tv'),
        'home': ('Home fibre gateway','access_ont'),
        'bng': ('Broadband gateway','o_bng'),
        'metro': ('Metro IP router','o_agg'),
        'edge': ('Cache router','records_edge'),
        'cdn': ('Video CDN cache','hosting_oca'),
    }
    packets = []
    device, resolver, server = '2001:db8:10::42', '2001:db8:10::1', '2001:db8:70::7'
    site = 'video.example'
    phase = 'Find the cache'
    packets.append(dict(
        phase=phase,name='Find the video service',
        story='You press Play in the LG TV app. The app has a playlist URL and needs the server’s IPv6 address.',
        hops=[('tv','home','Ethernet · TV → gateway · 0x86DD',f'IPv6 · {device} → {resolver} · HL 64',
               'UDP · 54820 → 53',f'DNS · ID 0x6A31 · RD=1 · AAAA {site}',_FCS,
               'The gateway’s DNS service has an unexpired answer cached from an earlier request. It can reply immediately.')]))
    packets.append(dict(
        phase=phase,name='Receive the edge address',
        story='The cached answer points to a copy of the video inside the access provider’s network. The app will still verify the server’s identity.',
        hops=[('home','tv','Ethernet · gateway → TV · 0x86DD',f'IPv6 · {resolver} → {device} · HL 64',
               'UDP · 53 → 54820',f'DNS · ID 0x6A31 · NOERROR · AAAA {server} · TTL 90 s',_FCS,
               'The TV matches the DNS transaction. The address lies outside the home subnet, so its next Ethernet destination is the gateway.')]))

    # L3 hop count is independent of the optical plant below PPPoE.
    path = ['tv','home','bng','metro','edge','cdn']
    mac = {'tv':'TV','home':'home','bng':'BNG','metro':'metro','edge':'edge','cdn':'cache'}
    # Relative sequence spaces start at zero and count each SYN once.
    seq = {'tv':0,'cdn':0}
    def send(name, story, sender, size, body, end, flags='ACK', tag='', skipped=0):
        up = sender=='tv'
        route = path if up else path[::-1]
        dst = route[-1]
        src_ip,dst_ip = (device,server) if up else (server,device)
        ports = '49231 → 443' if up else '443 → 49231'
        seq[sender] += skipped
        tcp = f'TCP · {ports} · {flags} · seq {seq[sender]}'
        if 'ACK' in flags:
            tcp += f' · ack {seq[dst]}'
        if 'SYN' in flags:
            tcp += ' · MSS 1432'
        tcp += f' · {size} B'
        seq[sender] += size + int('SYN' in flags)
        why = ({
            'home':'The gateway routes this packet into the active PPPoE session. It decreases the hop limit and keeps the TV’s IPv6 address.',
            'bng':'The broadband gateway removes PPPoE and PPP. It looks up the cache prefix and routes the IPv6 packet onto a new metro frame.',
            'metro':'The metro router selects its route towards the local cache. It decreases the hop limit and replaces the Ethernet addresses.',
            'edge':'The cache router sees a directly connected server. It reduces the hop limit and uses the server’s MAC on the media VLAN.',
            'cdn':end,
        } if up else {
            'edge':'The cache router looks up the home prefix, decreases the hop limit and sends a new frame towards the metro router.',
            'metro':'The metro router selects the broadband gateway for the subscriber prefix. The TCP endpoints stay the same as the link addresses change.',
            'bng':'The broadband gateway maps the delegated home prefix to session 0x2410. It routes the packet into PPP over Ethernet for this subscriber.',
            'home':'The home gateway removes PPPoE and PPP, decreases the hop limit and uses the TV’s MAC on the wired LAN.',
            'tv':end,
        })
        hops = []
        for i,(a,b) in enumerate(zip(route, route[1:])):
            encap = '0x86DD'
            if {a,b}=={'home','bng'}:
                encap = '0x8864 · PPPoE session 0x2410 · PPP 0x0057'
            if {a,b}=={'edge','cdn'}:
                encap = 'VLAN 620 · 0x86DD'
            frame = f'Ethernet · {mac[a]} → {mac[b]} · {encap}'
            ip = f'IPv6 · {src_ip} → {dst_ip} · HL {64-i} · NH 6'
            hops.append((a,b,frame,ip,tcp,body,_FCS+tag,why[b]))
        packets.append(dict(phase=phase,name=name,story=story,hops=hops))

    phase = 'Open a connection'
    send('Open a TCP connection','The TV chooses a temporary source port. A 1,492-byte PPP link leaves 1,432 bytes after basic IPv6 and TCP headers.',
         'tv',0,'No data · start TCP',
         'The cache listens on port 443. TCP records the TV’s initial sequence number and prepares its own synchronisation reply.','SYN')
    send('Accept the connection','The cache acknowledges the TV’s SYN and proposes its own starting sequence number. The example uses relative numbers.',
         'cdn',0,'No data · accept TCP',
         'The TV checks the acknowledgement. Its own SYN used one sequence number. The cache’s SYN does the same.','SYN, ACK')
    send('Complete the handshake','An acknowledgement travels back to the cache. Both endpoints now have a reliable stream of bytes.',
         'tv',0,'No application data',
         'The cache marks the connection established. TLS can now establish an authenticated channel on this stream.')

    phase = 'Secure the stream'
    send('Offer TLS 1.3','The TV names the service and offers HTTP/1.1. In this example the initial hello is visible in transit.',
         'tv',320,f'ClientHello · SNI {site} · ALPN http/1.1 · supported version TLS 1.3',
         'The cache chooses TLS 1.3 and a mutually supported cipher suite. It prepares its key share for this connection.')
    send('Agree on encryption','The server sends its key share. Both sides can now derive handshake keys for subsequent messages.',
         'cdn',128,'ServerHello · TLS 1.3 · TLS_AES_128_GCM_SHA256 · key share',
         'The TV derives the handshake keys. It still needs to authenticate the server certificate and the handshake transcript.')
    send('Read part of the server proof','The next encrypted record spans two TCP segments. This first part alone is insufficient to authenticate the record.',
         'cdn',1300,'TLS ciphertext · first half of a 2,600-byte handshake record',
         'The TV buffers this fragment. The record authentication tag will arrive with the rest of the encrypted data.')
    send('Verify the server','The remaining bytes complete the protected handshake record. Only the endpoints can inspect the certificate and the selected application protocol.',
         'cdn',1300,'TLS ciphertext · end of handshake record · protected server Finished',
         f'The TV authenticates the record, checks the negotiated HTTP/1.1 protocol, certificate chain, {site} name, signature and Finished message.',tag=_TAG)
    send('Finish the secure handshake','The TV proves it derived the same handshake secrets. Subsequent requests and responses use application traffic keys.',
         'tv',58,'TLS ciphertext · protected client Finished',
         'The server authenticates the client Finished. It can now accept encrypted HTTP requests over this connection.',tag=_TAG)

    def get(name, story, uri, result):
        send(name,story,'tv',160,'TLS 1.3 · encrypted request · path hidden from routers',
             f'The cache decrypts GET {uri} for {site}. '+result,tag=_TAG)

    phase = 'Choose a stream'
    get('Ask for the master playlist','The player requests a list of available encodings before it downloads any pictures.',
        '/clip/master.m3u8','A fresh copy of the master playlist is already on this server.')
    send('Compare the bitrates','The playlist describes two versions of the same eight-second clip. The app starts with the smaller one to reduce startup delay.',
         'cdn',624,'TLS 1.3 · encrypted application data',
         'After decryption the TV reads HTTP 200 and two EXT-X-STREAM-INF entries. Their peak bitrates are 2.2 and 6.8 Mb/s. The player chooses low.m3u8.',tag=_TAG)
    get('Find the first segment','The app requests the media playlist for its chosen bitrate using the same TCP connection.',
        '/clip/low.m3u8','The cached media playlist gives the playing order and durations of the segments.')
    send('Read the timeline','Each entry names a file containing four seconds of picture and sound together. The end marker tells the app this is a complete recording.',
         'cdn',480,'TLS 1.3 · encrypted application data',
         'The TV decrypts HTTP 200, two EXTINF entries of 4 seconds each and EXT-X-ENDLIST. It selects low-1.ts for the first four seconds.',tag=_TAG)

    def media(name, last_name, story, size, end):
        # A 192-byte HTTP header, TLS 1.3 records of up to 16 KiB plaintext,
        # no TLS padding. Each record adds 5 header + 1 type + 16 tag bytes.
        plain = size + 192
        wire = plain + 22*((plain+16383)//16384)
        full, last = divmod(wire,1400)
        send(name,story,'cdn',1400,'TLS ciphertext · start of the first media record',
             'The first TCP bytes enter the receive buffer. The TV can authenticate and decrypt each TLS record only after receiving it in full.')
        send(last_name,
             f'The middle {full-1:,} full TCP segments and their acknowledgements repeat the same path. This final packet completes the {size:,}-byte media file.',
             'cdn',last,'TLS ciphertext · last bytes of the media response',
             f'The TV verifies the final record. The HTTP 200 body now contains {size:,} bytes of MPEG-TS. '+end,
             tag=_TAG,skipped=(full-1)*1400)

    phase = 'Start playback'
    get('Request four seconds of video','The lower-rate playlist points to a sequence of ordinary HTTPS objects. The player requests the first one.',
        '/clip/low-1.ts','It finds the cached segment and prepares an HTTP 200 response with Content-Length 940000.')
    media('Begin receiving the clip','Finish buffering the first segment','The cache divides a large response across TLS records and TCP segments. Each packet travels to one TV.',
          940000,'The player reads the programme tables, buffers the first four seconds and starts decoding audio and video.')
    send('Acknowledge the first file','The TV has received four seconds of video in under one second. Its TCP acknowledgement confirms delivery of bytes. The app separately measures download speed.',
         'tv',0,'No application data · cumulative TCP ACK',
         'The cache releases acknowledged bytes. TCP cannot tell whether the viewer has seen a frame.')

    phase = 'Change quality'
    get('Try a higher bitrate','The measured throughput exceeds the larger stream’s peak rate. With a buffer available, the app requests the higher-quality playlist.',
        '/clip/high.m3u8','It finds the higher-rate playlist for the same recording.')
    send('Match the playback position','The player switches at an aligned segment boundary. It uses the media timeline to avoid skipping or repeating part of the clip.',
         'cdn',488,'TLS 1.3 · encrypted application data',
         'The TV decrypts HTTP 200 and locates high-2.ts at the four-second boundary. This encoding starts the segment with an independently decodable frame.',tag=_TAG)
    get('Ask for the next four seconds','The app changes the URL of its next request. The server and TCP connection stay the same.',
        '/clip/high-2.ts','It returns the cached object with Content-Length 3008000.')
    media('Receive the sharper picture','Complete the higher-rate segment','The second file covers the same duration as the first but consumes more bandwidth.',
          3008000,'The player queues the new segment immediately after the first. Its matching timestamps keep audio and video continuous.')
    send('Confirm delivery and finish','The TV returns a cumulative acknowledgement. It plays out the remaining buffer and stops at the end marker without requesting another file.',
         'tv',0,'No application data · final cumulative ACK for the clip',
         'The cache has received confirmation of all response bytes. The persistent connection may remain idle for another request.')

    return dict(
        id='lg-hls',title='Stream a clip in an LG TV app',category='Video',
        intro='You press Play in a webOS app. The LG Smart TV requests a short video in two pieces, choosing a sharper picture for the second half.',
        assumptions='The HLS exchange is illustrative. Netflix Open Connect provides the cache model. The appliance already holds both video segments. Cache fill and fallback to another site are separate exchanges. The webOS TV 24 example has wired IPv6, neighbour entries and a playlist URL. Fibre access uses PPPoE. TCP numbers are relative. Repeated segments and ACKs are condensed. HTTPS protects the example clip without separate content encryption.',
        outcome='The app played the entire clip and switched quality after four seconds. The cache sent encrypted unicast responses to this TV, while the player decided what to request next.',
        sources=[
            ('LG · webOS TV streaming support','https://webostv.developer.lge.com/develop/specifications/streaming-protocol-drm'),
            ('LG · TLS support and trust anchors','https://webostv.developer.lge.com/develop/specifications/tls'),
            ('Orange Polska · registered networks','https://cert.orange.pl/czym-jest-cert/'),
            ('Netflix · peering with AS2906','https://openconnect.netflix.com/en/peering/'),
            _rfc(8216,'HLS playlists and variant switching'),_rfc(9112,'Persistent HTTP/1.1'),
            _rfc(8446,'TLS 1.3'),_rfc(9293,'TCP sequence numbers and acknowledgements'),
            _rfc(2516,'PPP over Ethernet'),_rfc(5072,'IPv6 over PPP')],
        nodes=nodes,packets=packets)


def stories():
    return [_managed(),_hls()]
