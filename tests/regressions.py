"""Scope, source and routing regressions independent of the content digests."""
from collections import Counter, defaultdict
from ipaddress import ip_address, ip_network
from pathlib import Path
from statistics import median
import csv
import json
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import connections
H=(ROOT/'Internet-Atlas.html').read_text(encoding='utf-8')
D=json.loads(H.split('<script id="data" type="application/json">')[1].split('</script>')[0])
N,E,P,L=D['nodes'],D['edges'],D['paths'],D['lib']
K={e['id']:e for e in E}
O=D['observations']
MAIN={v['prefix']:v for v in O['routes'] if v['at']==O['time']}

class Graph(unittest.TestCase):
    def test_inventory(self):
        old=json.loads((ROOT/'tests/original-ids.json').read_text())
        self.assertEqual(len(old),444)
        all_ids={m['id']for n in N.values()for m in n.get('members',[n])}
        self.assertFalse(set(old)-all_ids)
        self.assertEqual(len(all_ids),572)
        self.assertEqual(len(K),len(E))
        self.assertEqual(len({(v['x'],v['y'])for v in N.values()}),len(N))
        self.assertEqual((len(N),len(E),len(P),len(D['sections'])),(499,674,122,18))

    def test_functional_regions_and_models(self):
        names={s['key']:s['title'] for s in D['sections']}
        self.assertEqual(len(set(names.values())),len(names))
        self.assertIn('IP core',names['orange'])
        self.assertIn('BGP',names['records'])
        for key in ('records_fleet','records_northstar','records_edge'):
            self.assertEqual(N[key]['g'],'orange')
        for key in ('o_ris','records_rov','records_tp'):
            self.assertEqual(N[key]['g'],'records')
        self.assertEqual({m['id']for m in N['fiber_katowice']['members']},{'fiber_katowice','records_optics'})
        self.assertEqual(N['fiber_katowice']['g'],'fiber')
        self.assertIn('o_prefix',{m['id']for m in N['records_tp']['members']})
        fleet=N['records_fleet']
        self.assertEqual(fleet['t'],'IP/MPLS core routers')
        self.assertEqual(len(fleet['r']),5)
        for sku in ('MX2020','MX2010','MX10003','MX960'):
            self.assertIn(sku,fleet['model'])
            self.assertNotIn('records_'+sku.lower(),N)
            self.assertTrue(any(sku in L[i]['title'] for i in fleet['r']))
        for node in N.values():
            self.assertNotRegex(node['t']+' '+node['u'],r'(?i)\b(?:MX[0-9]{3,}|PTX10001|Catalyst 9|QFX5120|FortiGate 100F)')
            self.assertNotIn('HTTP 404',node['d'])
            if node.get('scope')=='Documented product capability':
                self.assertTrue(node.get('model'))
        self.assertIn('FreeRADIUS',N['o_aaa']['model'])
        self.assertIn('Kea',N['o_dhcp']['model'])

    def test_explicit_links(self):
        self.assertIn('hq.vpn',P[7]['linkIds'])
        self.assertNotIn('hq.internet',P[7]['linkIds'])
        self.assertEqual({K[k]['k']for k in ('hq.vpn','hq.internet','hq.fibre')},{'data','private','physical'})
        self.assertEqual([K[k]['k']for k in P[12]['linkIds']],['control']*4)
        self.assertEqual(P[12]['p'],['records_hetz','records_arl','o_arl','o_rrb','o_pe'])
        self.assertEqual(K['update.hetzner.arelion']['e'],'observed')
        self.assertEqual(K['update.arelion.orange']['e'],'example')
        for p in P[10:12]:
            self.assertIn('records_edge',p['p'])
            self.assertNotIn('o_local',p['p'])
        self.assertEqual({e['k'] for e in E if e['t'] in ('HTTP · UDS','SQL · UDS')},{'local'})

    def test_every_step(self):
        for p in P:
            self.assertEqual(len(p['p']),len(p['links'])+1)
            self.assertEqual([E[i]['id']for i in p['links']],p['linkIds'])
            for a,b,i in zip(p['p'],p['p'][1:],p['links']):
                e=E[i]
                self.assertTrue((e['a'],e['b'])==(a,b) or e['both'] and (e['a'],e['b'])==(b,a),(a,b,e['id']))
            for phase in p.get('phases',[]):
                self.assertTrue(0<=phase[0]<len(p['links']) and phase[1] and phase[2])

    def test_reject_ambiguity_reverse_and_drift(self):
        def link(t):return ['a','b','control','standard',t,'description',[1]]
        edges,pairs=connections.build([link('one'),link('two')],{'a','b'},list)
        for stops,opts in [(['a','b'],{}),(['b','a'],{0:'one'}),(['a','b'],{1:'two'}),
                          (['a','b'],dict(via={0:'one'},phases=[(1,'late','no such leg')]))]:
            self.assertRaises(ValueError,connections.walk,'s','test',stops,'d',opts,edges,pairs)
        self.assertRaises(ValueError,connections.build,[link('one'),link('one')],{'a','b'},list)

    def test_walks(self):
        p=next(p for p in P if p['t'].startswith('FTTH · sign-in'))
        self.assertEqual((len(p['p']),len(p['phases'])),(90,22))
        self.assertEqual(p['p'][0],'access_ont')
        self.assertEqual(p['p'][-1],'web_render')
        for k in ('o_aaa','o_dhcp','web_root','web_auth','web_h2','o_peer','o_mix','ix_lan','hosting_sql'):
            self.assertIn(k,p['p'])
        self.assertNotIn('ix_rs1',p['p'])
        self.assertNotIn('ix_rs2',p['p'])
        self.assertTrue(any(v['p'][-2:]==['mob_homeupf','mob_homedn']for v in P))
        self.assertEqual({(v['k'],v['t']) for v in E if {v['a'],v['b']}=={'mob_enb','mob_engnb'}},
                         {('control','X2-C'),('data','X2-U')})

    def test_coverage_boundaries(self):
        neighbours=defaultdict(set)
        for e in E:
            neighbours[e['a']].add(e['b'])
            neighbours[e['b']].add(e['a'])
        unseen=set(N)
        groups=[]
        while unseen:
            group=set()
            stack=[min(unseen)]
            while stack:
                k=stack.pop()
                if k in group:continue
                group.add(k)
                stack.extend(neighbours[k]-group)
            groups.append(group)
            unseen-=group
        main=next(g for g in groups if 'o_waw' in g)
        self.assertTrue({'access_dsl','access_vcmts','access_wave','mob_vogla','hosting_sql'}<=main)
        self.assertFalse({'metro_a','lab_reg'}&main)
        print('Components ignoring direction and plane',sorted(map(len,groups),reverse=True))

    def test_citations_and_limits(self):
        self.assertEqual(len(L),len({x['url']for x in L}))
        self.assertTrue(all(x['url'].startswith('https://') and x['note'] and 'check'in x for x in L))
        for item in [*N.values(),*E]:
            self.assertTrue(item['r'] and all(0<=i<len(L)for i in item['r']))
            self.assertIn(item['e'],{'fact','standard','observed','example'})
            if 'basisEvidence'in item:
                self.assertTrue(item['basis']and item['basisRefs']and set(item['basisRefs'])<=set(item['r']))
            if 'headers'in item:self.assertTrue(len(item['headers'])==4 and all(item['headers']))
        self.assertEqual(N['o_waw']['e'],'example')
        self.assertEqual(N['o_waw']['basisEvidence'],'fact')
        self.assertTrue(all(n['e']=='example'for k,n in N.items() if k in ('metro_a','metro_b','metro_x','metro_y','metro_c','metro_d')))
        self.assertNotIn('primary MIX2',N['ix_fr']['d'])
        self.assertIn('planned',N['o_rov']['d'])
        self.assertEqual(L[94]['check']['status'],404)
        self.assertEqual(sum('headers'in v for edge in E for v in edge.get('cases',[edge])),310)

class Measured(unittest.TestCase):
    def test_collector_rows(self):
        for key,q in O['queries'].items():self.assertEqual(L[D['observationRefs'][key]]['url'],q['url'])
        rows=[O['records'][i]for i in MAIN['83.0.0.0/11']['records']]
        raw=sorted([[r['source_id'],r['path'],r['community']]for r in D['ris']['bgp_state']])
        self.assertEqual(rows,raw)
        self.assertEqual(len({r[0].split('-')[0] for r in rows}),23)
        self.assertEqual(len({tuple(r[1]) for r in rows}),258)
        preceding=Counter(next(a for a in reversed(r[1])if a!=5617)for r in rows)
        self.assertEqual(preceding,{5511:208,1299:119,49544:2})
        paths=[O['records'][i][1] for i in MAIN['194.9.223.0/24']['records']]
        self.assertEqual(len(paths),329)
        self.assertTrue(all(p[-2:]==[5617,12743]for p in paths))
        self.assertEqual(sum(len(s['records'])for s in O['routes']),39552)

    def test_neighbours_and_origins(self):
        peers=O['networks']['5617']['neighbours']
        self.assertEqual((len(peers),len({v['asn']for v in peers})),(314,313))
        self.assertEqual([v['type']for v in peers if v['asn']==49544],['uncertain'])
        prefixes={v['prefix']for n in O['networks'].values()for v in n['announced']}
        self.assertEqual(len(prefixes),98)
        results=Counter()
        for p,row in MAIN.items():
            n=ip_network(p)
            vrps=O['covering'].get(p,[])
            for v in vrps:self.assertTrue(n.subnet_of(ip_network(v['prefix'])))
            for asn in row['origins']:
                result='NotFound' if not vrps else 'Valid' if any(asn and asn==v['asn'] and n.prefixlen<=v['maxLength']for v in vrps) else 'Invalid'
                self.assertEqual(row['validation'][str(asn)],result)
                results[result]+=1
                if p in prefixes:self.assertEqual(result,'Valid')
        self.assertEqual(results,{'Valid':112,'NotFound':3})
        self.assertEqual(len({v['ta']for v in O['archives']}),5)

    def test_trace_attempts(self):
        attempts=0
        reached=0
        for t in O['traces']:
            replies=[r for h in t['hops'] for r in h.get('result',[])]
            attempts+=len(replies)
            for r in replies:
                if r.get('from') and r['from']!='non-public':self.assertTrue(ip_address(r['from']).is_global)
            times=[r['rtt']for r in replies if r.get('from')==t['dst']and 'rtt'in r]
            if times:reached+=1
            self.assertEqual(t['rtt'],round(median(times),4) if times else None)
        self.assertEqual((len(O['traces']),attempts,reached),(75,1656,32))

    def test_field_plan_has_no_measurements(self):
        folder=ROOT/'src/metro_lab/operations'
        def rows(n):
            with (folder/n).open(newline='')as f:return list(csv.DictReader(f))
        actual=rows('field-results.csv')
        self.assertEqual(len(actual),75)
        self.assertTrue(all(r['Verdict']=='UNTESTED' for r in actual))
        rates=rows('streams.csv')
        self.assertEqual(len(rates),24)
        for r in rates:
            size=int(r['Ethernet bytes incl FCS'])
            self.assertAlmostEqual(float(r['Frames per second'])*8*(size+20)/1e9,15,places=7)
            self.assertEqual(int(r['UDP data bytes']),size-66)
        model=rows('projected-load.csv')
        self.assertEqual(len(model),700)
        self.assertEqual(max(int(r['Model Gb/s'])for r in model),60)
        self.assertEqual(len({(r['Captured state'],r['Wire'],r['From'],r['To'])for r in model}),700)

if __name__=='__main__':unittest.main(verbosity=2)
