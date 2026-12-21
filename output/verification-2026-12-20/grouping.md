# Atlas consolidation by function

A symbol represents a role, a shared facility or a set of comparable implementations. A separate symbol remains when a journey needs to distinguish steps, endpoints or failure paths. The counts compare the map after the initial Juniper change with this release. A shared facility appears in the region that best explains its role.

| Region | Before | Now | Reason |
|---|---:|---:|---|
| 01 · DNS, addressing & trust | 32 | 26 | The two nask.pl servers share a role. Their details show when a referral needs glue. |
| 02 · Optical transport & submarine cables | 32 | 31 | Katowice includes the optical line rate. Each cable landing and wavelength insertion or extraction stays on its own path. |
| 03 · International IP transit | 24 | 12 | Group BGP feeds using the same upstream. Keep the NTT path through Arelion separate from the path through Open Transit. |
| 04 · Fixed access & campus networks | 48 | 45 | Pair terminals with access offers. Keep the regional ISP and wholesale GPON operator separate because the handoffs differ. |
| 05 · Orange Polska · IP core & service edge | 46 | 37 | Combine the reflectors and the path controller with their details. Keep city routers and the primary and recovery gateways as individual stops. |
| 06 · TPIX peering & switching | 36 | 25 | One symbol each for exchange routers, route servers and local video delivery. Different member policies and site addresses appear on click. |
| 07 · Subscriber sessions & addressing | 32 | 29 | Group the AFTR pool and RADIUS operations. Keep IPv4 translation endpoints and failover steps distinct. |
| 08 · Autonomous systems & BGP | 30 | 17 | Group announcements by originating network. Preserve the prefixes and the different IPv4 and IPv6 path counts. |
| 09 · Traceroute & anycast DNS | 24 | 22 | Use one source for the three views of probe 7698. Retain each numbered hop so path divergence remains visible. |
| 10 · Mobile access & packet cores | 72 | 66 | Group site and backhaul choices. Separate the LTE and 5G control and user planes. |
| 11 · Cloud platforms & supercomputing | 40 | 36 | Compare CPU and GPU workers within Helios and the three Warsaw cloud zones together. Keep the database pair separate to show replication. |
| 12 · Hosting & content delivery | 42 | 42 | Collect the three WA1 views and the two embedded cache views here. Preserve mail, web and streaming protocol endpoints. |
| 13 · Web request & response | 16 | 16 | Each connection, security and application step serves a different purpose. Keep the HTTP/2 and HTTP/3 alternatives separate. |
| 14 · Network & facility operations | 24 | 23 | Join the security operations views. Power, cooling and patching have distinct failure modes. |
| 15 · Satellite access & gateways | 18 | 18 | Preserve the ground stations, terminals and separate orbital paths. The home router and satellite modem are consecutive steps. |
| 16 · IPv6 network design & commissioning | 32 | 32 | Keep each commissioned router, link and endpoint addressable for failure tests. The six proposed routers use the same hardware. |
| 17 · IPv4 routing & failover lab | 12 | 10 | Combine setup and software, then failure and verification. Each router still selects a distinct route. |
| 18 · Network services & costs | 12 | 12 | Keep each buyer and supplier separate to preserve payment direction. |
| **Total** | **572** | **499** | **73 fewer symbols. All 911 stops retained.** |

## What each symbol includes

Search the Atlas for the role, site, implementation or original ID to inspect the details.

| Region | Map symbol | Details |
|---|---|---|
| 01 | DNS resolver options | Public resolver, Local resolver |
| 01 | Domain nameservers | Domain nameserver, Alternate server |
| 01 | Standards bodies | Internet standards, Telecom standards |
| 01 | Regional IP registries | Regional registry, Number registries |
| 01 | Route origin signing | Hosted RPKI CA, Delegated RPKI CA |
| 01 | Telecom rules | EU regulation, Polish telecom law |
| 02 | Optical backbone link | Katowice · PoP, Optical backbone |
| 02 | Regional data centres | Łódź · data centre, Natolin · data centre |
| 02 | Colocation and transport | Łazy · network hub, Colocation hub, Site infrastructure |
| 03 | NTT BGP feeds | NTT · London BGP, NTT · Frankfurt BGP |
| 03 | Sparkle BGP feeds | Sparkle · Frankfurt, Sparkle · Palo Alto |
| 03 | IP transit · Arelion | IP transit · Arelion, Backbone router, Warsaw transit PoP |
| 03 | BGP route collectors | London collector, Frankfurt collector, Vienna collector, Palo Alto collector, Amsterdam collector |
| 04 | Home fibre terminal | Home fibre terminal, Regional ISP |
| 04 | Enterprise WAN | Corporate office, Managed SD-WAN |
| 04 | Home fibre gateway | Fibre gateway, Home fibre service |
| 04 | Bitstream handoff | Bitstream handoff, Partner handoff |
| 05 | Route reflectors | Route reflector · Poznań, Route reflector · Warsaw |
| 05 | MPLS path controller | WAN controller, Path computation |
| 05 | Wholesale Internet | Wholesale Internet, Local content service |
| 06 | Peering route servers | Route server RS1, Route server RS2, Route server software |
| 06 | Domestic IP access | TPNET handoff, Domestic routing service |
| 06 | Peering LAN | Peering LAN, Open peering |
| 06 | Orange peering port | Orange peer, Exchange interface |
| 06 | Exchange access sites | Orange access site, LIM access site, Katowice access site |
| 06 | Local video delivery | Netflix video cache, Google video cache, TV distribution |
| 06 | Content peering | Content handoff, Content network, CDN peering |
| 06 | Exchange routers | Exchange routers, Routing engines, Line card, Optical transceiver |
| 06 | Exchange members | Microsoft peer, Meta peer interface, OVHcloud peer |
| 07 | Broadband router profiles | Home router, Business router |
| 07 | IPv4 gateway pool | Carrier-grade NAT, Backup gateway |
| 07 | RADIUS session control | Session accounting, Policy change |
| 08 | BGP path comparison | BGP collectors, BGP path comparison |
| 08 | Routing domains | Routing domains, ORANGE-PL network |
| 08 | Route origin check | Origin validation, Route authorisations |
| 08 | Centertel IPv4 routes | Centertel · IPv4, Centertel network |
| 08 | TPNET routing | TPNET · IPv4, IPv4 address block, Path changes, TPNET · IPv6 |
| 08 | Content delivery routes | Orange CDN · IPv4, Orange CDN · IPv6 |
| 08 | MIX2 route announcements | MIX2 · IPv4, MIX2 · IPv6 |
| 09 | Traceroute probe | Zielona Góra probe, Traceroute probe, Packet path probe |
| 09 | K-root reply | K-root  ·  TTL 6, Root nameserver |
| 09 | Comparison probes | Nuremberg probe, Frankfurt probe, Los Angeles probe |
| 10 | Licensed radio sites | Łazy · LTE sites, Kraków · radio site, Warsaw · campus site |
| 10 | Radio site backhaul | Fibre backhaul, Microwave backhaul |
| 10 | Non-standalone 5G trials | Ochota · 5G trial, Lublin · 5G trial |
| 10 | Standalone 5G terminal | Standalone 5G terminal, USIM profile |
| 10 | 5G policy control | PCF · policy, Session policy |
| 11 | Warsaw cloud zones | Compute zone A, Compute zone B, Compute zone C |
| 11 | Helios compute nodes | Helios GPU node, CPU compute node |
| 12 | Embedded video cache | Video cache, Video cache |
| 12 | Carrier and cloud hub | Warsaw colocation, Equinix WA1, Warsaw colocation |
| 14 | Security operations | Security operations, DDoS mitigation |
| 17 | Linux routing lab | Virtual network, Routing software |
| 17 | Peering failover test | Peering failure, Failover results |
