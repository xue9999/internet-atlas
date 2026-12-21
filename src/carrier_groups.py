"""Functional labels for carrier networks, optical transport and peering."""

# The first ID owns the map position. Each member keeps its own detail view.
GROUPS = {
    'o_rrb o_rra': (
        'Route reflectors', 'Internal BGP · Warsaw and Poznań',
        'In this design, edge routers learn routes from both reflectors so they can keep receiving updates if one fails. '
        'Subscriber traffic travels through the forwarding routers.',
        'Two FRRouting bgpd instances on separate Linux hosts · shared cluster ID · IPv4 and IPv6',
    ),
    'records_access o_local': (
        'Wholesale Internet', 'Default route and local content',
        'Orange can supply an address block and a default route to a provider without its own autonomous system. '
        'Local delivery in 14 Polish cities can shorten the path to popular content.',
        'Orange Internet.access · Google, YouTube, TVP and Netflix content',
    ),
    'records_northstar records_pce': (
        'MPLS path controller', 'Tunnel routing and congestion',
        'Juniper NorthStar computes paths for MPLS tunnels using the network topology and link constraints. '
        'A router can report tunnel state over PCEP and let the controller request a new path around congestion.',
        'Juniper NorthStar · stateful path computation element (PCE) · PCEP',
    ),
    'ix_rs1 ix_rs2 ix_bird': (
        'Peering route servers', 'TPIX · two parallel BGP sessions',
        'RS1 and RS2 distribute routes according to each member’s policy. '
        'Members send packets directly across the exchange and can keep learning routes if one server fails.',
        'TPIX · RS1 and RS2 · AS29535\nSoftware example · BIRD 2.17.1 with per-member filters',
    ),
    'ix_hardware ix_re ix_lc ix_optic': (
        'Exchange routers', 'Ethernet switching and IP transit',
        'Four Juniper routers switch Ethernet frames between TPIX members and route IP packets for Internet.optimum. '
        'Junos OS runs routing protocols on the control board and programs the line cards that forward traffic.',
        '4 × Juniper MX10008 · Junos OS · 8 card slots per chassis\nExample line card · MX10K-LC9600 · 24 × 400 GbE\nExample optic · QDD-400G-FR4 · single-mode fibre',
    ),
    'ix_kaz ix_lim ix_fourdc': (
        'Exchange access sites', 'TPIX · Warsaw and Katowice',
        'Members can connect a router in the building or extend a connection over fibre from another site. '
        'The Katowice access point lets regional traffic stay local when both networks exchange it there.',
        'Warsaw · Kazimierzowska 53/55 and LIM Center, Aleje Jerozolimskie 65/79\nKatowice · 4DC, Adamskiego 7',
    ),
    'ix_oca ix_ggc ix_tv': (
        'Local video delivery', 'Warsaw · Netflix, YouTube and TV',
        'Netflix and Google caches serve popular videos close to viewers, saving capacity on external links. '
        'Orange also distributes television content through its delivery network.',
        'Warsaw Content PoP · AS21395 · Netflix Open Connect Appliance (OCA), Google Global Cache (GGC) and Orange CDN for TVP',
    ),
    'ix_ms ix_meta ix_ovh': (
        'Exchange members', 'Microsoft · Meta · OVHcloud',
        'Member routers share an Ethernet network at TPIX. '
        'A router that accepts a route can send packets to the advertising member’s interface on that network.',
        'Microsoft AS8075 · bilateral BGP\nMeta · AS32934 · IPv4 and IPv6 interfaces\nOVHcloud · AS16276 · open peering',
    ),
    'fiber_lodz fiber_natolin': (
        'Regional data centres', 'Łódź and Warsaw Natolin',
        'Orange hosts computing and storage in Łódź and Warsaw Natolin alongside the Łazy site. '
        'A service can survive a site outage if another site has a working replica and a route for users to reach it.',
        'CPD Łódź and Data Center Natolin · geographic redundancy with Warsaw Data Hub in Łazy',
    ),
    'transit_arl transit_hw transit_arl_waw': (
        'IP transit · Arelion', 'Global backbone and Warsaw access',
        'Arelion supplies Internet routes to Orange over BGP and carries traffic across its backbone. '
        'Customers can connect at sites such as Vantage in Warsaw.',
        'Twelve99 · AS1299 · Cisco 8000 routers with Silicon One and IOS XR · Crosswork for monitoring and automation · up to 400 Gb/s per transit port',
    ),
    'transit_ntt_lon transit_ntt_fra': (
        'NTT BGP feeds', 'London and Frankfurt · via Orange',
        'NTT advertises the same route to TPNET through Open Transit in both cities. '
        'The BGP community tags identify different locations even though the path through the networks is the same.',
        '83.0.0.0/11 · AS2914 → AS5511 → AS5617 · LINX London and DE-CIX Frankfurt · peer tag 2914:420',
    ),
    'transit_sp_fra transit_sp_us': (
        'Sparkle BGP feeds', 'Frankfurt and Palo Alto',
        'Sparkle advertises a route to TPNET through Open Transit on both sides of the Atlantic. '
        'The two announcements carry different BGP community tags along the same AS path.',
        '83.0.0.0/11 · AS6762 → AS5511 → AS5617 · Frankfurt tags 6762:30 and 6762:14900 · Palo Alto tags 6762:31 and 6762:10130',
    ),
    'records_rov records_vrps': (
        'Route origin check', 'RPKI · 98 Orange prefixes',
        'Routinator checks signed authorisations to establish which networks may announce each address block and how specific the route can be. '
        'All 98 Orange prefixes in this comparison matched both conditions.',
        'Routinator · five regional trust anchors · validated ROA payloads (VRPs) specify the prefix, origin AS and maximum prefix length',
    ),
    'records_cent o_12743': (
        'Centertel IPv4 routes', 'Announcements through TPNET',
        'Centertel announces its IPv4 block to TPNET, which passes the route to other networks. '
        'Every path to this block in the comparison ends with TPNET followed by Centertel.',
        '194.9.223.0/24 · origin AS12743 · all 329 paths end in AS5617 → AS12743',
    ),
    'records_tp o_prefix records_window records_tp6': (
        'TPNET routing', 'IPv4 and IPv6 · origin and transit',
        'TPNET announces its own address blocks and passes on routes from Centertel and Orange CDN. '
        'The path to a block can change while the network that originates it stays the same.',
        'AS5617 · IPv4 83.0.0.0/11 · four snapshots\nAS5617 · IPv6 2a01:1000::/21',
    ),
    'records_mix records_mix6': (
        'MIX2 route announcements', 'IPv4 and IPv6 · IP transit',
        'MIX2 announces its address blocks to neighbouring networks. '
        'Inter.link and Hurricane Electric appear next to MIX2 for both routes, while Open Transit appears next to it only for IPv4.',
        'AS29535 · IPv4 195.149.236.0/22 · 352 paths\nAS29535 · IPv6 2a01:11f0::/28 · 346 paths',
    ),
    'records_cdn records_cdn6': (
        'Content delivery routes', 'Orange CDN · IPv4 and IPv6',
        'Orange CDN advertises the address blocks that lead to its content servers. '
        'TPNET carries both announcements, while Hurricane Electric appears more often on the IPv6 paths.',
        'AS21395 · IPv4 188.47.192.0/18 · 330 paths\nAS21395 · IPv6 2a00:f46::/36 · 329 paths',
    ),
}

LABELS = {
    'o_mup': ('Transit providers', 'Internet.optimum upstreams'),
    'ix_fr': ('Interconnection site', 'Katowice · Francuska 101'),
    'fiber_krakow': ('Optical backbone', 'Kraków · C and L bands'),
    'fiber_roadm': ('Wavelength insertion', 'ROADM · transmitting end'),
    'fiber_drop': ('Wavelength extraction', 'ROADM · receiving end'),
    'fiber_paris': ('Paris fibre hubs', 'Dunant · inland connections'),
    'fiber_hilaire': ('Dunant landing', 'Saint-Hilaire-de-Riez · France'),
    'fiber_dunant': ('Dunant subsea cable', 'France to Virginia'),
    'fiber_vb': ('Virginia Beach landing', 'Dunant and MAREA · US'),
    'fiber_ashburn': ('Ashburn fibre hub', 'Inland link from Virginia Beach'),
    'fiber_marea': ('MAREA subsea cable', 'Spain to Virginia'),
    'fiber_frankfurt': ('Frankfurt fibre link', 'AMITIE · inland from Bordeaux'),
    'fiber_bx1': ('Bordeaux fibre hub', 'Equinix BX1 · AMITIE handoff'),
    'fiber_porge': ('AMITIE landing · France', 'Le Porge · Gironde'),
    'fiber_bude': ('AMITIE landing · UK', 'Bude · Cornwall'),
    'fiber_amitie': ('AMITIE subsea cable', 'France, UK and US landings'),
    'fiber_lynn': ('AMITIE landing · US', 'Lynn · Massachusetts'),
    'fiber_ny': ('New York fibre link', 'AMITIE · inland from Lynn'),
    'fiber_sopelana': ('MAREA landing · Spain', 'Sopelana to Derio'),
    'transit_ntt_us': ('NTT BGP feed', 'Palo Alto · via Arelion'),
    'records_hetz': ('Hetzner IPv4 routes', 'AS path prepending'),
    'records_i3d': ('i3D.net BGP feed', 'AS49544 · direct collector feeds'),
}
