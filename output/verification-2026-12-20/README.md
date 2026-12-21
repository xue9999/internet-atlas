# Internet Atlas · release verification

**20 December 2026** · [Atlas](../../Internet-Atlas.html) · [A0 PDF](../../Internet-Atlas-A0.pdf) · [SVG](../../Internet-Atlas.svg) · [Lab bundle](../../Internet-Atlas-Metro.zip) · [Build guide](../../README.md)

The [initial assessment](../assessment-2026-12-20/README.md) records the earlier design. Its counts and observations about missing features describe that earlier edition. This report covers the delivered replacement.

## Functional map revision

After the initial Juniper consolidation, a review of [all 18 regions](grouping.md) grouped 127 entries into 54 symbols. The new map shows 499 elements and 674 connections. Of the original 749 connections, 38 became internal details and 69 share 32 wires. The [reconstruction checks](../../tests/grouping.py) recover all 572 previous entries, their connections, 310 packet descriptions, 932 references and every original stop and link choice.

The [role and model checks](../../tests/roles.js) exercise model search, desktop hover, click, mobile inspection and source links. They cover all 283 implementation previews, 127 member details and 69 connection variants. The geometry suite checks for empty groups and elements assigned to multiple boxes.

## Trace mode

The [20 packet stories](stories.md) cover 337 selected packets or protocol events and 902 directed hops. Across those hops, 733 use the geometry of Atlas connections and 169 add illustrative spans. Scenario references and starting conditions are included in the offline HTML and the [JSON export](exports/Atlas-data.json). The map source audit below covers the original register separately.

The [Chromium checks](../../tests/player.js) compare the packet inspector, changed fields, receiver narration, path and direction at every hop. Real-time checks cover movement, pause, replay and navigation. Accelerated frame timestamps advance each complete story through the same playback loop. All 902 hops were checked in both Atlas and Flow. Both views kept the full route in frame for all 20 stories at seven viewport sizes from 320 × 640 to 1440 × 910. The [WebKit check](../../tests/webkit.swift) loaded the local HTML file, checked all 902 Atlas hops and confirmed the ending of every story in Flow.

## Resolution of the assessment

| Review item | Implementation and evidence |
|---|---|
| BGP direction | Journey 13 follows the AS24940 advertisement through AS1299, the Orange border, the Poznań reflector and the enterprise PE. Its four legs are control links. Only the first AS transition is attributed to the selected RIS observation. |
| Shared enterprise trunk | Separate IDs identify the optical trunk, VLAN 110 in global routing and VLAN 210 in the tenant VRF. Journey 8 uses the VPN leg. The builder rejects an ambiguous pair and a backwards directed step. |
| Mobile | EN-DC distinguishes radio legs from bearer types, X2-C from X2-U and N9 from N6. Journeys cover LTE attach, secondary-node addition, Wi-Fi Calling, standalone registration, authentication, sessions, QoS, charging, handover, release, home routing and local breakout. UKE permits establish authorisations, with configuration and role assignments qualified separately. |
| Products and local software | Journeys 11 and 12 use the illustrative cache-facing router. The commercial product retains its own record. The NGINX, Gunicorn and PostgreSQL handoffs are local process links. |
| Evidence wording | Francuska 101 and Adamskiego 7 remain distinct. The RPKI record separates a planned date, the later indexed statement and unknown present scope. Internet.world and Internet.optimum have distinct AS5617 traffic conditions. The 2025 backbone disclosure is dated separately from earlier counts. |
| Public routing and access | The six-network comparison includes AS12743, 329 observed paths ending in 5617 12743 for 194.9.223.0/24 and the qualified AS49544 observation. It preserves all 314 AS5617 neighbour-position records. The path explorer covers 118 prefix/time snapshots. |
| Full transaction | Journey 99 has 22 phases, 90 stops and 89 explicit legs from access setup to the rendered response. It is an integrated example. The QUIC, DS-Lite, translation, cache and retransmission alternatives are separate. |
| Handoffs | DSL, DOCSIS, fixed wireless, radio-site roles, Atlantic connectivity, satellite providers and research networks have onward paths with evidence limits. Ignoring plane and direction gives one component of 445 elements and separate groups for the 32-element metro design, 10-element IPv4 lab and 12-element economics section. This is a graph check. It makes no forwarding claim. |
| Reproduction | Two fresh guest runs passed. The second started from the exported ZIP and the local package cache. The six [Junos drafts](../../src/metro_lab/junos/) and [field plan](../../src/metro_lab/operations/acceptance.md) are ready for bench review. No physical load or Junos test has run. |

## What the evidence covers

The Atlas retains all 444 original element IDs as roles or details, the 85 background notes, the ten-file IPv4 bundle and the original AS5617 RIS record. The 122 journeys have 789 transitions across 911 stops. Of 1,173 visible elements and connections, 385 have a primary Documented label, 169 Measured, 213 Standard and 406 Design example. An additional 170 of the examples carry a separately supported statement. They remain examples. All items have sources.

[The 932 citations](exports/Atlas-sources.csv) resolve to 931 distinct request URLs after page fragments are removed. A separate HTTPS check retrieved 887 entries. Of the 45 unconfirmed entries, 38 returned HTTP 403, four returned 406, two returned 202 and the historical [Orange Wholesale PDF](https://hurt-orange.pl/wp-content/uploads/2023/02/E-book-Jak-szybko-i-sprawnie-uruchomic-usluge-dostepu-do-internetu.pdf#page=9) returned 404. The audit timestamp, target, type, length and digest are recorded by citation. Responses and public data can change. Publisher restrictions, archived quotations, historical announcements and vendor capabilities need separate interpretation. See [the methods and direct RIPE links](../../tools/observations.md).

## Verification

* The [offline report](offline.txt) records 38 passing Python tests, graph and guest checks, package and response verification, and matching HTML and RIPE extract hashes. The 112 Debian packages total 175,476,272 bytes. The two public data caches and package directory are local only.
* The [browser results](browser.json) cover every element, connection, journey stop, 14 metro cable IDs, 52 physical-path checks and 200 measured directions. The 674 labels have no duplicated placements, missing labels, box overlaps or page-edge clipping in the tested rendering. Each of the 310 stack records also passed direction checks across 550 available views. The main render checks ran in Chromium. A [separate WebKit run](webkit.json) loaded the HTML without a server and checked the chart, journey and library counts. The Playwright CLI restricts direct file navigation, so its click and download checks used a loopback server and disabled external access during graph traversal.
* The [SVG](../../Internet-Atlas.svg) matches the full-layer export even when selected layers were hidden on screen. The [print check](print.txt) confirms one landscape A0 page in the tested export. Rendering and PDF metadata can vary with platform fonts and browser builds.
* The [guest verifier](../../src/metro_lab/verify.py) checks identities, input hashes, address families, next hops, failed-link exclusions, AS paths, TCP port correlation, hop limits and application results. All 52 files in the exported [lab manifest](metro-checksums.txt) passed. This is a local consistency record. It has no third-party attestation.

| Observed quantity | [Embedded run](../../src/metro_lab/results/verified.json) | [Exported-kit rerun](rerun/verified.json) |
|---|---:|---:|
| IPv4 trace hops before, during and after failure | 4 → 6 → 4 | 4 → 6 → 4 |
| IPv6 baseline and failure cases | 52 passed | 52 passed |
| IPv6 restoration cases | 48 passed | 48 passed |
| Directions checked from handshake packets | 200 | 200 |
| Slowest whole batch through application verification | 5,414.0 ms | 5,488.0 ms |
| Largest sampled echo-reply gap | 5,189.74 ms | 5,183.21 ms |
| Sequential validator outages | 2 passed | 2 passed |
| IPv6 MTU reduction and retry | 1,500 → 1,400 | 1,500 → 1,400 |

The guest used 100% frame loss on both ends of a selected span or every data link of X or Y. Management and processes remained up. Batch times include detection, polling, scheduling and service checks. They do not predict production convergence. Both runs exercised DNSSEC including negative and tampered data, TLS 1.3, the expected HTTP/1.1 response, a wrong-name rejection and path MTU handling. The browser's HTTP/2 example is separate.

The three 10 Mb/s UDP samples are software checks. [700 calculated directional loads](exports/projected-load.csv) assign 15 Gb/s per client/server pair in each direction across the observed TCP paths. Peak modelled port utilisation is 60%. Actual 60 Gb/s service, routing hardware, optics, power loss, loaded queues, physical diversity and site failures need field tests. All [75 field rows](../../src/metro_lab/operations/field-results.csv) are marked UNTESTED. Orange's confidential inventory, unreported peerings, live subscriber routes and internal policy remain unknown.

## Portable release

The archive contains the editable sources, offline evidence, both sets of results, static drawings, exported data and build checks. From the extracted directory, run `shasum -a 256 -c SHA256SUMS`, then `python3 -I -B tools/verify.py --rebuild` and repeat the checksum command. The archive was tested in a fresh directory without the local caches. Use the [canonical acceptance plan](../../src/metro_lab/operations/acceptance.md) in place so its relative links resolve. To rebuild the archive in the project workspace run `python3 -I -B tools/release.py` after verification.

## Data products

[Elements](exports/Atlas-elements.csv) · [Links](exports/Atlas-links.csv) · [Journeys](exports/Atlas-journeys.csv) · [Sources](exports/Atlas-sources.csv) · [Graph JSON](exports/Atlas-data.json) · [Observations JSON](exports/Atlas-observations.json)

[Prefixes](exports/Atlas-prefixes.csv) · [Neighbours](exports/Atlas-AS-neighbours.csv) · [Trace attempts](exports/Atlas-UDP-traces.csv) · [Guest results](exports/Atlas-metro-results.csv) · [Ports](exports/Atlas-ports.csv) · [Bill of materials](exports/Atlas-parts.csv)
