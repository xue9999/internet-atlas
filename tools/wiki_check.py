#!/usr/bin/env python3
"""Check local Atlas links and single coverage of the three wiki directories offline."""
import ast
from collections import Counter
from functools import cache
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import atlas_lookup

WIKI = ROOT / 'wiki'
LINK = re.compile(r'\]\(\s*(<[^>]+>|(?:[^\s()]|\([^()]*\))+)(?:\s+"[^"]*")?\s*\)')


def prose(path):
    fence = ''
    for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        marker = re.match(r'^ {0,3}(`{3,}|~{3,})(.*)', line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ''
        elif marker:
            fence = marker[1]
        else:
            yield number, line


def slug(title):
    return re.sub(r'[^\w -]', '', title.lower().strip()).replace(' ', '-')


@cache
def headings(path):
    ids = set()
    for _, line in prose(path):
        if match := re.match(r'^ {0,3}#{1,6}\s+(.+)', line):
            base = slug(match[1])
            name, number = base, 0
            while name in ids:
                number += 1
                name = f'{base}-{number}'
            ids.add(name)
    return ids


def valid_target(path, fragment):
    if not path.is_relative_to(ROOT) or not path.exists():
        return False
    if not fragment:
        return True
    if path.suffix == '.md':
        return fragment in headings(path)
    lines = re.fullmatch(r'L(\d+)(?:-L?(\d+))?', fragment)
    return bool(lines and path.is_file() and
                1 <= int(lines[1]) <= int(lines[2] or lines[1]) <= len(path.read_bytes().splitlines()))


def compare(label, expected, actual):
    expected, actual = Counter(expected), Counter(actual)
    if expected != actual:
        raise SystemExit(f'{label} missing {list((expected - actual).elements())}, '
                         f'extra or repeated {list((actual - expected).elements())}')
    return expected.total()


def links():
    pages = sorted(WIKI.glob('*.md'))
    index = WIKI / 'index.md'
    indexed, errors, count = [], [], 0
    guides = [ROOT / 'README.md']
    for folder in ('src', 'tools', 'docs'):
        guides.extend((ROOT / folder).rglob('*.md'))
    for page in [*pages, *guides]:
        for number, line in prose(page):
            for raw in LINK.findall(re.sub(r'(`+).*?\1', '', line)):
                url = urlsplit(raw.strip('<>'))
                if url.scheme or url.netloc:
                    continue
                path = (page.parent / unquote(url.path)).resolve() if url.path else page
                count += 1
                if not valid_target(path, unquote(url.fragment)):
                    errors.append(f'{page.relative_to(ROOT)}:{number} broken link {raw}')
                if page == index and path in pages and path != index:
                    indexed.append(path.name)
    if errors:
        raise SystemExit('\n'.join(errors))
    compare('Index', [p.name for p in pages if p != index], indexed)
    print(f'{len(pages)} wiki pages, {len(guides)} supporting documents and {count} local links checked.')


def directory(name):
    return '\n'.join(line for _, line in prose(WIKI / name))


def coverage():
    data = json.loads(atlas_lookup.EXPORT.read_bytes())
    # Search IDs must address one record, even when a group shares its first member's ID.
    rows = list(atlas_lookup.records(data))
    total = sum(len(data[k]) for k in ('nodes', 'edges', 'lib', 'systems', 'stories'))
    total += sum(len(n.get('members', ())) + len(n.get('internal', ())) for n in data['nodes'].values())
    total += sum(len(e.get('cases', ())) for e in data['edges'])
    if len(rows) != total or len({key.casefold() for key, *_ in rows}) != total:
        raise SystemExit('Missing or repeated lookup IDs')
    for key in ('#95', 'AS32934', 'net_chat', 'hq.vpn', 'whatsapp-5g', 'cloud_cpu'):
        matches = atlas_lookup.lookup(data, key)
        if not matches or matches[0][:2] != (0, key):
            raise SystemExit('Lookup failed for ' + key)
    print(f'{total} distinct lookup IDs checked.')
    regions = []
    for section in directory('regions.md').split('\n### ')[1:]:
        title, _, body = section.partition('\n')
        keys = re.findall(r'\[`(\w+)` · ', body)
        regions.append((title, *keys))
    n = compare('Regions', [(s['num'] + ' · ' + s['title'], s['key']) for s in data['sections']], regions)
    rows = [tuple(cell.strip() for cell in line.split('|')[1:4])
            for line in directory('networks.md').splitlines() if re.match(r'^\|\s*AS\d', line)]
    m = compare('Networks', [(f"AS{s['asn']}", s['name'], f"`{s['focus']}`") for s in data['systems']], rows)

    # Inspect the cited function without importing or executing a story module.
    stories = []
    scope = {'public':'Public AS handoffs', 'condensed':'Public AS handoffs', 'lab':'Lab AS handoffs',
             'single':'One provider', 'private':'Private and local exchanges', 'local':'Private and local exchanges'}
    group = None
    for line in directory('stories.md').splitlines():
        if line.startswith('## '):
            group = line[3:]
        if not line.startswith('- '):
            continue
        row = re.fullmatch(r'- `([\w-]+)` · .+ · \[`(\w+)\(\)`\]\(([^)]+)\)', line)
        if not row:
            raise SystemExit('Malformed story entry ' + line)
        key, function, source = row.groups()
        path = (WIKI / source).resolve()
        if path.parent != ROOT / 'src/traces' or path.suffix != '.py':
            raise SystemExit(f'Expected a module in src/traces for {key}, found {source}')
        tree = ast.parse(path.read_bytes())
        if not any(isinstance(f, ast.FunctionDef) and f.name == function and
                   any(isinstance(v, ast.Constant) and v.value == key for v in ast.walk(f)) for f in tree.body):
            raise SystemExit(f'{key} missing from {source} {function}()')
        stories.append((key, group))
    k = compare('Stories', [(s['id'], scope[s['routing']['kind']]) for s in data['stories']], stories)
    print(f'{n} regions, {m} networks and {k} stories each indexed once.')


if __name__ == '__main__':
    links()
    coverage()
