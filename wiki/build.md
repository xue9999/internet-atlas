# Editing and verifying the Atlas

[Index](index.md) · [Data format](../src/schema.md)

| Change | Edit |
|---|---|
| Map content | [Region inputs](regions.md), [layout and connections](../src/design.py), [claim scope](../src/packets.py) |
| Grouping and geometry | [Grouping](../src/consolidation.py), [wires](../src/wiring.py), [symbols](../src/stencils.py) |
| AS areas and labels | [Operators](../src/networks.py), [membership](../src/systems.js) |
| Packet exchange | [Story functions](stories.md), [authoring rules](../src/traces/README.md) |
| Interface | [Map](../src/app.js), [player](../src/trace.js), [template](../src/index.html) |

## Checks

From the repository root with Python 3.12, run `python3 -I -B tools/wiki_check.py` for documentation. It checks local links, unique IDs and one entry per region, operator and story.

Build changes with `python3 -B src/package.py`. Review the affected [content digests](../tests/content.py) and [refresh browser exports](../docs/maintenance.md). Run `python3 -I -B tools/verify.py --rebuild` for a byte comparison and the full offline suite. Add `--cache` only with the original HTTP and RIPE responses in `output/reproduction/`.

[Browser and release steps](../docs/maintenance.md) · [Chrome results](../output/verification/browser.json) · [WebKit](../output/verification/webkit.json) · [A0](../output/verification/print.txt)
