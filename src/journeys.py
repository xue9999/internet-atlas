def tours():
    # Highlight paths by the identifiers of actual connected components.
    out=[]
    def add(t,p,n):
        ids=p.split()
        hints={}
        for i,pair in enumerate(zip(ids,ids[1:])):
            if pair==('access_home','access_ont'):hints[i]='10GBASE-T'
            if pair==('mob_nr','mob_du'):hints[i]='NR-Uu'
            if pair==('mob_lte','mob_enb'):hints[i]='LTE-Uu'
            if pair==('access_ce','o_pe'):hints[i]='hq.internet'
            if pair==('o_pe','access_ce'):hints[i]='hq.vpn'
            if pair==('records_hetz','records_arl'):hints[i]='update.hetzner.arelion'
            if pair==('records_arl','o_arl'):hints[i]='update.arelion.orange'
        out.append([t,p,n,hints])
    h='access_user access_ap access_lan access_dist access_fw access_ce o_pe o_lodz o_waw '
    hosted='hosting_nbg hosting_fsn hosting_web'
    mix='o_ktw o_peer o_mix o_opt ix_mix ix_lan ix_mx '
    branch='access_branch access_blan access_branchce o_branch o_vpn '
    g='ix_ggl cloud_public cloud_wan cloud_gcs'
    cache='ix_cf hosting_cf hosting_cdn'
    add('HQ to Hetzner via Arelion',h+'o_poz o_arl transit_arl '+hosted,'In this example an office Wi-Fi request crosses the FortiGate firewall and enters Orange’s public routing table on VLAN 110. AS5617 sends it via Arelion (AS1299) to Hetzner, where it reaches the HTTPS server in Falkenstein.')
    add('Same server via Open Transit',h+'o_oti transit_oti transit_dt '+hosted,'The same HTTPS request can leave AS5617 through Open Transit (AS5511) if BGP selects that route to the destination. In this alternative path Telekom (AS3320) carries the request on to Hetzner (AS24940). The return route can differ.')
    add('Regional customer buying transit','access_echo access_fx access_bng access_p access_border access_cross access_nni o_wh o_lodz o_poz o_arl transit_arl '+hosted,'In this design a regional ISP buys Internet.world transit from Orange. A Junos broadband gateway applies subscriber policy. An MX204 border router sends the traffic over a 10 GbE handoff to TPNET. Each AS along the route can contain several routers.')
    add('HQ to a private content peer',h+'o_krk o_ktw o_peer o_pni ix_pni ix_ppeer','In this example Orange and Netflix exchange routes directly over eBGP. The border routers send traffic for selected prefixes across a dedicated fibre cross-connect, bypassing the shared TPIX peering LAN.')
    add('Cloudflare · reusable edge response',h+'o_krk '+mix+cache,'In this example MIX2 reaches Cloudflare over a bilateral peering session at TPIX. The Warsaw edge terminates HTTPS and serves a fresh cached response, saving a round trip to the origin.')
    add('Cloudflare · cache miss to database',h+'o_krk '+mix+cache+' hosting_tier hosting_pni hosting_fra hosting_nginx hosting_app hosting_sql','When both Cloudflare cache tiers miss, the upper tier opens a separate HTTPS connection to the origin. In this design NGINX forwards the request to Gunicorn on the same Linux host. The Python application queries PostgreSQL through a local socket.')
    add('Public peering to Google Cloud',h+'o_krk '+mix+g,'Here AS5617 forwards the request to MIX2 (AS29535), which uses a bilateral route to Google across TPIX. The two TPIX symbols represent one Ethernet LAN. Google Front End terminates HTTPS and forwards the storage request over Google’s network.')
    add('Branch to HQ over MPLS',branch+'o_pe access_ce access_fw access_dist access_lan access_ap access_user','In this design the branch router sends private traffic into the enterprise VRF. MPLS transport labels carry it across shared core routers. The service label identifies the VPN at the far end. The HQ router receives traffic on VLAN 210, separate from Internet VLAN 110.')
    add('Private branch to Warsaw cloud',branch+'o_hub o_cloud cloud_partner cloud_attach cloud_vpc cloud_lb cloud_api cloud_sql','In this example Partner Interconnect links the branch VPN to a private Google Cloud network in Warsaw. An Envoy load balancer directs HTTPS requests to the orders API on Kubernetes. The application opens its own PostgreSQL session through Cloud SQL Auth Proxy.')
    add('5G SA to an application','mob_nr mob_du mob_cuu mob_iupf mob_psa mob_sa_ip o_mobile o_agg o_waw o_krk '+mix+g,'In this standalone 5G example the base station sends packets over an N3 tunnel to an intermediate UPF. An N9 tunnel carries them to the session anchor, which forwards IP traffic over N6. The request continues through TPIX to Google Cloud Storage.')
    add('LTE to a local media cache','mob_lte mob_enb mob_sgw mob_pgw mob_eps_ip o_mobile o_agg records_edge o_ocache','The LTE base station sends the request to the serving gateway over S1-U. In this example the gateway switches to an S5-U tunnel and the packet gateway forwards the inner IP packet over SGi. A local Open Connect Appliance serves the video.')
    add('FTTH to on-net video','access_home access_ont access_drop access_split access_feeder access_olt access_metro o_bng o_agg records_edge o_ocache','In this example the FunBox 10 sends the request over XGS-PON to a Lightspan FX-8. The broadband gateway applies subscriber policy and a metro router forwards the request to an Open Connect Appliance. A cache hit saves backbone capacity while still using the metro and access links.')
    add('BGP update into AS5617','records_hetz records_arl o_arl o_rrb o_pe','Follow the announcement for 213.239.192.0/18 from Hetzner (AS24940) to Arelion (AS1299). That pair appears in the RRC01 BGP feed. In the example onward path, Arelion advertises the route to AS5617. A route reflector passes it to the enterprise edge, which resolves the next hop through the IGP.')
    return out
