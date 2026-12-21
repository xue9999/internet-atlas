"""Role labels for services, cloud infrastructure and the routing lab."""

GROUPS = {
    'dns_kirdan dns_tpnet': (
        'Domain nameservers', 'nask.pl · authoritative answers',
        'Five servers answer for nask.pl. The .pl referral can supply the address of kirdan.nask.pl as glue, while reaching ns.tpnet.pl may require a separate lookup.',
        'In the domain · kirdan.nask.pl (195.187.244.8)\nOutside the domain · ns.tpnet.pl (80.50.50.50)',
    ),
    'dns_public dns_unbound': (
        'DNS resolver options', 'Public service or local cache',
        'A client can send a lookup to Quad9 or run Unbound locally. Both can validate DNSSEC signatures, and a local resolver can follow referrals itself.',
        'Quad9 · 9.9.9.9 with threat blocking · NLnet Labs Unbound · local recursion, caching and forwarding',
    ),
    'dns_ietf dns_bodies': (
        'Standards bodies', 'Internet, radio and wired links',
        'These groups specify how equipment exchanges data. A phone’s IP packet can cross a cellular link, an Ethernet switch and an optical network on the same trip.',
        'IETF · IP and DNS · IEEE · Ethernet and Wi-Fi · 3GPP · mobile networks · ITU · optical interfaces and spectrum coordination',
    ),
    'dns_eu dns_pllaw': (
        'Telecom rules', 'European Union and Poland',
        'EU rules govern how providers treat Internet traffic. Poland’s Electronic Communications Act sets out the regulator’s powers and the rules for using radio spectrum.',
        'EU · Open Internet Regulation and NIS2 · Poland · Electronic Communications Act (Prawo komunikacji elektronicznej)',
    ),
    'dns_hosted dns_krill': (
        'Route origin signing', 'Hosted or delegated RPKI',
        'A network authorises an autonomous system to announce its prefix. The RIPE NCC can sign on its behalf, or the network can hold its own keys and sign with Krill.',
        'Hosted · RIPE NCC member portal\nDelegated · NLnet Labs Krill with local or external publication',
    ),
    'dns_ripe dns_regions': (
        'Regional IP registries', 'IP addresses and AS numbers',
        'Five regional registries distribute IP address blocks and autonomous system numbers. The RIPE NCC serves Poland and offers resource certificates to network operators.',
        'RIPE NCC · Europe including Poland · Other regions · AFRINIC, APNIC, ARIN and LACNIC',
    ),
    'cloud_zonea cloud_zoneb cloud_zonec': (
        'Warsaw cloud zones', 'Google Cloud · three zones',
        'In the orders example, zone a hosts the primary database and zone b holds a synchronous standby for failover. The file share depends on zone c alone.',
        'europe-central2 · zone a · N2D and Arm C4A\nzone b · N1 with NVIDIA T4\nzone c · C4, N2D and N1 with T4',
    ),
    'cloud_gh cloud_cpu': (
        'Helios compute nodes', 'Kraków · GPU and CPU jobs',
        'Slurm assigns jobs to Arm nodes with GPUs or to x86-64 CPU nodes according to the software and resources each job needs. Both use Slingshot to reach shared storage.',
        'GPU · 4 × NVIDIA GH200 with 96 GB HBM each\nCPU · 2 × 96-core AMD EPYC 9654 with 384 or 768 GB RAM per node',
    ),
    'lab_setup lab_frr': (
        'Linux routing lab', 'Five virtual BGP routers',
        'Linux gives each router, host and switch its own network namespace. On each router, FRRouting selects BGP paths and installs routes in the kernel’s forwarding table.',
        'Debian 12 · 8 network namespaces linked by virtual Ethernet · FRRouting 8.4.4 · bgpd selects routes and zebra installs them',
    ),
    'lab_failure lab_verify': (
        'Peering failover test', 'Direct → transit → direct',
        'Disabling the peering port sends traffic through two extra routers. Only one autonomous system joins the path because the west and east routers already share AS65020.',
        'Traceroute · 4 → 6 → 4 IP hops · AS65030 joins the path during the outage · DNS and HTTP worked at every stage',
    ),
}

LABELS = {
    'dns_stub': ('Client DNS lookup', 'Stub resolver · local DNS API'),
    'dns_rootca': ('Trusted root certificate', 'Offline key · browser trust'),
    'cloud_waw1': ('Dedicated cloud access', 'Atman WAW-1 · Warsaw'),
    'cloud_bgp': ('Network edge router', 'BGP · customer or provider'),
    'cloud_belgium': ('Replication source', 'Saint-Ghislain · Belgium'),
    'cloud_iowa': ('Replica destination', 'Council Bluffs · Iowa'),
    'hosting_cf': ('Anycast entry point', 'Cloudflare · Warsaw'),
    'hosting_nbg': ('Backbone router', 'Hetzner · Nuremberg'),
    'hosting_fsn': ('Data centre core router', 'Hetzner · Falkenstein'),
    'hosting_bird': ('Cache routing process', 'BGP · subscriber routes'),
    'hosting_dcix': ('Washington exchange', 'Equinix IX · DC metro'),
    'web_stub': ('Browser DNS lookup', 'Stub resolver · IPv4 and IPv6'),
    'web_ca': ('Certificate authority', 'Private root trusted by client'),
    'web_trust': ('Server identity check', 'Certificate chain, name and time'),
    'web_tls': ('TLS 1.3 handshake', 'Negotiate keys and protocol'),
    'web_h2': ('HTTP/2 request', 'Multiplexed streams over TCP'),
    'web_quic': ('QUIC connection', 'Encrypted streams over UDP'),
    'web_h3': ('HTTP/3 request', 'Independent streams over QUIC'),
}
