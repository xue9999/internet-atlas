"""Read the standalone Atlas exactly as the browser does."""
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / 'Internet-Atlas.html'
EXPORTS = ROOT / 'output/verification/exports'
RUNTIME_FIELDS = {'w', 'h', 'sections', 'nodes', 'edges', 'lib', 'gloss', 'stories', 'systems'}


def runtime_data():
    source = HTML.read_text(encoding='utf-8')
    payload = source.split('<script id="data" type="application/json">')[1].split('</script>')[0]
    data = json.loads(payload)
    if data.keys() != RUNTIME_FIELDS:
        raise AssertionError(f'Unexpected Atlas fields {sorted(data.keys() ^ RUNTIME_FIELDS)}')
    return data
