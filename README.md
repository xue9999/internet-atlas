# Internet Atlas · Orange Polska

Follow a packet from a phone, laptop or TV through access networks, the IP backbone and the services that answer it. The Atlas combines a zoomable network drawing with animated protocol exchanges, public routing measurements and two isolated network labs.

**[Download the interactive Atlas](https://github.com/xue9999/internet-atlas/releases/latest/download/Internet-Atlas.html)** · [All release files](https://github.com/xue9999/internet-atlas/releases/latest) · [A0 PDF](Internet-Atlas-A0.pdf) · [Vector drawing](Internet-Atlas.svg) · [Lab kit](Internet-Atlas-Metro.zip)

![The full fibre route with the packet crossing from the Warsaw core router to Kraków and the inspector showing which headers changed](output/verification-2026-12-20/trace-fibre.png)

## Start here

1. Download **Internet-Atlas.html** from the private release while signed in to GitHub. If you have a clone or an extracted bundle, open [the HTML file](Internet-Atlas.html) from its root folder. GitHub’s file viewer shows the source.
2. Open the saved file in a browser. The drawing, animations, inspector and measurements work offline. Only external reference links require a connection.
3. Choose **Trace → Send a WhatsApp message from an iPhone → Play**. Watch the orange packet cross the mobile core. When the acknowledgement starts, look for the return router. Press **Space** to pause and **←** or **→** to compare neighbouring hops.

This edition covers **18 regions, 499 elements and 674 connections**. Its 20 packet stories contain 337 selected transmissions and protocol events across 902 directed hops. Another 122 map journeys explain infrastructure, services and operations.

| What you want to do | Where to start |
|---|---|
| Follow a connection or compare request and reply paths | [All 20 stories with protocol references](output/verification-2026-12-20/stories.md) |
| Find equipment by role or model | [Regional grouping decisions](output/verification-2026-12-20/grouping.md) |
| Inspect the source data | [CSV and JSON exports](output/verification-2026-12-20/exports/) · [Data format](src/schema.md) |
| Interpret the routing measurements | [RIPE and BGP methods](tools/observations.md) |
| Reproduce the network exercises | [IPv4 and IPv6 lab guide](src/metro_lab/README.md) |
| Change the map or add a scenario | [Maintenance guide](docs/maintenance.md) · [Story format](src/traces/README.md) |
| Check the delivered edition | [Verification report](output/verification-2026-12-20/README.md) · [File checksums](SHA256SUMS) |

## Reading the map

**Regions** groups the drawing by function. Start with fixed, mobile or satellite access, then follow transport and routing, Internet services, or operations and engineering. Use **Orange Polska · IP core & service edge** to find the routers, subscriber gateways and services. **Autonomous systems & BGP** shows which networks originate prefixes and how their routes propagate. **Traceroute & anycast DNS** follows packet replies hop by hop.

The map names equipment by its job. Hover or select **IP/MPLS core routers** to compare four Juniper MX platforms used in Orange’s 2019 core. Searching for **MX960**, **MX2010**, **MX2020** or **MX10003** finds the same element. Routers with different locations, connections or failover responsibilities keep their own symbols. The separate city routers illustrate a PTX design.

Select **Exchange routers** to see how TPIX uses its chassis, routing engines, forwarding cards and optics. Search for **EPYC 9654** to open the CPU variant under **Helios compute nodes**. The GPU journey opens the GPU variant. Search also finds a single **Carrier and cloud hub** for the three references to Equinix WA1. Each variant keeps its specifications and reference numbers. The [regional review](output/verification-2026-12-20/grouping.md) explains what was combined and what remains separate.

## Follow a packet

Select **Trace** and pick one of the [20 packet stories](output/verification-2026-12-20/stories.md). Start with **Send a WhatsApp message from an iPhone**. Follow the radio traffic to the 5G core and watch the service forward a separately protected copy to the recipient’s desktop. Compare the first TCP acknowledgement with the later delivery receipt.

* **Atlas** opens with the whole exchange in view. Follow the orange packet along the highlighted hop. Teal shows the path this packet has covered and blue shows the path ahead. Grey links belong to other packets, including replies that take a different route. Dashed lines mark illustrative spans.
* Press **Play** to start. Use Space to pause or resume and the arrow keys to step one hop at a time. Select a device or line, open the packet list above the map or drag the slider to jump ahead. Replay starts at the beginning.
* Expand the map for more room. Use **+** and **−** to zoom, drag to pan and press **0** to fit the entire exchange again. **Flow** shows the same devices and links in a simplified diagram.
* The **packet inspector** shows the fields at each hop. Expand **Before this hop** to compare earlier values. On a phone, scroll down to inspect the packet. When labels would overlap, the map gives priority to the current sender and receiver.
* **Scenario & sources** lists the starting conditions, assumptions, reference material and corresponding Atlas roles. A story may begin with an active session, summarise a repeated exchange or skip intermediate transit routers. The paths, packet values and timing are illustrative. Evidence badges apply to individual map items.

## Explore the rest of the Atlas

* Select **Trace**, **Map journeys** and **FTTH · sign-in to displayed response**. This 22-phase journey follows activation, AAA, prefix delegation, address configuration, a DNS lookup, address selection, TLS and HTTP/2, a CDN miss, the origin application and the response. Choose a phase or advance one step. The example uses reserved identifiers. HTTP/3, a cache hit, DS-Lite, native dual stack and translation have separate journeys.
* **BGP** opens the original 83.0.0.0/11 example. Select another prefix, instant or collector. Use **Neighbours** to compare AS-level observations across six networks. **Traceroutes** opens existing RIPE Atlas samples, including timeouts and error replies. The [methods](tools/observations.md) describe the filters, VRP times, measurements and original data.
* Select an element for its **Overview**, **Connections** and **Sources**. The first tab explains the job and shows the implementation. For example, the **IPv6 prefix server** uses ISC Kea and **Subscriber authentication** uses FreeRADIUS in the proposed design. Select a line for its endpoints, direction and protocol stack. Open **Sources** for references, deployment limits, measurement context and retrieval history.
* **Build kit** includes two isolated Linux labs, transcripts, software locks, router drafts, patch schedules, a traffic model and a field record. In the failure viewer select the cable model, client SYN or server SYN-ACK. Compare each outage and recovery. The [replay guide](src/metro_lab/README.md) and [commissioning plan](src/metro_lab/operations/acceptance.md) distinguish guest tests from unperformed hardware work.
* The drawing can be dragged, scrolled or pinched. Use **0** for the full map, **O** for Orange and **/**, **⌘K** or **Ctrl+K** for search. The layer menu changes the view. SVG export and print include all layers. The [CSV and JSON exports](output/verification-2026-12-20/exports/) can be inspected independently.

## Scope of the evidence

| Primary evidence | Elements | Connections |
|---|---:|---:|
| Documented | 227 | 158 |
| Measured | 60 | 109 |
| Standard | 90 | 123 |
| Design example | 122 | 284 |
| Total | 499 | 674 |

Read the qualifiers on the record. A measurement can be a public RIS or Atlas sample or an explicitly identified private lab run. A service description covers the named service, an equipment reference covers capability and a standard describes a mechanism. A path through several independently documented items can still be hypothetical. The 406 primary design examples keep private configurations, site choices and possible paths separate. Of those, 170 have an additional, separately qualified fact, standard or measurement. All 1,173 visible items cite at least one source.

The [source register](output/verification-2026-12-20/exports/Atlas-sources.csv) records a retrieval result for every citation. The audit retrieved 887 and left 45 unconfirmed. Commercial relationships, capacities, permits, product specifications and routing observations have different effective dates. The drawing cannot establish a full private inventory, the complete Internet or the route of a particular subscriber.

## Build and verify

To work on the source, clone the private repository with an authenticated GitHub account. The offline checks use the Python standard library. The tested build uses CPython 3.12.2.

```sh
gh repo clone xue9999/internet-atlas
cd internet-atlas
python3 -I -B tools/verify.py
```

To rebuild the standalone HTML and compare it byte for byte with this edition, run `python3 -I -B tools/verify.py --rebuild` in a clean checkout. For an intentional edit, use `python3 -B src/package.py`. The [maintenance guide](docs/maintenance.md) covers the source layout, browser tests, export checks and release packaging.

## Embedded assets

The Atlas uses original [network stencils](src/stencils.py). The interface includes [Microsoft Fluent UI System Icons](https://github.com/microsoft/fluentui-system-icons) under [their MIT licence](src/fluent-license.txt). The embedded fonts are [DM Sans](https://github.com/google/fonts/tree/main/ofl/dmsans) and [DM Mono](https://github.com/google/fonts/tree/main/ofl/dmmono). Their SIL Open Font License notices are included for [DM Sans](docs/licenses/dmsans-OFL.txt) and [DM Mono](docs/licenses/dmmono-OFL.txt).
