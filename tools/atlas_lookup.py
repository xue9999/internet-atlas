#!/usr/bin/env python3
"""Find Atlas records offline without duplicating their contents in the wiki."""
import argparse
import json
from pathlib import Path
import re
import textwrap

EXPORT = Path(__file__).resolve().parents[1] / 'output/verification/exports/Atlas-data.json'


def records(data):
    for number, ref in enumerate(data['lib'], 1):
        check = ref['check']
        status = 'retrieved' if check['ok'] else 'unconfirmed'
        yield f'#{number}', f"{ref['org']} · {ref['title']}", ref['url'], (
            f"{ref['note']}\n{ref['url']}\n{status} · HTTP {check['status']} · {check['at']}")
    for net in data['systems']:
        yield f"AS{net['asn']}", net['name'], net['detail'], f"{net['detail']} · node {net['focus']}"
    for story in data['stories']:
        labels = {n['asn']: n['name'] for n in data['systems'] + story['routing']['extra']}
        names = [f'{labels[a]} AS{a}' for a in dict.fromkeys(story.get('asns', {}).values())]
        scope = ' · '.join([story['routing']['note'], *names])
        yield story['id'], story['title'], story['category'] + ' ' + scope, '\n'.join(
            [scope, story['intro'], story['assumptions']])
    for group, items, children in [('node', data['nodes'].values(), ('members', 'internal')),
                                   ('edge', data['edges'], ('cases',))]:
        for item in items:
            key = item['id']
            for row, locator in [(item, group)] + [
                    (v, f"{key}.{field}") for field in children for v in item.get(field, ())]:
                # Group owners can share their ID with the first detailed record.
                record_id = row['id'] if row is item or row['id'] != key else f"{locator}[0]"
                ref = ' '.join('#' + str(i + 1) for i in row['r'])
                label = ' · '.join(filter(None, (row['t'], row.get('u'), row.get('model'))))
                names = ' '.join([*row.get('alias', ()), *row.get('headers', ())])
                details = [f"{locator} · {row['e']} · {ref}", row.get('scope'), row['d']]
                if row.get('basis'):
                    support = ' '.join('#' + str(i + 1) for i in row.get('basisRefs', ()))
                    details.append(f"{row.get('basisEvidence', 'basis')} · {support} · {row['basis']}")
                yield record_id, label, names, '\n'.join(filter(None, details))


def lookup(data, query):
    needle = query.casefold()
    hits = []
    for key, title, names, note in records(data):
        fields = [key.casefold(), title.casefold(), names.casefold(), note.casefold()]
        if key.casefold() == needle:
            score = 0
        elif fields[1].split(' · ')[0] == needle:
            score = 1
        elif re.fullmatch(r'#\d+', needle):
            continue
        else:
            score = next((i + 2 for i, field in enumerate(fields) if needle in field), None)
        if score is not None:
            hits.append((score, key, title, note))
    return sorted(hits, key=lambda hit: (hit[0], hit[1].startswith('#')))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('query', help='Literal ID, #citation, ASN, operator, equipment or phrase')
    parser.add_argument('--limit', type=int, default=5)
    parser.add_argument('--detail', action='store_true', help='Show supporting text and scope')
    args = parser.parse_args()
    if not args.query.strip() or args.limit < 1:
        parser.error('Supply a search term and a positive limit.')
    hits = lookup(json.loads(EXPORT.read_bytes()), args.query.strip())
    for _, key, title, note in hits[:args.limit]:
        print(key, '·', title if args.detail else textwrap.shorten(title, width=100, placeholder='…'))
        if args.detail:
            print(textwrap.indent(note, '  '))
    if not hits:
        print('No matching records.')
    elif len(hits) > args.limit:
        print(f'{len(hits) - args.limit} additional matches. Increase --limit to inspect them.')


if __name__ == '__main__':
    main()
