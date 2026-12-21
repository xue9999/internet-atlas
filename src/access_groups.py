"""Role labels and related examples for fixed, mobile and satellite access."""

GROUPS = {
    'access_pzu access_project': (
        'Enterprise WAN', 'PZU offices · Orange SD-WAN',
        'PZU used Orange SD-WAN with FortiGate firewalls. '
        'A branch can send corporate traffic over a private network and let approved Internet traffic leave locally.',
        'FortiGate firewalls · Local Internet access at 470 sites · More than 1,000 WAN connections',
    ),
    'access_ont access_offer': (
        'Home fibre gateway', 'Orange · XGS-PON · 8 Gb/s',
        'The gateway terminates the optical line and routes traffic to wired and Wi-Fi devices. '
        'The 8 Gb/s service shares a nominal 10 Gb/s optical line with other homes.',
        'Orange FunBox 10 · Integrated ONT and router · 10GbE · Wi-Fi 6E at 2.4, 5 and 6 GHz',
    ),
    'access_echo access_inea': (
        'Home fibre terminal', 'INEA · GPON to Ethernet and Wi-Fi',
        'The terminal registers on INEA’s optical network and connects home devices over Ethernet or Wi-Fi. '
        'A loss of optical signal can cut off Internet access while local Wi-Fi still works.',
        'Huawei EchoLife HG8245H and HG8247H · GPON optical network terminals · INEA AS13110',
    ),
    'sub_neo sub_id': (
        'Broadband router profiles', '2014 · DS-Lite or native dual stack',
        'Neostrada home routers sent IPv6 directly and tunnelled IPv4 inside IPv6 to a shared gateway. '
        'Business iDSL routers sent both protocols directly over PPP.',
        'Neostrada · DS-Lite B4 and IPv6 /56\nBusiness iDSL · Public IPv4 and IPv6 /56',
    ),
    'sub_aftr sub_spare': (
        'IPv4 gateway pool', 'DS-Lite · Three active, one spare',
        'Each regional gateway removed the IPv6 tunnel header and translated IPv4 flows to shared public addresses. '
        'A shared standby used a different IPv4 prefix, so connections could break during failover.',
        'Three regional AFTRs and one standby · BGP anycast · Local preference 120 for active routes and 100 for standby',
    ),
    'sub_account sub_coa': (
        'RADIUS session control', 'Accounting and policy changes',
        'The access server sends Start and Stop records to track session duration and usage. '
        'An authorised RADIUS server can ask it to change the policy or disconnect a subscriber.',
        'Accounting records share an Acct-Session-Id · Change of Authorization (CoA) and Disconnect requests receive ACK or NAK',
    ),
    'mob_lazy mob_krakow mob_campus': (
        'Licensed radio sites', 'Łazy · Kraków · Warsaw',
        'Orange has licences for LTE at 1800 MHz at all four stations. '
        'The Kraków and Warsaw stations also have licences for 5G at 3600 MHz.',
        'LTE 1800 MHz in Łazy (16019 and 3815) · LTE 1800 MHz and NR 3600 MHz in Kraków (1875) and Warsaw (14409)',
    ),
    'mob_warsaw mob_lublin': (
        'Non-standalone 5G trials', 'Warsaw and Lublin · LTE + 5G',
        'In Warsaw, LTE anchored the connection while a second radio link added 5G capacity. '
        'In Lublin, changing the split between downlink and uplink time slots raised average download speed from 164 to 313 Mb/s.',
        'Warsaw · Orange Neva Jet with Ericsson equipment · LTE 2100 MHz and NR 3400–3480 MHz\nLublin · Nine stations using time-division duplexing.',
    ),
    'mob_fiber mob_microwave': (
        'Radio site backhaul', 'Fibre or microwave',
        'A backhaul link carries traffic and signalling from the base station towards the mobile core. '
        'All sectors using the link share its capacity.',
        'Fibre in Warsaw and Lublin\nLublin microwave trial at 80 GHz · 250 MHz channel · 3.2 Gb/s over 2.6 km',
    ),
    'mob_pcf mob_policy': (
        '5G policy control', 'PCF · Session policy over N7',
        'The policy control function uses subscription data and service requirements to decide how to handle a session. '
        'The session manager translates those decisions into rules for the user plane.',
        'Open5GS PCF in the lab · N7 links the policy control function to the session manager (SMF)',
    ),
    'mob_nr mob_usim': (
        'Standalone 5G terminal', 'USIM identity and registration',
        'The terminal uses its USIM credentials to register with the 5G core through a base station. '
        'It then requests a data session to reach the selected network.',
        'Lab terminal · srsUE from srsRAN 4G 23.11 or later · NR band n3 · 20 MHz channel · 15 kHz subcarrier spacing',
    ),
}

LABELS = {
    'access_partner': ('Partner line terminal', 'GPON OLT · Upstream scheduling'),
    'access_tag': ('Wholesale service mapping', 'Three service VLANs · rBSA'),
    'sub_b4': ('Home tunnel endpoint', 'DS-Lite B4 · IPv4 over IPv6'),
    'sub_plat': ('Network translator', 'NAT64 · IPv6 to IPv4 · PLAT'),
    'sub_clat': ('Customer translator', '464XLAT · IPv4 to IPv6 · CLAT'),
    'mob_vogla': ('Three-sector radio site', 'Warsaw · Vogla 62'),
    'mob_hss': ('LTE subscriber database', 'HSS · Profiles and authentication'),
    'mob_mme': ('LTE mobility manager', 'MME · Attach and paging'),
    'mob_sgwc': ('Serving gateway control', 'S-GW control · S11 and S5-C'),
    'mob_pgwc': ('Packet gateway control', 'P-GW control · S5-C and Gx'),
    'mob_pcrf': ('LTE policy control', 'PCRF · Service and charging rules'),
    'mob_ims': ('LTE voice service', 'IMS · VoLTE call control'),
    'mob_sgw': ('Serving gateway', 'S-GW user plane · LTE tunnels'),
    'mob_pgw': ('Packet gateway', 'P-GW user plane · IP forwarding'),
    'mob_eps_ip': ('LTE and 5G NSA exit', 'SGi · External data network'),
    'mob_engnb': ('Secondary 5G station', 'EN-DC · LTE anchor and NR leg'),
    'mob_epdg': ('Secure Wi-Fi gateway', 'ePDG · IPsec tunnel to phone'),
    'mob_apn': ('Private mobile gateway', 'Enterprise APN · SGi handoff'),
    'mob_dn': ('Enterprise data network', 'Private mobile services · PDN'),
    'mob_du': ('5G distributed unit', 'DU · Radio scheduling'),
    'mob_cuu': ('5G bearer processing', 'gNB CU-UP · User plane'),
    'mob_iupf': ('Intermediate gateway', 'Optional UPF · N3 to N9'),
    'mob_psa': ('5G session anchor', 'UPF · N6 to data network'),
    'mob_sa_ip': ('Standalone 5G exit', 'N6 · External data network'),
    'mob_cuc': ('5G radio control', 'gNB CU-CP · Radio signalling'),
    'mob_amf': ('5G mobility manager', 'AMF · Registration and access'),
    'mob_nssf': ('Network slice selection', 'NSSF · Allowed slices'),
    'mob_smf': ('5G session manager', 'SMF · Addressing and UPF control'),
    'mob_chf': ('Usage and charging', 'CHF · Session quotas'),
    'mob_udr': ('Subscriber data store', 'UDR · Profile and policy data'),
    'mob_udm': ('Subscription management', 'UDM · Profiles and entitlements'),
    'mob_ausf': ('5G authentication', 'AUSF · Subscriber verification'),
    'mob_nrf': ('Core service discovery', 'NRF · Network function registry'),
    'mob_scp': ('Core service proxy', 'SCP · Routes API requests'),
    'mob_sdap': ('Radio bearer mapping', 'SDAP · QoS flows to bearers'),
    'mob_rules': ('Packet handling rules', 'PFCP · Match, forward and limit'),
    'mob_aaa': ('Wi-Fi access control', '3GPP AAA · Subscriber checks'),
    'sat_leosat': ('Low-orbit satellite', 'LEO · Beam sharing and handover'),
    'sat_mpower': ('Medium-orbit satellite', 'MEO · Ship to ground relay'),
    'sat_konnect': ('Geostationary satellite', 'GEO · Shared beam capacity'),
    'sat_bercenay': ('Satellite ground station', 'Bercenay-en-Othe · France'),
    'sat_skylogic': ('Terminal supervision', 'France · Radio bands and power'),
}
