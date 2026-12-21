"""Public network identities, example service edges and packet-specific AS assignments."""

# Appended after the original source register so past reference numbers stay stable.
SOURCES = {
    'meta_as': ('Meta · PeeringDB', 'Meta AS32934', 'https://www.peeringdb.com/asn/32934',
                'The operator lists Facebook, Instagram, WhatsApp and Messenger. An exchange listing establishes presence only.'),
    'apple_as': ('Apple · PeeringDB', 'Apple AS714 · LINX LON1', 'https://www.peeringdb.com/asn/714',
                 'Apple lists IPv4 and IPv6 interfaces in London. A device made by Apple can reach other providers without using this network.'),
    'wa_proxy': ('WhatsApp', 'Chat proxy FAQ · forwarding destination',
                 'https://github.com/whatsapp/proxy/blob/main/FAQ.md',
                 'The public proxy documentation identifies g.whatsapp.net as an upstream chat endpoint.'),
    'wa_devices': ('Meta Engineering', 'How WhatsApp enables multi-device capability',
                   'https://engineering.fb.com/2021/07/14/security/whatsapp-multi-device/',
                   'Independent client connections and device-specific end-to-end encryption.'),
    'wa_noise': ('Meta Engineering', 'WhatsApp client and server channels',
                 'https://engineering.fb.com/2024/03/06/security/whatsapp-messenger-messaging-interoperability-eu/',
                 'Describes Noise protection between the client and the WhatsApp server.'),
    'meta_edge': ('Meta Engineering', 'Steering oceans of content to the world',
                  'https://engineering.fb.com/2017/08/21/networking-traffic/steering-oceans-of-content-to-the-world/',
                  'Edge points of presence and outbound traffic engineering. The example routers and links are hypothetical.'),
    'wa_dns': ('Google Public DNS', 'g.whatsapp.net · IPv6 answer',
               'https://dns.google/resolve?name=g.whatsapp.net&type=AAAA',
               'On 21 Dec 2026 at 09:10 UTC the resolver returned chat.cdn.whatsapp.net and 2a03:2880:f32e:123:face:b00c:0:7260. A new lookup may return another edge.'),
    'wa_ris': ('RIPE NCC · RIS', '2a03:2880:f32e::/48 · 19 Dec 2026, 08:00 UTC',
               'https://stat.ripe.net/data/bgp-state/data.json?resource=2a03:2880:f32e::/48&timestamp=2026-12-19T08:00:00',
               'All 327 collector paths ended at AS32934. Of those, 96 ended in AS1299 → AS32934. These are route advertisements.'),
}

def add_transit(section):
    # These cells become available when the original collector and site views
    # are consolidated. Only the compact grid is drawn or used for routing.
    section['title'] = 'International transit & service networks'
    section['subtitle'] = 'Carrier backbones, service edges and public routing observations'
    section['nodes'].extend([
        ['net_meta',2,3,'Meta border router','AS32934 · WhatsApp ingress','border','example',
         'In this example Arelion hands an IPv6 packet to Meta. The router forwards it towards the WhatsApp service. Facebook, Instagram and Messenger also use Meta’s network.\n\n'
         'Why this route? A public lookup of g.whatsapp.net on 21 December 2026 returned an address in 2a03:2880:f32e::/48. Two days earlier, 96 of 327 RIPE RIS paths to that prefix ended in AS1299 → AS32934. Separate feeds show Arelion next to Orange AS5617. Neither sample traces a phone.',
         ['meta_as','meta_edge','wa_proxy','wa_dns','wa_ris','ris_bgp2a01-1000--_21']],
        ['net_chat',3,3,'WhatsApp service','Meta · AS32934','web','example',
         'The iPhone’s TCP connection ends here. WhatsApp opens the outer Noise channel, reads the routing envelope and sends the encrypted message over a separate connection to the linked desktop. Only the intended device can decrypt that copy.\n\n'
         'This symbol represents a service inside Meta’s network. Its exact location, internal routers and IP addresses are illustrative.',
         ['meta_as','wa_devices','wa_noise','wa_proxy','wa_dns','wa_ris']],
        ['net_return',4,3,'Meta return router','AS32934 · alternate exit','border','example',
         'The reply to the iPhone leaves Meta through another router. The same autonomous systems can carry both directions even when their routers differ. This is one possible egress choice.',
         ['meta_edge','meta_as','wa_ris']],
        ['net_apple',5,3,'Apple peer','AS714 · LINX London','ixpeer','fact',
         'Apple lists IPv4 and IPv6 interfaces on LINX LON1, including 195.66.226.147 and 2001:7f8:4::2ca:3. Members can reach Apple here when they exchange and select a suitable route.\n\n'
         'Using an iPhone does not put Apple in every packet path. A WhatsApp chat targets a WhatsApp server. Other traffic, such as a connection to an Apple service, can have a different destination network.',
         ['apple_as','wa_proxy']],
    ])
    section['edges'].extend([
        ['transit_arl','net_meta','data','example','Meta handoff',
         'Arelion hands the packet to Meta AS32934. RIS shows this AS pair for the sampled chat prefix. The specific router, link and routing decision are inferred.',
         ['wa_ris','wa_dns','meta_edge']],
        ['net_meta','net_chat','data','example','Chat link',
         'Meta forwards the encrypted traffic internally. This span condenses the path from the edge to WhatsApp’s chat service.',
         ['meta_edge','wa_devices','wa_noise']],
        ['net_chat','net_return','data','example','Return path',
         'A reply to the iPhone uses a different Meta exit in this example. The sender and recipient have independent transport connections.',
         ['meta_edge','wa_devices']],
        ['net_return','transit_arl','data','example','Arelion link',
         'Meta selects a route towards Orange through Arelion. Collector views of Orange’s IPv6 prefix support this possible transit network. They cannot establish Meta’s selected exit.',
         ['meta_edge','ris_bgp2a01-1000--_21']],
        ['ix_meta','net_meta','admin','fact','Same AS',
         'Both roles belong to Meta AS32934. Its TPIX interfaces are a separate way to exchange traffic. The WhatsApp example uses transit.',
         ['ix_members','meta_as']],
        ['hosting_linx','net_apple','data','fact','AS714',
         'Apple publishes peering addresses on LINX LON1. The exchange switches Ethernet frames between participants. This listing alone does not identify a bilateral session.',
         ['apple_as']],
    ])


# These are selected networks, not a traffic ranking. Focus is a specific
# published interface or service. The same operator can have other ASNs.
FEATURED = [
    (32934, 'Meta',       '#135dc7', 'net_chat',    'WhatsApp, Instagram, Facebook, Messenger'),
    (15169, 'Google',     '#08744f', 'ix_ggl',      'Public peering and Google Cloud'),
    (8075,  'Microsoft',  '#007394', 'ix_ms',       'Bilateral peering at TPIX'),
    (714,   'Apple',      '#374962', 'net_apple',   'LINX LON1 in London'),
    (16509, 'Amazon',     '#92500a', 'ix_aws',      'Public AWS routes at TPIX'),
    (2906,  'Netflix',    '#b5203b', 'ix_nflx',     'Open peering and private links'),
    (13335, 'Cloudflare', '#9c3d53', 'ix_cf',       'Anycast and edge caching'),
    (16276, 'OVHcloud',   '#3c459e', 'ix_ovh',      'Open peering at TPIX'),
    (24940, 'Hetzner',    '#8f2f67', 'hosting_waw', 'Hosting and the web origin'),
    (5617,  'Orange',     '#ae4600', 'o_arl',       'Orange Polska · TPNET backbone'),
    (1299,  'Arelion',    '#6741ab', 'transit_arl', 'International IP transit'),
    (5511,  'Open Transit','#963e14','transit_oti', 'Orange international backbone'),
    (29535, 'MIX2',       '#185580', 'ix_mix',      'Internet.optimum · IP transit'),
    (21395, 'Orange CDN', '#9d4c19', 'ix_cpop',     'Content PoP and local caches'),
]

# Some networks appear only in a story. They have no dedicated map target.
# Keep the teaching ASNs out of the public operator directory.
STORY_NETWORKS = {
    13110: ('INEA', '#006f7f'),
    151847: ('Fastmail', '#074aae'),
    25152: ('RIPE NCC', '#6b3f99'),
    211655: ('NASK DNS', '#086d50'),
    8308: ('NASK', '#00558c'),
    65010: ('Access', '#00737b'), 65020: ('Core', '#6342a2'),
    65030: ('Transit', '#a24206'), 65040: ('Host', '#1456ae'),
    64499: ('Access', '#00737b'), 64500: ('Transit X', '#6342a2'),
    64502: ('Hosting', '#1456ae'),
}

# An ASN identifies the modelled routing domain, including the public side of
# a subscriber connection. A device brand or a private VLAN proves no adjacency.
ROUTES = {
    'whatsapp-5g': {5617:'edge border isp', 1299:'transit', 32934:'meta alt service'},
    'fibre-https': {5617:'bng metro waw krk ktw peer', 29535:'border mix ix',
                    13335:'cdn ingress edge tier pni', 24940:'fra origin'},
    'quic-cache': {5617:'peer', 29535:'border', 13335:'edge'},
    'lte-smart-plug': {5617:'edge', 16509:'broker', 13110:'bng'},
    'send-email': {5617:'pc', 15169:'send mta dns', 13335:'shield',
                   151847:'mx store imap', 13110:'reader'},
    'dns-referrals': {5617:'rec', 25152:'root', 211655:'tld', 8308:'auth'},
    'webrtc-audio': {5617:'gw', 13110:'b', 13335:'stun', 24940:'signal'},
    'ds-lite-game': {5617:'dhcp dns aftr', 16276:'game'},
    'peering-failover': {65010:'pc reg', 65020:'west east', 65030:'up', 65040:'host srv'},
    'ipv6-path-mtu': {64499:'client a', 64500:'x', 64502:'c server'},
    'udp-traceroute': {5617:'edge lodz waw krk poz ktw'},
    'lg-hls': {5617:'bng metro edge cdn'},
    'fibre-prefix': {5617:'bng kea'},
    'office-vpn': {5617:'pe'},
    'branch-mpls': {5617:'pe lodz waw krk poz'},
}

# Only these layer-2 actors bridge two labelled networks without breaking the path.
FABRICS = {'fibre-https': ['lan','port'], 'peering-failover': ['ix']}

# Mode controls the evidence label. A short note stays visible even on local packets.
SCOPES = {
    'whatsapp-5g': ('public', 'Separate phone and desktop connections'),
    'fibre-https': ('public', 'TPIX switches frames between networks'),
    'quic-cache': ('public', 'Cache hit · no origin fetch'),
    'lte-smart-plug': ('condensed', 'Two connections to one broker'),
    'send-email': ('condensed', 'Cloudflare on the inbound Fastmail path'),
    'dns-referrals': ('condensed', 'Each referral triggers a separate query'),
    'ds-lite-game': ('condensed', 'Translation inside Orange'),
    'webrtc-audio': ('condensed', 'Direct media after discovery'),
    'peering-failover': ('lab', 'Private ASNs · reroute via transit'),
    'ipv6-path-mtu': ('lab', 'Documentation ASNs · IPv6 test path'),
    'udp-traceroute': ('single', 'Within the Orange backbone'),
    'lg-hls': ('single', 'On-net cache · no external handoff'),
    'fibre-prefix': ('single', 'One ISP · prefix delegation'),
    'office-vpn': ('single', 'Single provider edge · private tunnel'),
    'branch-mpls': ('single', 'One provider · private MPLS VPN'),
    'lg-iptv': ('private', 'Managed IPTV · private multicast'),
    'private-upload': ('private', 'Orange to Google Cloud · private VLAN'),
    '5g-registration': ('private', '5G core · private test server'),
    'office-dhcp': ('local', 'Campus LAN · DHCP relay'),
    'wifi-printer': ('local', 'Local Wi-Fi · no Internet routing'),
}


def systems(nodes, stories):
    catalog = []
    for asn,name,ink,focus,detail in FEATURED:
        assert nodes[focus]['region'].split()[0] == f'AS{asn}', focus
        catalog.append(dict(asn=asn, name=name, ink=ink, focus=focus, detail=detail))
    public = {s['asn'] for s in catalog}
    index = {s['id']:s for s in stories}
    assert index.keys() == SCOPES.keys(), 'Review the network scope of every story'
    assert ROUTES.keys() <= index.keys() and FABRICS.keys() <= ROUTES.keys()
    for key,story in index.items():
        kind,note = SCOPES[key]
        labels = ROUTES.get(key, {})
        if kind in ('local','private'):
            assert not labels, key
        else:
            assert kind in ('single','lab','public','condensed'), key
            assert (len(labels) == 1 if kind=='single' else len(labels)>1), key
        extra = []
        roles = {}
        for asn,actors in labels.items():
            if asn not in public:
                name,ink = STORY_NETWORKS[asn]
                extra.append(dict(asn=asn,name=name,ink=ink))
            for actor in actors.split():
                assert actor in story['nodes'] and actor not in roles, (key,actor)
                role = nodes.get(story['nodes'][actor][1])
                if role and role['region'].startswith('AS'):
                    assert role['region'].split()[0] == f'AS{asn}', (key,actor)
                roles[actor] = asn
        story['routing'] = dict(kind=kind, note=note, extra=extra)
        if roles:
            story['asns'] = roles
        if key in FABRICS:
            fabric = FABRICS[key]
            assert set(fabric) <= story['nodes'].keys() - roles.keys(), key
            story['fabric'] = fabric

    for key,description in {
        'fibre-https':'Orange TPNET hands the request to MIX2. TPIX switches frames between MIX2 and Cloudflare. A cache miss opens a separate connection to Hetzner.',
        'lg-hls':'The Netflix appliance sits inside Orange AS5617 in this example. A cache hit needs no hop to Netflix AS2906.',
    }.items():
        index[key]['assumptions'] += ' ' + description
    for key,sources in {
        'fibre-https': [('Orange · MIX2 transit', 'https://hurt-orange.pl/operatorzy-krajowi/uslugi/dostep-do-internetu/internet-optimum/'),
                        ('TPIX · participants and AS numbers', 'https://hurt-orange.pl/tpix/uczestnicy-tpix/'),
                        ('Hetzner · data centres and connectivity', 'https://docs.hetzner.com/general/infrastructure-and-availability/data-centers-and-connection/')],
        'lg-hls': [('Netflix · appliances inside ISP networks', 'https://openconnect.netflix.com/en/')],
    }.items():
        existing = {url for _,url in index[key]['sources']}
        index[key]['sources'].extend(source for source in sources if source[1] not in existing)
    return catalog
