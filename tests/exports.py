"""Compare all exports from the browser, observatory, evidence and recorded suites."""
import sys
import base64
import csv
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

root = Path(__file__).resolve().parents[1]
release = '--release' in sys.argv
output = root / 'output' / ('verification-2026-12-20/exports' if release else 'playwright')
drawing = root if release else output
doc = (root / 'Internet-Atlas.html').read_text()
data = json.loads(doc.split('<script id="data" type="application/json">')[1].split('</script>')[0])
export = json.loads((output / 'Atlas-data.json').read_text())
for key in set(data) - {'lab', 'files', 'metroZip', 'metroFiles'}:
    assert data[key] == export[key], key
assert data['ris'] == json.loads((output / 'AS5617-RIS-20261219-0800.json').read_text())
assert len(data['lib']) == len(set(r['url'] for r in data['lib']))
used = {i for n in list(data['nodes'].values()) + data['edges'] + data['topics'] for i in n['r']}
used |= set(data['bom']['refs']) | set(data['observationRefs'].values()) | set(data['methodRefs'].values())
assert used == set(range(len(data['lib'])))
assert data['observations'] == json.loads((output / 'Atlas-observations.json').read_text())
assert data['experiment'] == json.loads((output / 'Atlas-metro-results.json').read_text())
metro = drawing / 'Internet-Atlas-Metro.zip'
assert metro.read_bytes() == base64.b64decode(data['metroZip']) == (root / metro.name).read_bytes()
for path in ('projected-load.csv', 'acceptance.md'):
    folder = root / 'src/metro_lab/operations' if release and path=='acceptance.md' else output
    assert (folder / path).read_bytes() == data['metroFiles']['operations/'+path].encode()
with zipfile.ZipFile(metro) as archive:
    assert archive.testzip() is None
    import hashlib
    prefix='Internet-Atlas-Metro/'
    manifest=archive.read(prefix+'SHA256SUMS').decode().splitlines()
    checks=dict(reversed(row.split('  ',1)) for row in manifest)
    assert {prefix+k for k in checks}|{prefix+'SHA256SUMS'} == set(archive.namelist())
    for name,digest in checks.items():
        raw=archive.read(prefix+name)
        assert hashlib.sha256(raw).hexdigest()==digest
        if name!='README.md':assert raw==(root/'src'/name).read_bytes()
    for path,text in data['metroFiles'].items():
        assert archive.read(prefix+'metro_lab/'+path)==text.encode()
svg = ET.parse(drawing / 'Internet-Atlas.svg').getroot()
assert svg.get('viewBox') == f"0 0 {data['w']} {data['h']}"
assert {n.get('data-node') for n in svg.iter() if n.get('data-node')} == set(data['nodes'])
assert {int(n.get('data-ew')) for n in svg.iter() if n.get('data-ew')} == set(range(len(data['edges'])))
assert {el.get('data-link-id') for el in svg.iter() if el.get('data-link-id')} == {e['id'] for e in data['edges']}
assert {int(el.get('data-label')) for el in svg.iter() if el.get('data-label')} == set(range(len(data['edges'])))
assert all(not el.get('href') or el.get('href').startswith('#') for el in svg.iter())
bundle = output / 'Internet-Atlas-Lab.zip'
assert bundle.read_bytes() == base64.b64decode(data['lab'])
with zipfile.ZipFile(bundle) as z:
    assert z.testzip() is None
    assert len(z.infolist()) == len(data['files'])
    for item in z.infolist():
        k = Path(item.filename).name
        assert z.read(item) == data['files'][k].encode() == (root / 'src' / 'lab' / k).read_bytes()
for name, count in [('elements',len(data['nodes'])), ('links',len(data['edges'])), ('sources',len(data['lib'])),
                    ('journeys',sum(len(p['links'])for p in data['paths'])),
                    ('AS-neighbours',sum(len(a['neighbours'])for a in data['observations']['networks'].values())),
                    ('UDP-traces',sum(len(h.get('result',[]))for t in data['observations']['traces']for h in t['hops'])),
                    ('prefixes',sum(len(r['origins'])for r in data['observations']['routes'])),
                    ('metro-results',100), ('parts',len(data['bom']['rows'])), ('ports',14), ('physical-continuity',52)]:
    with (output / ('Atlas-' + name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        header, *rows = csv.reader(f)
    assert len(rows) == count and all(len(r) == len(header) for r in rows), name
    if name == 'physical-continuity':
        assert all(r[3] == 'Yes' for r in rows)
        assert len({tuple(r[:3]) for r in rows}) == 52
    if name == 'ports':
        assert [r[:4] for r in rows] == data['bom']['wires']
        assert len({ip for r in rows for ip in r[4:]}) == 28
    if name=='elements':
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
    if name=='sources':
        for i,(row,ref) in enumerate(zip(rows,data['lib'])):
            assert row[:5]==[str(i+1),ref['org'],ref['title'],ref['url'],ref['note']]
            assert row[6]==str(ref['check']['status']) and row[-1]==ref['check']['sha256']
    if name=='journeys':
        for row in rows:
            path=data['paths'][int(row[0])-1]
            j=int(row[2])-1
            assert row[-2:]==path.get('steps',path['p'])[j:j+2]
        assert [row[5]for row in rows]==[x for p in data['paths']for x in p['linkIds']]
print('SVG, four JSON exports, eleven CSV tables, two ZIPs and two individual kit files match the atlas.')
