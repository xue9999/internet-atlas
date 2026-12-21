# Packet Stories

Each [story module](../../wiki/stories.md) exposes `stories()` returning a list of dictionaries. Register new modules in [`MODULES`](../packet_stories.py). Use a unique stable `id`, short `title` and `category`, then write `intro`, `assumptions` and `outcome` in plain text. State prerequisites, inferred links and condensed exchanges. Supply authoritative `(title, URL)` pairs in `sources`.

- `nodes` maps local actor keys matching `[a-z0-9_]+` to `(label, visible_node_id)`. A matching map symbol illustrates a role. Use an empty ID for an additional example actor and place it in [`examplePins`](../trace_map.js).
- `packets` lists dictionaries with `phase`, `name`, `story` and ordered `hops`. The [binder](../packet_stories.py) fills `links` with a zero-based edge index per hop or `-1` for an illustrative span. Business and admin edges cannot carry packets.
- Set both portrait and landscape positions in [`flowLayout()`](../trace_layout.js). Check the full exchange in both Atlas and Flow.

## Packet continuity

[Each hop](../trace_checks.py) contains eight nonempty strings in order.

1. Sender key
2. Receiver key
3. Link layer with framing and addressing
4. Network layer with addresses and TTL or hop limit
5. Transport or tunnel fields
6. Application or inner payload as visible at this hop
7. Integrity field and owning layer, such as Ethernet FCS
8. What the receiver does next and why

The receiver sends the next hop. Start a separate packet for a reply or new connection. Use documentation or private addresses. Update headers through encapsulation, forwarding and translation. Keep encrypted content opaque in transit. Distinguish TCP ACKs from application receipts.

## Showing AS handoffs

In [`ROUTES`](../networks.py), map the story ID to integer ASNs and their space-separated actor keys. This generates `asns`. Put Ethernet-only exchange actors in `fabric` as in `fibre-https`. Leave unknown ownership unassigned. See [handoff rules](../../wiki/networks.md) and [the WhatsApp evidence](../../wiki/whatsapp.md) for how to distinguish a supported network identity from an inferred route.
