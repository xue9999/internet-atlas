# Maintaining Internet Atlas

[Reader guide](../README.md) · [Data format](../src/schema.md) · [Story format](../src/traces/README.md) · [Verification report](../output/verification-2026-12-20/README.md)

Run commands from the repository root unless a section specifies another directory. Open the checked-in HTML directly for ordinary use. The build, graph checks and recorded lab replay run offline. Browser tests and fresh VM experiments have separate requirements.

## How the application fits together

| Task | Entry points |
|---|---|
| Add a region, role or connection | [Section layout](../src/design.py), [section data](../src/data/), [graph](../src/core.py), [connections](../src/connections.py) |
| Group hardware variants without losing model search or topology | [Consolidation](../src/consolidation.py), [reconstruction tests](../tests/grouping.py) |
| Change the drawing | [Stencils](../src/stencils.py), [wire routing](../src/wiring.py), [map styles](../src/map.css) |
| Add a packet exchange | [Story modules](../src/traces/), [link binding](../src/packet_stories.py), [validation](../src/trace_checks.py) |
| Change playback or packet inspection | [Player](../src/trace.js), [Atlas projection and movement](../src/trace_map.js), [Flow layouts](../src/trace_layout.js), [styles](../src/trace.css) |
| Review measurements and sources | [Evidence methods](../tools/observations.md), [frozen measurements](../src/observations.json), [source receipts](../src/source-audit.json) |
| Build the single-file application | [Packager](../src/package.py), [HTML template](../src/index.html), [application](../src/app.js) |
| Check a release | [Offline verifier](../tools/verify.py), [browser exports](../tests/exports.py), [packet playback](../tests/player.js) |

The packager assembles the graph, resolves each journey and packet path, embeds the data, stencils, fonts, styles, JavaScript and lab kits, then writes `Internet-Atlas.html`. Edit the inputs under `src/`. A build overwrites manual edits to the generated HTML.

## Make a change

1. Start with a clean checkout. Run `python3 -I -B tools/verify.py` to check the published inputs and exports. For a byte-for-byte rebuild, add `--rebuild`. This replaces the HTML, then compares it to its previous hash. The reference environment is CPython 3.12.2 with zlib 1.2.12.
2. Edit the relevant source. For equipment, name the role first and keep model details searchable. For a new story, bind the actors, enter explicit request and response hops, and supply both layouts as described in the [authoring guide](../src/traces/README.md).
3. Run `python3 -B src/package.py` to write the application. Check the affected view. For a story, confirm the sender, receiver, packet direction, encrypted fields and any change of return path.
4. Run the browser checks below. Review intentional differences in the exported tables, static drawings and evidence. Update the reviewed copies and corresponding regression expectations only after explaining the differences. The offline suite compares against the frozen edition, so a changed dataset can fail until its reviewed exports agree.
5. Run `python3 -I -B tools/verify.py --rebuild --browser-exports` and inspect the resulting Git diff before packaging.

### Data and lab boundaries

The clone contains processed observations, HTTP receipts, locked dependencies and two recorded lab runs. The verifier checks the supplied logs without starting a VM. To run individual replay commands from the [lab guide](../src/metro_lab/README.md), first change into `src/` or the unpacked Metro kit root. A fresh experiment requires QEMU and the locked guest packages.

The original HTTP responses, RIPE inputs, Debian packages, browser work files and intermediate checkpoints are excluded. Use `--cache` only in a workspace with the original inputs under `output/reproduction/`. The [retrieval guide](../tools/observations.md) explains how to collect a separate set for comparison.

## Browser verification and static exports

Serve only the generated HTML on loopback. A symlink keeps the latest build visible during local testing.

```sh
mkdir -p output/playwright/serve
ln -sf ../../../Internet-Atlas.html output/playwright/serve/index.html
python3 -m http.server 8194 --bind 127.0.0.1 --directory output/playwright/serve
```

In a second terminal at the project root, use the tested Playwright CLI and a compatible Chromium browser. The browser suite switches the loaded page offline during its traversal. The CLI installation can need a network connection.

```sh
(
  set -e
  atlas_browser() {
    npx --yes --package @playwright/cli@0.1.27 playwright-cli -s=atlas "$@"
  }
  atlas_browser open http://127.0.0.1:8194/
  trap 'atlas_browser close' EXIT
  for suite in player roles evidence interaction kit fluent observatory recorded browser
  do
    log="output/playwright/$suite.run.log"
    if ! atlas_browser run-code --filename="tests/$suite.js" >"$log" 2>&1 ||
       grep -q '^### Error' "$log" || ! grep -q '^### Result' "$log"
    then
      cat "$log"
      exit 1
    fi
  done
  python3 -I -B tools/verify.py --browser-exports
)
```

The generated SVG, A0 PDF, ZIPs, tables, JSON and screenshots are in `output/playwright/`. Compare `all-layers.svg` and `Internet-Atlas.svg` there and retain the full SVG and `check-print.pdf` as release copies. PDF metadata can vary per print. Stop the loopback server after testing. On macOS, `xcrun swift tests/webkit.swift` loads the HTML directly from a string in a nonpersistent WKWebView. `xcrun swift tests/print.swift Internet-Atlas-A0.pdf /tmp/atlas-text.txt` reports page size and selected terms.

## Interface

The drawing and its controls use an offline implementation of Fluent 2 design patterns. Microsoft’s [Fluent UI System Icons](https://github.com/microsoft/fluentui-system-icons) are embedded in the HTML and SVG with [their MIT licence](../src/fluent-license.txt). No JavaScript framework or remote font service is required. Layout and inspector styles live in `src/style.css` and `src/trace.css`, SVG styling in `src/map.css`, the device and evidence palette in `src/surface.js` and toolbar behaviour in `src/workspace.js`.

The network drawing uses original vector symbols from `src/stencils.py`. Each device has a function-specific symbol, a role and a detail line visible at higher zoom. Hardware models and software appear in the preview, inspector and searchable data. The SVG preserves these details as hover text. The teal cloud represents private connectivity and carries no encryption guarantee. The routing grid in `src/wiring.py` reserves space for symbols, captions and headings. Crossing lines do not form junctions. Select a line to inspect its endpoints.

## Package a reviewed edition

The [release script](../tools/release.py) archives the existing HTML, SVG, A0 PDF, Metro kit, documentation, source, tests and reviewed evidence. It does not refresh browser exports. Review the file list and run the checks above first.

```sh
python3 -I -B tools/release.py
shasum -a 256 -c SHA256SUMS
shasum -a 256 -c output/release/SHA256SUMS.txt
```

Use `sha256sum -c` in place of `shasum -a 256 -c` on Linux. The root manifest covers the portable contents and is identical inside the archive. A clone also has Git metadata files. The separate `output/release/SHA256SUMS.txt` covers the five downloadable assets. Verify it from a folder containing all five downloads.

Keep the dated portable ZIP and the download manifest on the private GitHub Release. Commit the reviewed inputs, generated application, static exports, documentation and root manifest. When preparing a new edition, update the dated paths in the release script, verifier, export tests, ignore rules and documentation together. A fresh extraction should pass the offline rebuild and checksums before publishing.
