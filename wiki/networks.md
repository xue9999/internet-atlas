# Autonomous systems

[Index](index.md) · [Map](map.md) · [WhatsApp](whatsapp.md)

**Networks** finds a service, operator or ASN. [Solid borders](../src/systems.js) mark routing domains, dashed borders group functions. An operator can have several ASNs. [References](../output/verification/exports/Atlas-data.json) count from 1 in `lib`. Presence alone cannot establish a subscriber’s route.

## Services and hosting

| ASN | Operator | Map target | Role | Ref |
|---|---|---|---|---|
| AS32934 | Meta | `net_chat` | WhatsApp | 933, 935–937 |
| AS15169 | Google | `ix_ggl` | Peering | 514 |
| AS8075 | Microsoft | `ix_ms` | TPIX | 514 |
| AS714 | Apple | `net_apple` | LINX London | 934 |
| AS16509 | Amazon | `ix_aws` | AWS | 514 |
| AS2906 | Netflix | `ix_nflx` | Open Connect | 161, 523 |
| AS13335 | Cloudflare | `ix_cf` | Anycast | 99, 359, 514 |
| AS16276 | OVHcloud | `ix_ovh` | Peering | 514 |
| AS24940 | Hetzner | `hosting_waw` | Origin | 514, 799 |

## Carriers and content delivery

| ASN | Operator | Map target | Role | Ref |
|---|---|---|---|---|
| AS5617 | Orange | `o_arl` | TPNET | 17 |
| AS1299 | Arelion | `transit_arl` | Transit | 17, 54 |
| AS5511 | Open Transit | `transit_oti` | Orange backbone | 17, 65 |
| AS29535 | MIX2 | `ix_mix` | Internet.optimum | 21, 514 |
| AS21395 | Orange CDN | `ix_cpop` | Local caches | 514, 522 |

[`o_wh`](../src/core.py) gives the limits toward AS5617 as 50% of ordered bandwidth for Internet.world and 30% for Internet.optimum (17, 21, 506). The former lists no matching inbound cap.

## What counts as a handoff?

[Packet Stories](stories.md) match exact ASNs to participating roles. [Each packet](../src/systems.js) starts a new path. Consecutive routers in one AS count once. Unassigned actors break the path except Ethernet switches such as TPIX.

An **inferred** crossing models a route. **Condensed** spans may omit carriers. In a lab the labels identify test networks. A private VLAN can cross organisations without showing a public AS path.
