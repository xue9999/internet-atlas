# Atlas data format

The section order and geometry come from [design.py](design.py). A section can be loaded from a JSON file in [data](data/) or generated in Python. Its keys are `title`, `subtitle`, `sources`, `nodes`, `edges`, `boxes` and `routes`. The user-facing section title is independent of its stable key.

| Record | Ordered fields |
|---|---|
| Local source | Publisher, title, HTTPS URL, supported claim or scope |
| Node | Stable ID, local column, local row, title, subtitle, icon, evidence, body, citations, optional model or implementation |
| Edge | Source ID, target ID, plane, evidence, label, explanation, citations, optional attributes |
| Box | First column, first row, width, height, caption, `as` or `group` |
| Journey | Title, space-separated node IDs, scope and explanation, optional selections and phases |

Grid coordinates start at zero. Use a single node per cell. Use stable lowercase IDs and isolate generated source names by section. Integer references in definitions use the original one-based bibliography. Named sources are resolved by key and consolidated by exact URL. In exported JSON, `r`, `basisRefs`, `methodRefs` and `observationRefs` are zero-based indices into `lib`. Visible numbers and CSV citations start at one. Original background notes use their original zero-based reference arrays.

## Roles and implementations

The map uses the title and subtitle for the function and its network context. Keep model numbers, software versions and specifications in the optional final string field. It becomes `model` in JSON and the last column in the elements CSV. A newline separates model variants on a grouped card. The browser searches this text, renders it on hover and in Overview, and includes it in the exported SVG title. The body opens with what the component does. Scope notes and retrieval history go under Sources.

Group hardware variants when they have the same function and no distinct topology. Keep separate nodes for independently connected sites, endpoints and failover paths. The original `records_mx2020`, `records_mx2010`, `records_mx10003` and `records_mx960` entries are now part of `records_fleet`. The four catalogue links were removed. All five references are on the grouped node. Use the node’s `g` field for region membership. A stable ID can predate its present region.

[The grouping rules](consolidation.py) run after each journey has selected its exact links and before wire routing. Each entry in the three domain modules and the shared groups has a space-separated list of original IDs, owner first, and a title, subtitle, explanation and preview. Use one owner per role. Keep cases separate if merging them would confuse a journey’s steps or erase a distinct failure domain.

* A grouped node has `members` with the original details and `internal` for relationships between members. References are a union. Each member keeps its own scope and evidence. A relabelled singleton may carry a searchable `alias`.
* A wire can retain its original endpoint IDs in `ends`. A wire shared by equivalent connections has `cases`, each with its own direction, references and protocol details. Separate live choices keep separate wire IDs. A journey with grouped symbols uses `steps` for the precise original IDs alongside the visible `p`. Match a case by `linkIds`.
* The elements and links CSVs include the nested detail records as text. The journey CSV ends with both specific endpoint IDs. JSON retains the complete structure. [The reconstruction tests](../tests/grouping.py) compare the underlying entries, connections and stops with the previous edition.

## Claims

The primary field `e` is one of `fact` for a documented claim, `observed` for a measured record, `standard` for a protocol or architecture and `example` for a proposed arrangement. A separate `scope` limits the claim. Optional `basis`, `basisEvidence` and `basisRefs` qualify an independent supported statement. The secondary badge never upgrades the primary claim. `capture` selects a local console record. Optional `headers` contain the envelope, source-side role, destination-side role and qualification. Reverse display swaps the two roles. See [packets.py](packets.py).

Each source has a `check` receipt from [source-audit.json](source-audit.json). A new source needs a new receipt. Use `python3 -B src/package.py --draft` while collecting new inputs, export a fresh check with [check_sources.py](../tools/check_sources.py), review any change in status or publisher, then update the frozen receipts and rebuild normally. Retrieval is independent of the primary badge.

## Paths and directions

The planes are `data`, `private`, `local`, `control`, `dns`, `physical`, `business` and `admin`. Local links join software roles. Business arrows point from a payer. Control, business and administrative arrows are directed unless the definition explicitly sets `both`. Other planes can be traversed either way. An edge ID defaults to its endpoints, plane and normalised label. Give the edge an explicit `id` when its identity must survive a label edit or distinguish parallel services. The builder rejects duplicate IDs, missing endpoints and illegal or ambiguous traversals.

In a journey, `via` maps zero-based leg positions to exact link IDs or unique labels. Use an integer-keyed Python mapping. `phases` contains ordered triples of first leg, heading and explanation, starting at leg zero. A repeated node is legal. The output `p` contains the ordered nodes, `links` indexes the edge table, and `linkIds` is the corresponding stable-ID sequence. Every consecutive pair requires exactly one legal choice. See [connections.py](connections.py) and [regressions.py](../tests/regressions.py).

## Packet stories

The HTML and JSON export include a `stories` array. The [authoring guide](traces/README.md) defines actors, opening conditions, protocol references and ordered packet hops. Each packet has its own path. The sender and receiver determine direction, including for answers to a control request. The [binder](packet_stories.py) resolves the appropriate wire after grouping. Each `links` entry is a zero-based edge index or `-1` for an explicitly illustrative span. An existing wire anchors the drawing only. The player's examples and their reference URLs are independent of the map's evidence register.

The [route renderer](trace_map.js) fits the union of all hops in a story, including separate requests, replies and service legs. It keys mapped connections by edge index and illustrative spans by unordered actor pair. The current hop supplies the direction. Each mapped path follows the Atlas wire and continues to the centre of each device symbol. Example pins and [Flow coordinates](trace_layout.js) affect only the display. They add no vertices, links or deployment claims to the underlying graph.

[Build checks](trace_checks.py) require contiguous directed hops within each packet. [Regression tests](../tests/trace_packets.py) exercise parallel service selection, acknowledgements, encapsulation, address translation, visibility of protected data and multicast delivery. [Player tests](../tests/player.js) compare every inspector value and route direction to the embedded data.

## Measurement and lab data

[Evidence methods](../tools/observations.md) document the `observations` dictionary. The legacy `ris` object remains an independent comparison for the original 329 rows. `experiment` is recomputed from both archived console transcripts before embedding. The downloadable JSON omits duplicate ZIP bytes and text files, which the two kits supply separately. The [metro bundle](metro_kit.py) has deterministic member order, timestamps and a SHA-256 manifest. The test scripts use no access to production networks.
