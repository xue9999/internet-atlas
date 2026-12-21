"""Check all exported files against the standalone Atlas."""
import sys
import csv
import json
import xml.etree.ElementTree as ET

from atlas_data import ROOT as root, EXPORTS, runtime_data

release = '--release' in sys.argv
output = EXPORTS if release else root / 'output/playwright'
drawing = root if release else output
data = runtime_data()
export = json.loads((output / 'Atlas-data.json').read_text())
assert export.keys() == data.keys() | {'citationIndex'}
for key in data:
    assert data[key] == export[key], key
assert len(data['lib']) == len(set(r['url'] for r in data['lib']))
for obj in [*data['nodes'].values(), *data['edges']]:
    for row in [obj, *obj.get('members', []), *obj.get('internal', []), *obj.get('cases', [])]:
        assert row['r'] and all(0 <= i < len(data['lib']) for i in row['r'] + row.get('basisRefs', [])), row['id']
svg = ET.parse(drawing / 'Internet-Atlas.svg').getroot()
assert svg.get('viewBox') == f"0 0 {data['w']} {data['h']}"
assert {n.get('data-node') for n in svg.iter() if n.get('data-node')} == set(data['nodes'])
assert {int(n.get('data-ew')) for n in svg.iter() if n.get('data-ew')} == set(range(len(data['edges'])))
assert {el.get('data-link-id') for el in svg.iter() if el.get('data-link-id')} == {e['id'] for e in data['edges']}
assert {int(el.get('data-label')) for el in svg.iter() if el.get('data-label')} == set(range(len(data['edges'])))
assert all(not el.get('href') or el.get('href').startswith('#') for el in svg.iter())
for name, count in [('elements',len(data['nodes'])), ('links',len(data['edges']))]:
    with (output / ('Atlas-' + name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        header, *rows = csv.reader(f)
    assert len(rows) == count and all(len(r) == len(header) for r in rows), name
    if name=='elements':
        assert {row[0] for row in rows} == set(data['nodes'])
        assert header[-1]=='Model or implementation'
        for row in rows:
            node=data['nodes'][row[0]]
            assert row[3:5]==[node['t'],node['u']]
            assert row[-1]==node.get('model','')
            assert row[-4].split()==[m['id'] for m in node.get('members',[])]
            for m in node.get('members',[]):
                assert m['id'] in row[-3] and m['d'] in row[-3] and m.get('model','') in row[-3]
            for e in node.get('internal',[]):assert e['id'] in row[-2]
    if name=='links':
        for row,edge in zip(rows,data['edges']):
            assert row[7]==edge['id'] and row[8]==('both' if edge['both'] else 'forward')
            assert row[11:15]==edge.get('headers',['']*4)
            assert row[-2].split()==edge.get('ends',[])
            for e in edge.get('cases',[]):assert e['id'] in row[-1] and e['d'] in row[-1]
print('SVG, map JSON and two CSV tables match the Atlas.')
