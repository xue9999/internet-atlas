# RIPE observations

[Importer](observations.py) · [Frozen extract](../src/observations.json) · [Evidence guide](../wiki/evidence.md)

## BGP and origin validation

The reference instant is **19 December 2026 at 08:00 UTC**. The [WhatsApp example](../wiki/whatsapp.md) uses additional dated records.

1. For [Orange CERT’s six ASNs](https://cert.orange.pl/czym-jest-cert/), [RIPEstat announced prefixes](https://stat.ripe.net/docs/data-api/api-endpoints/announced-prefixes.html) from 00:00 to 16:00 UTC yielded 98 prefixes with a visibility threshold of ten peers. Absence cannot establish inactivity.
2. Keep repeated positions and uncertain classifications from [ASN neighbours](https://stat.ripe.net/docs/data-api/api-endpoints/asn-neighbours.html). The [RIPE ASN list](https://ftp.ripe.net/ripe/asnames/asn.txt) supplies names.
3. [RIS BGP state](https://stat.ripe.net/docs/data-api/api-endpoints/bgp-state.html) covers those prefixes and 17 comparisons. Each `routes[].records` entry indexes a source ID, AS path and communities in `records`. Preserve repeated ASNs. Collector frequencies cannot establish traffic shares.
4. [RIPE NCC RPKI snapshots](https://ftp.ripe.net/rpki/) for five trust anchors predate the routes (05:03:26–05:33:27 UTC). The importer verifies published checksums. Under [RFC 6811 §2](https://www.rfc-editor.org/rfc/rfc6811.html#section-2), a covering record matching nonzero origin and permitted length gives Valid. Coverage without a match gives Invalid. No coverage gives NotFound. This checks only origin authorisation. Three extra samples for `83.0.0.0/11` have no validation claim.

## UDP traceroutes

[RIPE Atlas results](https://atlas.ripe.net/docs/apis/rest-api-manual/measurements/results-and-latest/) cover 08:00–08:30 UTC on 19 December 2026. Four probes supplied IPv4 traces and two also supplied IPv6. Only 7698 was in AS5617. Per-trace `rtt` is the median round trip in milliseconds for replies from the exact destination, or null if absent. A timeout alone cannot identify the cause.

## Source retention and limits

`queries` stores request URLs and response digests. Cached JSON wrappers have different hashes. The importer masks non-global reply addresses. Keep raw caches private. [HTTP receipts](../src/source-audit.json) record a separate retrieval with URL fragments removed. A successful response leaves claim relevance for human review.

## Replay and retrieval

Run [observations.py](observations.py) and [check_sources.py](check_sources.py) without arguments for offline audits. For a fresh comparison, fetch existing public results and cited pages separately. No probes are scheduled.

```sh
work=$(mktemp -d)
python3 -I tools/observations.py --cache "$work/ripe" --fetch --output "$work/extract.json"
python3 -I tools/check_sources.py --cache "$work/http" --fetch --output "$work/receipts.json"
```

Reuse the cache to resume. Add `--retry` to recheck unresolved HTTP entries. Record retrieval time separately because `collected` is fixed at 2026-12-20. Compare observation times, paths and replies before replacing inputs.
