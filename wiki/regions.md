# Atlas regions

[Index](index.md) · [Map](map.md) · [Networks](networks.md)

[Regions menu](../src/app.js) order follows `chapters`. Numbers locate regions on the sheet. Match [exported](../output/verification/exports/Atlas-data.json) `nodes[id].g` to the linked key.

## Access and subscriber sessions

### 04 · Fixed access & campus networks

[`access` · LAN, Wi-Fi, GPON, cable, DSL and fixed wireless](../src/data/access.json)

### 07 · Subscriber sessions & addressing

[`subscriber` · RADIUS, DHCP, IPv6 prefix delegation, DS-Lite and MTU](../src/services_map.py)

### 10 · Mobile access & packet cores

[`mob` · radio sites](../src/data/mob.json) → [LTE, 5G and roaming](../src/mobile_map.py) → 05

### 15 · Satellite access & gateways

[`sat` · LEO, MEO and GEO links](../src/data/sat.json) → [ground connections in 12](../src/handoffs.py)

## Transport and routing

### 02 · Optical transport & submarine cables

[`fiber` · wavelengths, protection and landings](../src/data/fiber.json). An IP trace cannot identify a circuit.

### 05 · Orange Polska · IP core & service edge

[`orange` · gateways, metro, VPNs and transit borders](../src/core.py)

### 06 · TPIX peering & switching

[`ix` · Ethernet fabric, member ports and route servers](../src/data/ix.json). For WhatsApp inside Meta see 03.

### 03 · International transit & service networks

[`transit` · backbones](../src/data/transit.json) and [Meta and Apple edges](../src/networks.py)

### 08 · Autonomous systems & BGP

[`records` · prefix origins, route advertisements and RPKI](../src/evidence.py)

### 09 · Traceroute & anycast DNS

[`probes` · RIPE Atlas replies by TTL, address family and vantage point](../src/evidence.py)

## Internet services

### 01 · DNS, addressing & trust

[`dns` · delegation, DNSSEC, certificates and origin authorisation](../src/data/dns.json)

### 11 · Cloud platforms & supercomputing

[`cloud` · VPCs, replicas, Helios and Frontier](../src/data/cloud.json)

### 12 · Hosting & content delivery

[`hosting` · caches, origins, mail and colocation](../src/data/hosting.json) and [research networks](../src/handoffs.py)

### 13 · Web request & response

[`web` · name lookup, TLS and HTTP over TCP or QUIC](../src/services_map.py)

## Operations and engineering

### 14 · Network & facility operations

[`ops` · orders, incidents, billing, power and cooling](../src/data/ops.json)

### 18 · Network services & costs

[`econ` · payments](../src/data/econ.json). Arrows point from buyer to supplier.

### 16 · IPv6 network design & commissioning

[`build` · proposed network](../src/data/build.json) and [measured guest sessions](../src/metro.py)

### 17 · IPv4 routing & failover lab

[`lab` · peer failure exercise](../src/data/lab.json) and [observed guest links](../src/lab_map.py)
