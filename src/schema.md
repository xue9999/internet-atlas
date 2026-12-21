# Atlas data format

[Map inputs](../wiki/regions.md) → [grid](design.py) → [packager](package.py) → [Atlas-data.json](../output/verification/exports/Atlas-data.json)

The browser reads `w`, `h`, `sections`, `nodes`, `edges`, `lib`, `gloss`, `systems` and [`stories`](traces/README.md). Each section supplies a title, subtitle and these ordered records. Coordinates start at zero.

| Input | Fields in order |
|---|---|
| `sources[key]` | Publisher, title, HTTPS URL, scope |
| `nodes[]` | ID, column, row, title, subtitle, icon, evidence, description, citations, optional model |
| `edges[]` | From ID, to ID, plane, evidence, label, description, citations, optional attributes |
| `boxes[]` | Column, row, width, height, caption, kind (`as` or `group`) |

## Roles and implementations

Keep IDs stable. In the export, `g` identifies the section, `t` the role, `u` its context and `d` its description. Put hardware or software variants on separate lines in `model`. For example, `records_fleet` lists the MX chassis together. Keep independently connected endpoints separate.

[Grouping](consolidation.py) puts the owner ID first in `GROUPS`. One visible node occupies each used cell. Inspect `members` for component claims, `internal` for connections within the group and `alias` for previous labels. On wires, `ends` preserves specific endpoints and `cases` separates bundled connections.

## Claims

[`e` and `scope`](packets.py) describe the primary claim. Use `fact` for documentation, `observed` for measurements, `standard` for specifications and `example` for illustrations. Optional `basis`, `basisEvidence` and `basisRefs` qualify an independent supporting claim.

Input citations use one-based [reference numbers](refs.json) or unique source keys. The packager merges exact URLs. Exported `r` and `basisRefs` index `lib` from zero. Add one for display. Each URL requires a [retrieval receipt](../tools/observations.md#source-retention-and-limits).

## Paths and directions

[Edges](connections.py) use `a` and `b` for endpoints and `k` for the plane. Control, business and admin arrows are directed unless `both` is true. Data, private, local, DNS and physical connections allow both directions. IDs default to endpoints, plane and normalised label. Give parallel services explicit unique IDs. Optional `headers` list envelope, sending role, receiving role and scope.

## Autonomous systems

[`FEATURED`](networks.py) provides integer `asn`, operator `name`, colour `ink`, visible node `focus` and searchable `detail`. Start an `as` caption with the ASN, e.g. `AS32934 Meta`. [Membership](systems.js) follows box geometry. One ASN may span multiple boxes. Assign [packet handoffs](traces/README.md#showing-as-handoffs) separately.
