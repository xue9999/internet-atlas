# What does the evidence establish?

[Index](index.md) · [Claim fields](../src/schema.md#claims)

Read each badge with its scope. **Documented** attributes a claim to a publication. **Measured** describes an observation at a given time and vantage point. **Standard** defines behaviour. **Design example** marks a proposed placement, route or configuration. A supporting badge can cover a different claim.

## Citations

**References** on an item uses one-based numbers. #514 is the TPIX member table at `lib[513]` in the [export](../output/verification/exports/Atlas-data.json). **About this story** gives scenario-specific sources.

The December 2026 [HTTP receipts](../src/source-audit.json) cover 940 references. 895 were retrieved and 45 remained unconfirmed, including #95 (404). Retrieval alone cannot validate a claim. [Audit method](../tools/observations.md#source-retention-and-limits)

## Measurements

- [Story samples](../src/measurements/story-routes.json) pair DNS answers on 21 December with RIS origins on 19 December 2026. [Checks](../tools/story_routes.py) compare endpoints and origin ASNs. Forwarding remains inferred.
- [RIPE observations](../src/observations.json) separate advertised paths from probe replies. See [times and limits](../tools/observations.md) and the [WhatsApp example](whatsapp.md).
- [IPv4 failover](../src/measurements/ipv4.txt) and [IPv6 checks](../src/measurements/guest.json) ran in isolated guests. [Projected loads](../src/measurements/projected-load.csv) model traffic on those paths. Physical equipment and throughput remain untested.
