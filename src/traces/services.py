"""Internet services. Packet fields describe examples, never provider captures."""


def _rfc(number, title):
    return (f'{title} · RFC {number}', f'https://datatracker.ietf.org/doc/html/rfc{number}')


def _packet(phase, name, story, *hops):
    return dict(phase=phase, name=name, story=story, hops=list(hops))


class _Stream:
    """Track independent TCP byte spaces. Data counts include any record overhead."""
    def __init__(self, client, server, seq=20001, ack=90001):
        self.ports = (client, server)
        self.next = [seq, ack]

    def segment(self, back, size=0, flags='ACK', ports=None):
        src, dst = ports or (self.ports[back], self.ports[not back])
        header = f'TCP · {src} → {dst} · {flags} · seq {self.next[back]}'
        if 'ACK' in flags:
            header += f' · ack {self.next[not back]}'
        self.next[back] += size + int('SYN' in flags)
        return header + f' · {size} B'


_FCS = 'Ethernet FCS · CRC-32'
_TLS = 'TLS 1.3 · 16 B AEAD tag'
# One unpadded example application record. Header, content type and tag.
_RECORD = 5 + 1 + 16


_ACCESS = [
    ('RIPEstat · Orange Polska AS5617', 'https://stat.ripe.net/data/as-overview/data.json?resource=AS5617'),
    ('RIPE Database · INEA AS13110 and AS5617 policy', 'https://rest.db.ripe.net/ripe/aut-num/AS13110.json'),
]


def _ipv4(host):
    return (f'Google Public DNS · {host} (current IPv4)', f'https://dns.google/resolve?name={host}&type=A')


def _ris(prefix):
    return (f'RIPE RIS · {prefix} on 19 Dec 2026',
            f'https://stat.ripe.net/data/bgp-state/data.json?resource={prefix}&timestamp=2026-12-19T08:00:00')


def _mail():
    nodes = {
        'pc': ('Your mail client', 'access_home'),
        'send': ('Gmail submission', 'hosting_submit'),
        'mta': ('Gmail queue', 'hosting_mta'),
        'dns': ('Internal resolver', ''),
        'shield': ('Cloudflare transit', ''),
        'mx': ('Fastmail MX', 'hosting_mx'),
        'store': ('Mailbox store', 'hosting_store'),
        'imap': ('Fastmail IMAP', 'hosting_imap'),
        'reader': ('Leo’s mail client', 'hosting_reader'),
    }
    ip = dict(pc='192.0.2.10', send='192.0.2.20', mta='192.0.2.25', dns='192.0.2.53',
              mx='198.51.100.25', store='198.51.100.40', imap='198.51.100.41', reader='203.0.113.8')
    packets = []
    phase = 'Submit your message'

    def emit(a, b, name, story, transport, body, result, tag=''):
        # Show the inner IP packet at each boundary. Magic Transit is an
        # inbound network path, not an SMTP or IMAP endpoint.
        local = {a, b} in ({'send', 'mta'}, {'mta', 'dns'}, {'mx', 'store'}, {'store', 'imap'})
        source = nodes[a][0] if local else 'Last router'
        ttl = 64 if local else (53 if a in ('pc', 'mta', 'reader') else 54)

        def span(start, end, router, limit, why):
            wire = f'Ethernet · {router} MAC → {nodes[end][0]} MAC · 0x0800'
            network = f'IPv4 · {ip[a]} → {ip[b]} · TTL {limit}'
            return (start, end, wire, network, transport, body, tag + _FCS, why)

        if (a, b) in (('mta', 'mx'), ('reader', 'imap')):
            hops = [
                span(a, 'shield', 'Upstream router', ttl + 1,
                     'Cloudflare filters traffic for Fastmail’s prefix and forwards this IP packet. The TCP connection still ends at Fastmail.'),
                span('shield', b, 'Fastmail router', ttl, result),
            ]
        else:
            hops = [span(a, b, source, ttl, result)]
        packets.append(_packet(phase, name, story, *hops))

    def exchange(a, b, client_port, server_port, **kwargs):
        tcp = _Stream(client_port, server_port, **kwargs)

        def send(back, name, story, body, result, *, mode='tls', size=None, flags='ACK'):
            start, end = (b, a) if back else (a, b)
            if mode == 'tls':
                size = (size if size is not None else len(body.encode()) + 2) + _RECORD
                body = 'TLS application ciphertext · endpoint decodes ' + body
            segment = tcp.segment(back, size or 0, flags)
            emit(start, end, name, story, segment, body, result, _TLS + ' · ' if mode == 'tls' else '')
        return send

    submit = exchange('pc', 'send', 52100, 465)
    queue = exchange('send', 'mta', 51101, 8443)
    relay = exchange('mta', 'mx', 54022, 25, seq=44100, ack=76200)
    delivery = exchange('mx', 'store', 50331, 2003)
    backend = exchange('imap', 'store', 50821, 993)
    client = exchange('reader', 'imap', 57400, 993)
    message = ('Date: Fri, 6 Mar 2026 10:17:00 +0100\r\nFrom: ana@sender.example\r\n'
               'To: leo@reader.example\r\nSubject: Lunch\r\nMessage-ID: <42@sender.example>\r\n\r\nNoon?\r\n')
    # A short trace header per processing stage. Only their sizes enter the display.
    trace = 'Received: from {} ([{}]) by {} with {}; Fri, 6 Mar 2026 10:17:01 +0100\r\n'
    relayed = trace.format('laptop.sender.example', ip['pc'], 'submit.sender.example', 'ESMTPSA') + message
    stored = 'Return-Path: <ana@sender.example>\r\n' + trace.format('out.sender.example', ip['mta'], 'mx1.reader.example', 'ESMTPS') + relayed

    def envelope(send, protocol, sender, receiver):
        send(False, 'Set the return address', f'{sender} starts a {protocol} transaction. A later delivery failure should go to this address.',
             'MAIL FROM:<ana@sender.example>', f'{receiver} checks the envelope sender separately from the visible From field.')
        send(True, 'Accept the sender', 'The server accepts this return address.',
             '250 2.1.0 OK', f'{sender} can now name a recipient.')
        send(False, 'Name the recipient', 'The envelope tells the server where to route the message.',
             'RCPT TO:<leo@reader.example>', f'{receiver} checks whether it can accept mail for this address.')
        send(True, 'Accept the recipient', 'This positive reply applies to the recipient address. The body still has to arrive.',
             '250 2.1.5 OK', f'{sender} moves to the data stage.')
        send(False, 'Ask to send the message', 'The sender requests permission to transfer the headers and body.',
             'DATA', f'{receiver} has an accepted recipient and prepares to receive text.')
        send(True, 'Invite the message body', 'The server switches from reading commands to reading the message.',
             '354 End with a dot on its own line', f'{sender} can send the message now.')

    envelope(submit, 'submission', 'Your client', 'The submission server')
    submit(False, 'Send “Noon?”', 'Your client sends the mail headers, a blank line and the message. A line containing only a dot ends the transfer.',
           'Subject: Lunch · body “Noon?” · terminating dot',
           'The submission server decodes the text and adds a Received header for the next transfer.', size=len(message) + 3)
    queue(False, 'Enqueue the mail', 'The first provider gives an internal queue a copy for later delivery.',
          'Internal enqueue · job 72 · envelope and message', 'The queue persists job 72 so delivery can survive a temporary outage.', size=len(relayed) + 96)
    queue(True, 'Confirm the queue write', 'The sending service can now take responsibility for the message.',
          'Job 72 stored', 'The submission server prepares a final SMTP reply on your original connection.')
    submit(True, 'Your provider accepts', 'Your app marks the message sent. Leo’s provider has yet to receive it.',
           '250 2.0.0 Queued as 72', 'The client stops retrying. The provider owns the remaining delivery work.')

    phase = 'Find the receiving service'
    for name, kind, query, port, tx, answer, reason in [
        ('Locate mail exchangers', 'MX', 'reader.example.', 53133, '0xb712',
         'MX 10 mx1.reader.example. · MX 20 mx2.reader.example.',
         'The queue picks mx1 first because 10 is the lower preference value. It still needs an IP address.'),
        ('Resolve the preferred host', 'A', 'mx1.reader.example.', 53134, '0xf114',
         'A 198.51.100.25', 'The queue uses the IPv4 result for a new TCP connection to port 25.'),
    ]:
        emit('mta', 'dns', name, 'The sender’s mail transfer agent asks its recursive resolver.',
             f'UDP · {port} → 53', f'DNS · ID {tx} · RD=1 · {kind} {query}',
             'The resolver finds an unexpired answer in its cache.')
        emit('dns', 'mta', f'Return the {kind} records', 'The reply echoes the transaction ID and goes back to the requesting port.',
             f'UDP · 53 → {port}', f'DNS · ID {tx} · QR=1 · RD=1 · RA=1 · NOERROR · {answer} · TTL 300 s', reason)

    phase = 'Open an SMTP relay'
    relay(False, 'Open TCP port 25', 'Gmail starts a new connection to Fastmail’s MX. In this example the SYN enters Cloudflare’s Magic Transit network first.',
          'No application bytes', 'The exchanger reserves state and chooses its own initial sequence number.', mode='tcp', flags='SYN')
    relay(True, 'Answer the connection', 'Fastmail acknowledges the SYN. The return route to Google is unknown and shown as one span.',
          'No application bytes', 'The outgoing server verifies the acknowledgement and learns the peer sequence number.', mode='tcp', flags='SYN, ACK')
    relay(False, 'Complete the handshake', 'TCP can now carry SMTP in both directions.',
          'No application bytes', 'The receiving server confirms that the return path works.', mode='tcp')
    for back, name, text, result in [
        (True, 'Greet the sending host', '220 mx1.reader.example ESMTP', 'The sending host waits for this greeting before identifying itself.'),
        (False, 'Ask about capabilities', 'EHLO out.sender.example', 'The exchanger composes a list of supported extensions.'),
        (True, 'Advertise TLS', '250-mx1.reader.example\r\n250 STARTTLS', 'The sending host sees that it can upgrade this connection.'),
        (False, 'Request encryption', 'STARTTLS', 'The exchanger prepares to switch the same TCP connection to TLS.'),
        (True, 'Allow the upgrade', '220 Ready to start TLS', 'The sender switches from SMTP lines to binary TLS records.'),
    ]:
        relay(back, name, 'The initial SMTP negotiation is visible to an observer along this path.',
              text.replace('\r\n', ' · '), result, mode='clear', size=len(text) + 2)
    relay(False, 'Offer TLS 1.3', 'The sender offers key shares and identifies the target host.',
          'ClientHello · SNI mx1.reader.example · TLS 1.3 · key share',
          'The receiver selects TLS settings and returns a key share and certificate.', mode='handshake', size=302)
    relay(True, 'Authenticate the exchanger', 'The server’s handshake flight is condensed here. Only the initial ServerHello is clear in this flight.',
          'ServerHello · encrypted extensions, Certificate, CertificateVerify and Finished · protected records carry AEAD tags',
          'The sender verifies the certificate for the expected host and checks the signed handshake and Finished.', mode='handshake', size=1296)
    relay(False, 'Confirm the handshake', 'The sending host returns its proof of the handshake.',
          'TLS 1.3 · encrypted Finished · 16 B record tag',
          'The receiver checks Finished. Both sides discard pre-upgrade SMTP capabilities.', mode='handshake', size=58)
    relay(False, 'Introduce the sender again', 'SMTP starts a fresh capability negotiation inside TLS.',
          'EHLO out.sender.example', 'The receiving server builds a post-upgrade capability list.')
    relay(True, 'Confirm secure SMTP', 'The server now permits the envelope transaction.',
          '250-mx1.reader.example · 250 ENHANCEDSTATUSCODES', 'The queue can transmit the envelope over this protected hop.',
          size=len('250-mx1.reader.example\r\n250 ENHANCEDSTATUSCODES\r\n'))

    phase = 'Transfer between providers'
    envelope(relay, 'relay', 'The outgoing server', 'The exchanger')
    relay(False, 'Relay the message', 'The queue sends a copy of the message with the same Message-ID under different TLS keys.',
          'Message-ID <42@sender.example> · body “Noon?” · terminating dot',
          'The exchanger checks its delivery policies and takes the message into a durable incoming queue.', size=len(relayed) + 3)
    relay(True, 'The second provider accepts', 'The receiving provider takes responsibility for delivery. This is an SMTP response, separate from a TCP byte acknowledgement.',
          '250 2.0.0 Accepted', 'The sending queue retires job 72. This tells it nothing about whether Leo read the message.')

    phase = 'Put it in the inbox'
    # An already authenticated provider-internal LMTP session has exchanged LHLO.
    envelope(delivery, 'local delivery', 'The exchanger', 'The mailbox service')
    delivery(False, 'Deliver to the mailbox', 'The receiving service adds its trace and submits the message to local delivery over LMTP.',
             'LMTP · Received header, message and terminating dot',
             'The mailbox service adds the return path, stores the message and assigns mailbox UID 901.', size=len(stored) - len('Return-Path: <ana@sender.example>\r\n') + 3)
    delivery(True, 'Confirm local delivery', 'LMTP returns a final status for each accepted recipient. There is one here.',
             '250 2.1.5 Delivered', 'The exchanger can remove this recipient from its local delivery queue.')

    phase = 'Synchronise Leo’s mail'
    for send, hop in [(backend, 'The IMAP frontend passes the new count to Leo’s session.'),
                      (client, 'Leo’s mail app sees that the selected folder now holds 18 messages.')]:
        send(True, 'Announce the new message', 'An existing IMAP session receives an untagged mailbox update.',
             '* 18 EXISTS', hop)
    for send, hop in [(client, 'The frontend decrypts Leo’s request and sends it down its separate mailbox connection.'),
                      (backend, 'The mailbox server selects message 18 and reads its UID and contents.')]:
        send(False, 'Fetch the new message', 'Leo’s client requests a local copy with BODY.PEEK so fetching alone need not mark it as read.',
             'A7 FETCH 18 (UID BODY.PEEK[])', hop)
    reply = f'* 18 FETCH (UID 901 BODY[] {{{len(stored)}}}\r\n{stored})\r\nA7 OK Done\r\n'
    for send, hop in [(backend, 'The frontend re-encrypts the IMAP reply for the client connection.'),
                      (client, 'Leo’s app verifies the TLS record, matches tag A7 and displays the subject and “Noon?”.')]:
        send(True, 'Return the inbox copy', 'The server returns the message bytes followed by a tagged completion.',
             f'* 18 FETCH · UID 901 · BODY[] literal {len(stored)} B · A7 OK', hop, size=len(reply))
    client(False, 'Acknowledge the bytes', 'The final TCP acknowledgement confirms the data reached Leo’s device.',
           'No application bytes', 'The IMAP frontend frees acknowledged send-buffer space. Reading the message is a separate user action.', mode='tcp')

    return dict(id='send-email', title='Send email across providers', category='Messaging',
        intro='You send “Noon?” through Gmail. Follow the SMTP transfer into Fastmail and the separate IMAP connection to Leo’s inbox.',
        assumptions=(
            'You use Orange and Leo uses INEA. Client labels identify access networks. Google’s queue uses an internal resolver with cached answers. '
            'Submission, queue, LMTP and IMAP sessions are already secure and authenticated. Leo has selected Inbox.\n\n'
            'On 21 Dec 2026, smtp.gmail.com resolved into 142.251.127.0/24 (Google AS15169). A Fastmail MX and imap.fastmail.com returned addresses in 103.168.172.0/24 (Fastmail AS151847). '
            'On 19 Dec at 08:00 UTC, 359 of 372 RIS paths for the latter prefix ended in AS13335 → AS151847. Fastmail documented inbound Cloudflare Magic Transit in 2023.\n\n'
            'We infer this ingress for SMTP and IMAP. Actual paths, including replies, can differ. Long arrows condense transit and show the final Ethernet frame. '
            'The addresses, domains and internal links are examples. Tunnel headers, routine ACKs and parts of TLS and mail headers are omitted.'),
        outcome='Leo’s app has the message. Each provider could process its own copy. The separate TLS sessions protected each transfer without providing end-to-end message encryption.',
        sources=[
            ('Google · Gmail submission', 'https://developers.google.com/workspace/gmail/imap/imap-smtp'),
            ('Fastmail · Mail exchangers', 'https://www.fastmail.com/help/articles/1500000280261/'),
            ('Fastmail · IMAP settings', 'https://www.fastmail.com/help/articles/1500000278342/'),
            ('Fastmail · How inbound Magic Transit works', 'https://www.fastmail.com/blog/partial-outage-on-30-june-2023/'),
            _ipv4('smtp.gmail.com'), _ipv4('in1-smtp.messagingengine.com'), _ipv4('imap.fastmail.com'),
            _ris('142.251.127.0/24'), _ris('103.168.172.0/24'), *_ACCESS,
            _rfc(5321, 'SMTP and MX selection'), _rfc(2034, 'SMTP enhanced status codes'), _rfc(3207, 'SMTP STARTTLS'), _rfc(8314, 'Implicit TLS'),
            _rfc(2033, 'Local mail transfer'), _rfc(9051, 'IMAP'), _rfc(8446, 'TLS 1.3')],
        nodes=nodes, packets=packets)


def _upload():
    nodes = {
        'pc': ('Branch computer', 'access_branch'),
        'sw': ('LAN switch', 'access_blan'),
        'ce': ('Branch firewall', 'access_branchce'),
        'pe': ('Branch VPN edge', 'o_branch'),
        'core': ('MPLS switch', 'o_vpn'),
        'hub': ('Cloud VPN edge', 'o_hub'),
        'gw': ('Cloud circuit', 'o_cloud'),
        'partner': ('Partner Interconnect', 'cloud_partner'),
        'vlan': ('VLAN attachment', 'cloud_attach'),
        'vpc': ('VPC forwarding', 'cloud_vpc'),
        'lb': ('Envoy proxy', 'cloud_lb'),
        'pod': ('Upload service', 'cloud_api'),
        'disk': ('Filestore share', 'cloud_files'),
    }
    packets = []
    frontend = _Stream(51021, 443, 30101, 57901)
    backend = _Stream(43682, 8443, 81201, 19701)
    nfs = _Stream(857, 2049, 72101, 60001)
    pc, vip, proxy, pod, server = '10.77.0.24', '10.74.0.10', '10.74.16.8', '10.76.2.11', '10.75.0.2'
    # The circuit and attachment are boundaries, not extra IP routers. Uniform
    # MPLS decrements the active label TTL, then propagates it to the inner IP.
    path = [
        ('pc', 'sw', 'PC → firewall · untagged', 64, '',
         'The switch learns the computer’s MAC address and adds the branch data VLAN on its uplink.'),
        ('sw', 'ce', 'PC → firewall · VLAN 110', 64, '',
         'The firewall matches the private frontend subnet. It routes the packet to the VPN and preserves the source IP.'),
        ('ce', 'pe', 'Firewall → branch PE · 0x0800', 63, '',
         'The provider edge looks up the destination in the company’s routing table and pushes a VPN label beneath a transport label.'),
        ('pe', 'core', 'Branch PE → core · 0x8847', 62, '16014 S0 TTL 62 / 24008 S1 TTL 62',
         'The next router reads the top label. As the penultimate transport hop it removes that label and passes TTL 61 to the VPN label.'),
        ('core', 'hub', 'Core → cloud PE · 0x8847', 62, '24008 S1 TTL 61',
         'The VPN label selects the tenant routing context. The cloud edge removes it and forwards the private IP packet with TTL 60.'),
        ('hub', 'gw', 'Cloud PE → Google edge · VLAN 310', 60, '',
         'The dedicated Ethernet circuit carries this frame to the partner handoff. The private addresses stay intact.'),
        ('gw', 'partner', 'Cloud PE → Google edge · VLAN 310', 60, '',
         'The partner maps the circuit to the provisioned attachment. The BGP session has already supplied the route.'),
        ('partner', 'vlan', 'Cloud PE → Google edge · VLAN 310', 60, '',
         'Orange hands the frame to Google Cloud over a private connection. The cloud edge matches the VLAN to the company’s VPC and removes the Ethernet framing.'),
        ('vlan', 'vpc', 'VPC ingress · attachment to tenant', 60, '',
         'The data plane uses the route to the internal frontend. Cloud Router distributed routes earlier and stays off the traffic path.'),
        ('vpc', 'lb', 'VPC delivery · frontend rule', 59, '',
         'Envoy verifies and decrypts the request. The URL selects a backend service with a healthy upload pod. The original TCP connection ends here.'),
    ]
    reply = [
        ('lb', 'vpc', 'VPC ingress · private frontend', 64, '',
         'The VPC looks up the branch prefix 10.77.0.0/24 and selects the route through Partner Interconnect.'),
        ('vpc', 'vlan', 'VPC egress · route to branch', 63, '',
         'The attachment maps the packet back onto the partner VLAN.'),
        ('vlan', 'partner', 'Google edge → cloud PE · VLAN 310', 63, '',
         'Google Cloud hands the return frame to Orange on the same private interconnect. The destination remains the branch computer’s private address.'),
        ('partner', 'gw', 'Google edge → cloud PE · VLAN 310', 63, '',
         'The Ethernet service selects the company’s circuit. No new TCP session starts here.'),
        ('gw', 'hub', 'Google edge → cloud PE · VLAN 310', 63, '',
         'The cloud edge matches the branch route in this tenant’s VPN and imposes the return labels.'),
        ('hub', 'core', 'Cloud PE → core · 0x8847', 62, '16027 S0 TTL 62 / 24177 S1 TTL 62',
         'The core removes the transport label toward the branch. Its VPN label differs from the one used toward the cloud.'),
        ('core', 'pe', 'Core → branch PE · 0x8847', 62, '24177 S1 TTL 61',
         'The branch edge consumes the VPN label and selects the correct customer circuit.'),
        ('pe', 'ce', 'Branch PE → firewall · 0x0800', 60, '',
         'The firewall matches this reply to the open HTTPS flow and routes it onto the branch LAN.'),
        ('ce', 'sw', 'Firewall → PC · VLAN 110', 59, '',
         'The LAN switch removes the tag on the access port. The IP hop count stays unchanged.'),
        ('sw', 'pc', 'Firewall → PC · untagged', 59, '',
         'The browser verifies the TLS record and reads the success response for this upload.'),
    ]

    def across(back, phase, name, story, body, size, ack=False):
        a, b = (vip, pc) if back else (pc, vip)
        segment = frontend.segment(back, 0 if ack else size + _RECORD)
        hops = []
        for src, dst, frame, ttl, stack, why in (reply if back else path):
            virtual = frame.startswith('VPC')
            link = frame if virtual else 'Ethernet · ' + frame
            network = (f'MPLS · {stack} · ' if stack else '') + f'IPv4 · {a} → {b} · TTL {ttl}'
            tail = ('Virtual handoff · no exposed frame trailer' if virtual else _FCS)
            if not ack:
                tail = _TLS + ' · ' + tail
            elif dst == 'lb':
                why = 'Envoy matches the acknowledgement to its frontend socket and releases the acknowledged response bytes.'
            hops.append((src, dst, link, network, segment, body, tail, why))
        packets.append(_packet(phase, name, story, *hops))

    def local(src, dst, name, story, network, segment, body, why, secure=False):
        trailer = (_TLS + ' · ' if secure else '') + 'Virtual link · no exposed FCS'
        packets.append(_packet('Write the file' if 'disk' in (src, dst) else 'Confirm the upload' if dst == 'lb' else 'Proxy the request',
            name, story, (src, dst, f'Virtual Ethernet · {nodes[src][0]} → {nodes[dst][0]} · 0x0800', 'IPv4 · ' + network,
                          segment, body, trailer, why)))

    across(False, 'Cross the private WAN', 'Send the small CSV file',
           'Your browser sends a 512-byte inventory file in one HTTPS request. The file is small enough to fit in one TCP segment with its request headers.',
           'TLS ciphertext · endpoint decodes PUT /inventory/42.csv · Content-Length 512 · CSV bytes', 824)
    local('lb', 'pod', 'Start a separate request',
          'Envoy forwards the decoded request over its independent backend TLS session. The source now belongs to the proxy-only subnet.',
          f'{proxy} → {pod} · TTL 63', backend.segment(False, 940 + _RECORD),
          'TLS ciphertext · pod decodes PUT /inventory/42.csv · forwarded client address · 512 B file',
          'The pod authenticates the user, checks write permission and resolves the destination inside its mounted directory.', True)
    local('pod', 'disk', 'Create the file',
          'The backend asks the mounted NFS share for a new file under the inventory directory. The request ID will match its reply.',
          f'{pod} → {server} · TTL 63', nfs.segment(False, 192),
          'RPC CALL · XID 0x1001 · AUTH_SYS · NFSv3 CREATE · GUARDED · 42.csv',
          'The file server checks directory permissions and creates the file only if the name is free.')
    local('disk', 'pod', 'Return the file handle',
          'The server returns a handle. It identifies this file in later operations.',
          f'{server} → {pod} · TTL 63', nfs.segment(True, 280),
          'RPC REPLY · XID 0x1001 · NFS3_OK · handle H42',
          'The NFS client associates the opaque handle with the newly created file. Its contents still need writing.')
    local('pod', 'disk', 'Request a stable write',
          'The application writes and synchronises the 512 bytes. This example client requests stable storage in the WRITE itself.',
          f'{pod} → {server} · TTL 63', nfs.segment(False, 672),
          'RPC CALL · XID 0x1002 · NFSv3 WRITE · H42 · offset 0 · count 512 · FILE_SYNC · file data',
          'Filestore writes the data and required metadata to stable storage before returning success. NFSv3 itself adds no payload encryption.')
    local('disk', 'pod', 'Confirm all 512 bytes',
          'The NFS reply carries the count and stability result. A TCP acknowledgement alone could not establish either.',
          f'{server} → {pod} · TTL 63', nfs.segment(True, 168),
          'RPC REPLY · XID 0x1002 · NFS3_OK · count 512 · committed FILE_SYNC · write verifier',
          'The pod checks the full count and FILE_SYNC. No separate NFS COMMIT is needed for this write.')
    local('pod', 'lb', 'Report creation to Envoy',
          'The application now returns its HTTP result on the backend connection.',
          f'{pod} → {proxy} · TTL 63', backend.segment(True, 134 + _RECORD),
          'TLS ciphertext · Envoy decodes HTTP/1.1 201 Created · Location /inventory/42.csv',
          'Envoy decrypts the backend reply and prepares a fresh record on the still-open client connection.', True)
    across(True, 'Return to the branch', 'Return HTTP 201',
           'The frontend response acknowledges the request bytes and reports success. Its source is the private application address the browser originally contacted.',
           'TLS ciphertext · browser decodes HTTP/1.1 201 Created · Location /inventory/42.csv', 175)
    across(False, 'Return to the branch', 'Acknowledge the response',
           'Your computer confirms receipt to Envoy on the existing frontend connection.',
           'No application bytes · TCP acknowledgement only', 0, ack=True)

    return dict(id='private-upload', title='Upload a file over a private WAN', category='Cloud',
        intro='You drop a small inventory file into your company portal. The browser sends it from a branch to a private application in Warsaw.',
        assumptions='Orange Poland provides Layer 3 Partner Interconnect in Warsaw. In this example the upload crosses a private VLAN into Google Cloud. Cloud Router uses AS16550 to exchange routes and stays off the packet path. DNS, neighbours, BGP, sign-in, both HTTPS sessions and the NFSv3 mount are ready. Circuit and attachment show logical boundaries. The MPLS core uses one transit router and uniform TTL. Labels and sizes are illustrative. Intermediate pure ACKs are omitted.',
        outcome='The browser shows a completed upload after the file server confirms a stable write. The browser talks to a proxy, the proxy talks to the pod, and the pod writes to a private file share.',
        sources=[
            ('Google Cloud · Orange Poland in Warsaw', 'https://docs.cloud.google.com/network-connectivity/docs/interconnect/concepts/service-providers'),
            ('Google Cloud · Partner Interconnect', 'https://docs.cloud.google.com/network-connectivity/docs/interconnect/concepts/partner-overview'),
            ('Google Cloud · Cloud Router ASN for partner VLANs', 'https://docs.cloud.google.com/network-connectivity/docs/interconnect/how-to/partner/creating-vlan-attachments'),
            ('Google Cloud · Internal Application Load Balancer', 'https://docs.cloud.google.com/load-balancing/docs/l7-internal'),
            ('Google Cloud · Filestore', 'https://docs.cloud.google.com/filestore/docs/overview'),
            _rfc(3443, 'MPLS hop limits'), _rfc(4364, 'IP VPNs over MPLS'), _rfc(1813, 'NFSv3 stable writes'),
            _rfc(9110, 'HTTP semantics')],
        nodes=nodes, packets=packets)


def _audio():
    nodes = {
        'a': ('Your browser', 'access_home'),
        'gw': ('Home gateway', 'access_ont'),
        'stun': ('Cloudflare STUN', ''),
        'signal': ('Call signalling', 'hosting_app'),
        'b': ('Mia’s browser', 'web_browser'),
    }
    ip = dict(a='192.168.1.7', gw='192.0.2.7', stun='203.0.113.47', signal='203.0.113.80', b='198.51.100.40')
    ports = dict(a=49170, gw=62001, stun=3478, b=49222)
    websocket = {'a': _Stream(53001, 443, 72001, 91001), 'b': _Stream(53002, 443, 30001, 40401)}
    packets = []
    phase = 'Find reachable addresses'

    def send(a, b, name, story, body, result, *, ws=0, integrity=''):
        # WebSocket sessions are independent of one another and of media UDP.
        if ws:
            stream = websocket[b if a == 'signal' else a]
            segment = stream.segment(a == 'signal', ws + _RECORD)
            public = segment.replace('53001', '64120')
            body = 'TLS ciphertext · endpoint decodes WebSocket ' + body
            integrity = _TLS + ' · '
        else:
            segment = f'UDP · {ports[a]} → {ports[b]}'
            public = segment.replace('49170', '62001')
        hops = []

        def hop(src, dst, start, end, ttl, transport, frame, why):
            hops.append((src, dst, f'Ethernet · {frame} · 0x0800',
                         f'IPv4 · {ip[start]} → {ip[end]} · TTL {ttl}', transport,
                         body, integrity + _FCS, why))

        if a == 'a':
            mapping = 'TCP 53001 → 64120' if ws else 'UDP 49170 → 62001'
            hop('a', 'gw', 'a', b, 64, segment, 'PC MAC → gateway MAC',
                f'The gateway translates the source to 192.0.2.7 and maps {mapping}. It adjusts checksums before routing onward.')
            hop('gw', b, 'gw', b, 53, public, f'Last router MAC → {nodes[b][0]} MAC', result)
        elif b == 'a':
            mapping = 'TCP 64120 → 53001' if ws else 'UDP 62001 → 49170'
            hop(a, 'gw', a, 'gw', 52, public, 'ISP edge MAC → gateway MAC',
                f'The gateway matches the incoming flow, rewrites the destination to 192.168.1.7 and maps {mapping}. It updates checksums.')
            hop('gw', 'a', a, 'a', 51, segment, 'Gateway MAC → PC MAC', result)
        else:
            hop(a, b, a, b, 54, public, f'Last router MAC → {nodes[b][0]} MAC', result)
        packets.append(_packet(phase, name, story, *hops))

    def gather(who, tx, mapped, reason):
        send(who, 'stun', 'Ask how the browser appears',
             'The browser asks Cloudflare’s STUN service which address it sees for the UDP socket intended for audio.',
             f'STUN · Binding request 0x0001 · cookie 0x2112A442 · ID {tx}',
             'The STUN server reads the arriving source address and port and returns them in a matching response.')
        send('stun', who, 'Learn the public endpoint', 'The browser matches the 96-bit transaction ID before decoding the address.',
             f'STUN · success 0x0101 · ID {tx} · XOR-MAPPED-ADDRESS decodes to {mapped}', reason)

    gather('a', '76a14b9e53fd09b153c7dda2', '192.0.2.7:62001',
           'Your browser saves a server-reflexive candidate. Another network can try this public address instead of your private address.')
    phase = 'Agree on the call'
    offer = 'offer · Opus PT 111 · ICE ufrag ana1 · candidate 192.0.2.7:62001 · fingerprint A · setup actpass'
    send('a', 'signal', 'Offer an audio call', 'You allow microphone access. The app sends its SDP offer to a signalling server hosted at Hetzner. It includes audio formats, ICE credentials and a certificate fingerprint.',
         offer, 'The call service decrypts the signalling message, looks up Mia’s session and relays the offer.', ws=981)
    send('signal', 'b', 'Ring Mia’s browser', 'The service writes a new WebSocket frame on its separate connection to Mia.',
         offer, 'Mia accepts. Her browser chooses Opus and prepares its own ICE credentials and certificate.', ws=977)
    gather('b', '4989bcc64cfd23f5068db304', '198.51.100.40:49222',
           'Mia already has this public address and port. Her ICE agent drops the redundant server-reflexive candidate.')
    answer = 'answer · Opus PT 111 · ICE ufrag mia2 · candidate 198.51.100.40:49222 · fingerprint B · setup active'
    send('b', 'signal', 'Accept the call', 'Mia’s answer chooses the active DTLS role. Her browser will send the first DTLS handshake packet.',
         answer, 'The signalling service receives the answer for your call and prepares its outgoing frame.', ws=951)
    send('signal', 'a', 'Deliver the answer', 'The browsers now know each other’s candidate addresses, fingerprints and ICE credentials.',
         answer, 'Your browser pairs its local socket with Mia’s candidate. It still has to test reachability.', ws=947)

    phase = 'Check the direct path'

    def check(origin, receiver, tx, name, reason, nominate=False):
        role, username, address = (('ICE-CONTROLLING', 'mia2:ana1', '192.0.2.7:62001') if origin == 'a'
                                   else ('ICE-CONTROLLED', 'ana1:mia2', '198.51.100.40:49222'))
        suffix = ' · USE-CANDIDATE' if nominate else ''
        protection = 'STUN MESSAGE-INTEGRITY and FINGERPRINT · '
        send(origin, receiver, name, reason,
             f'STUN Binding · ID {tx} · USERNAME {username} · PRIORITY 1862270975 · {role}{suffix}',
             'The peer verifies the short-term ICE credential and recognises the nominated pair.' if nominate else
             'The peer authenticates this check using its ICE password and prepares a reply to the observed source.',
             integrity=protection)
        send(receiver, origin, 'Confirm the selected pair' if nominate else 'Confirm reachability',
             'The peer replies directly with an authenticated Binding success. The STUN discovery service is outside this exchange.',
             f'STUN success · ID {tx} · XOR-MAPPED-ADDRESS decodes to {address}',
             'Both browsers can now use this nominated pair for secure media.' if nominate else
             'The sender verifies the response origin, ID and integrity. The tested path works in both directions.',
             integrity=protection)

    check('a', 'b', '216b4f8906e39d47c154ddac', 'Test Mia’s address',
          'Your controlling ICE agent tests Mia’s port. The outbound request allows replies through your home gateway.')
    check('b', 'a', '5a1468bc071bf79431a498ce', 'Check the reverse direction',
          'Mia’s controlled agent runs its own triggered connectivity check with a fresh transaction ID.')
    check('a', 'b', '9c06407103e448b18da437bf', 'Nominate the working pair',
          'Your browser repeats the check with the nomination flag. The direct path works, so no TURN relay is needed.', True)

    phase = 'Secure the audio'
    send('b', 'a', 'Start the DTLS handshake',
         'Mia’s browser starts DTLS on the selected UDP ports. A handshake extension offers protection profiles for the media.',
         'DTLS 1.2 · epoch 0 · ClientHello · use_srtp',
         'Your browser selects a common DTLS cipher and SRTP profile. This example omits the optional cookie exchange.')
    send('a', 'b', 'Send your browser certificate',
         'Your browser returns its certificate and requests Mia’s. Several handshake records are shown as one flight.',
         'DTLS · ServerHello · SRTP_AES128_CM_HMAC_SHA1_80 · Certificate · ServerKeyExchange · CertificateRequest · ServerHelloDone',
         'Mia’s browser checks the certificate fingerprint against your SDP offer and verifies the signed key exchange.')
    send('b', 'a', 'Verify Mia’s browser certificate',
         'Mia’s browser supplies its certificate, key exchange and proof it holds the private key for the signalled fingerprint.',
         'DTLS · Certificate · ClientKeyExchange · CertificateVerify · ChangeCipherSpec · encrypted Finished',
         'Your browser compares the certificate with fingerprint B, verifies the signature and checks Finished.',
         integrity='DTLS Finished record · AEAD tag · ')
    send('a', 'b', 'Finish and derive media keys',
         'Both browsers can derive separate sending and receiving keys from DTLS. The handshake records end here.',
         'DTLS · ChangeCipherSpec · epoch 1 encrypted Finished',
         'Mia verifies Finished. Each side now protects RTP and RTCP directly with the negotiated keys.',
         integrity='DTLS Finished record · AEAD tag · ')

    phase = 'Hear each other'
    profile = 'SRTP authentication tag · 80 bits · '
    send('a', 'b', 'Send your first audio frame',
         'You say hello. Your browser sends 20 ms of encrypted Opus audio towards Mia on INEA. The selected path bypasses both the STUN and signalling servers.',
         'SRTP · RTP v2 · PT 111 · SSRC 0x23afd801 · seq 15001 · timestamp 672000 · Opus ciphertext',
         'Mia checks the tag and replay window, decrypts the payload and queues the frame for timed playback.', integrity=profile)
    send('a', 'b', 'Advance the audio clock',
         'Another 20 ms advances the 48 kHz RTP timestamp by 960. The next packet leaves without waiting for a TCP acknowledgement.',
         'SRTP · RTP v2 · PT 111 · SSRC 0x23afd801 · seq 15002 · timestamp 672960 · Opus ciphertext',
         'Mia’s jitter buffer puts the frames in order. Her decoder turns the Opus data back into audio for the speakers.', integrity=profile)
    send('b', 'a', 'Hear Mia reply',
         'Mia speaks. Her stream has a separate source identifier, packet sequence and timestamp clock.',
         'SRTP · RTP v2 · PT 111 · SSRC 0xc85977a2 · seq 8203 · timestamp 381600 · Opus ciphertext',
         'Your browser authenticates and decrypts the frame, buffers it against arrival jitter and plays Mia’s voice.', integrity=profile)
    send('b', 'a', 'Report media quality',
         'While the conversation continues, Mia’s browser sends a protected RTCP sender report with a reception block for your stream.',
         'SRTCP · PT 200 · SSRC 0xc85977a2 · encrypted sender info, reception report and SDES',
         'Your browser verifies the control packet and reads loss and jitter estimates. This feedback covers a stream. Individual audio packets need no ACK.',
         integrity='SRTCP · E=1 · index 0 · 80-bit auth tag · ')

    phase = 'End the call'
    send('a', 'signal', 'Hang up', 'You end the call. Your app stops its microphone track and tells the call service to close the session.',
         'hangup · call 42', 'The service closes the call record and relays the event to Mia.', ws=49)
    send('signal', 'b', 'Close the peer connection', 'The app delivers the hangup event using the original signalling connection.',
         'hangup · call 42', 'Mia’s app stops its media tracks and releases the peer connection.', ws=45)
    send('signal', 'a', 'Confirm call closure', 'The call service acknowledges your hangup request.',
         'closed · call 42', 'Your browser dismisses the call screen. The idle home UDP mapping can expire.', ws=44)

    return dict(id='webrtc-audio', title='Make a browser audio call', category='Voice',
        intro='You call Mia from your laptop. The browsers use a shared service to set up the call and then exchange encrypted audio directly.',
        assumptions=(
            'Your gateway uses Orange AS5617. Mia has a public IPv4 address on INEA AS13110. Those labels identify access networks. '
            'INEA publishes a routing policy with Orange. Direct audio means no media relay. Transit providers can still carry the packets.\n\n'
            'This example app hosts signalling at Hetzner AS24940. Both browsers use stun.cloudflare.com on UDP 3478 for discovery. '
            'Its IPv4 answer on 21 Dec 2026 fell in 162.159.207.0/24, originated by Cloudflare AS13335 in the 19 Dec RIS sample. '
            'The routes are inferred. Long spans show the final Ethernet hop.\n\n'
            'DNS is complete, secure WebSockets are open and the home NAT reuses one UDP mapping. Addresses and ICE values are illustrative. '
            'SDP, DTLS flights, repetitive media, TCP ACKs and teardown are condensed.'),
        outcome='The call ends after both of you hear speech. The call service handled the invitations and hangup. The peer path carried encrypted audio with visible RTP timing and sequence fields.',
        sources=[('Cloudflare · STUN service and ports', 'https://developers.cloudflare.com/realtime/turn/'),
                 _ipv4('stun.cloudflare.com'), _ris('162.159.207.0/24'), *_ACCESS,
                 ('RIPEstat · Hetzner AS24940', 'https://stat.ripe.net/data/as-overview/data.json?resource=AS24940'),
                 _rfc(8825, 'WebRTC overview'), _rfc(8445, 'ICE checks and nomination'), _rfc(8489, 'STUN'),
                 _rfc(5763, 'DTLS roles and fingerprints'), _rfc(5764, 'DTLS-SRTP'), _rfc(3711, 'SRTP and SRTCP'),
                 _rfc(7587, 'Opus over RTP'), _rfc(8827, 'WebRTC security architecture')],
        nodes=nodes, packets=packets)


def stories():
    return [_mail(), _upload(), _audio()]
