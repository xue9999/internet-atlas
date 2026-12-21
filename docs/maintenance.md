# Browser checks and release

Start with the [build](../wiki/build.md). Serve only the generated page on loopback.

```sh
mkdir -p output/playwright/serve
ln -sf ../../../Internet-Atlas.html output/playwright/serve/index.html
python3 -m http.server 8194 --bind 127.0.0.1 --directory output/playwright/serve
```

In a second terminal at the project root, run the Chrome suites. The CLI installation can require a connection.

```sh
(
  set -e
  atlas_browser() {
    npx --yes --package @playwright/cli@0.1.27 playwright-cli -s=atlas "$@"
  }
  atlas_browser open http://127.0.0.1:8194/ --browser=chrome
  trap 'atlas_browser close' EXIT
  for suite in player roles evidence interaction fluent browser
  do
    log="output/playwright/$suite.run.log"
    atlas_browser run-code --filename="tests/$suite.js" >"$log" 2>&1
    grep -q '^### Result' "$log"
    if grep -q '^### Error' "$log"; then cat "$log"; exit 1; fi
  done
  python3 -B tests/exports.py
  cmp output/playwright/all-layers.svg output/playwright/Internet-Atlas.svg
)
```

Stop the server. Review the [handoff](../wiki/whatsapp.md) in both layouts and the download contents. On macOS, run these checks and inspect the results.

```sh
xcrun swift tests/webkit.swift >output/playwright/webkit.json
xcrun swift tests/print.swift output/playwright/check-print.pdf output/playwright/check-print.txt >output/playwright/print.txt
```

Keep the reviewed SVG and A0 PDF in the root. Refresh the [exports](../output/verification/exports) with the map JSON and both CSVs. Update [verification](../output/verification) with each suite’s JSON result, the handoff screenshot, WebKit and print results.

## Packaging

Set the edition date in [release.py](../tools/release.py). Check an extracted copy with the [offline verifier](../wiki/build.md#checks) and the root manifest before publication. Keep the ZIP and download manifest on the release.

```sh
python3 -I -B tools/verify.py --rebuild --browser-exports
python3 -I -B tools/release.py
shasum -a 256 -c SHA256SUMS
shasum -a 256 -c output/release/SHA256SUMS.txt
```
