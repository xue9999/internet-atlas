# Packet stories

Author each group in a standalone Python file with a function `stories()` returning a **list** of plain dictionaries. Use Python helpers to generate repeated packets and encapsulations. No imports from other trace modules. Use only printed narrative, no external scripts or markup. An example of the exact shape follows.

```py
def stories():
    return [dict(
        id='resolver-cache', title='Look up a cached name', category='Web', # short title, 1–3 word category
        intro='You open a link. Your computer needs the address of the server.', # start with the action
        assumptions='The computer is connected and has a fresh neighbour entry. The DNS cache is warm.', # prerequisites, what is illustrative or condensed
        outcome='The computer can now use the IPv4 address to start a connection.', # completion
        sources=[('DNS messages · RFC 1035','https://www.rfc-editor.org/rfc/rfc1035')], # real specific URLs
        nodes={'pc':('Laptop','access_user'),'dns':('Office resolver','dns_public')},
        packets=[
            dict(phase='Name lookup',name='Ask the resolver',story='The computer sends a small query on its office LAN.',hops=[
                ('pc','dns','Ethernet · laptop MAC → DNS MAC · 0x0800','IPv4 · 192.0.2.10 → 192.0.2.53 · TTL 64','UDP · 53102 → 53','DNS · ID 0x42 · RD=1 · A www.example.','Ethernet FCS · CRC-32','The resolver checks its cache for a live A record.'),
            ]),
            # Include the answering packet and all other required steps.
        ]
    )]
```

Every node key is local to the story, string of lowercase letters, digits or underscores. Use an actual 499-node Atlas ID as the second tuple field for each matching role, including an analogous role, or use '' for a new example actor. Never use a removed ID. A reused symbol is a role, never evidence of a particular deployment. Use actual pairs of connected Atlas IDs where they fit. The player follows the specified order. It draws and marks any missing spans or new actors as illustrative. Every hop is directed and exactly eight strings in this order.

1. Sender key
2. Receiver key
3. Link layer, including representative frame addressing, flags or tags as appropriate
4. Network layer, with addresses, TTL or hop limit and outer header fields where applicable
5. Transport / tunnel fields including ports, representative flags and sequence information where appropriate
6. Application or inner payload, showing what is and is not visible on the wire
7. Trailer or integrity field e.g. Ethernet FCS, radio link CRC, any applicable record tags. No fictional TCP trailer. Name which layer owns a field.
8. Narration of the receiving actor's processing and reason for dropping, replying, forwarding or changing something

When adding or changing actors, update the story's portrait and landscape layouts in [trace_layout.js](../trace_layout.js). Give each actor without an Atlas ID a position in `examplePins` in [trace_map.js](../trace_map.js). Use Atlas drawing coordinates for these pins. Preview the entire exchange, including replies, in both Atlas and Flow. The [player checks](../../tests/player.js) exercise both views at seven viewport sizes.

Within a packet, each hop begins where the last ended. Use a new packet for a reply or a new connection. An encapsulated packet can continue through multiple hops with updated layer fields. Explain transformations where they occur. Use real protocol mechanics and coherent illustrative values, documentation IPs or private addressing. A packet may represent a repeated pattern, label condensed exchanges explicitly. Keep fields human-readable, compact, clear and specific. Phase can span multiple packets. Present prerequisites or name an established state, then show causal requests, acknowledgements, completion and responses. Do not mix up Wi-Fi, Ethernet and radio links. Show protocol headers even when payloads are opaque. Do not disclose private contents as visible to transit routers. Distinguish application receipts from transport ACKs. No semicolons in narrative or colons to introduce an explanation. IP addresses, protocol conventions and URLs are fine. Use one or more verified authoritative references for each scenario.
