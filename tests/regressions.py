"""Check published network roles, packet paths and their supporting observations."""
from collections import Counter, defaultdict
from ipaddress import ip_address, ip_network
from itertools import groupby
from statistics import median
import json
import sys
import unittest

from atlas_data import ROOT, runtime_data

sys.path.insert(0,str(ROOT/'src'))
import connections
D=runtime_data()
N,E,L=D['nodes'],D['edges'],D['lib']
K={e['id']:e for e in E}
STORIES={s['id']:s for s in D['stories']}
O=json.loads((ROOT/'src/observations.json').read_text(encoding='utf-8'))
MAIN={v['prefix']:v for v in O['routes'] if v['at']==O['time']}


def stops(story,packet):
    actors=story['nodes']
    hops=packet['hops']
    return [actors[hops[0][0]][1]]+[actors[h[1]][1] for h in hops]


def sources(key):
    return {L[i]['url'] for i in N[key]['r']}


class Graph(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual(len(STORIES),len(D['stories']))
        self.assertEqual(len(K),len(E))
        self.assertEqual(len({(v['x'],v['y'])for v in N.values()}),len(N))
        sections={s['key'] for s in D['sections']}
        self.assertEqual(sections,{n['g'] for n in N.values()})
        self.assertEqual((len(N),len(E),len(STORIES),len(sections)),(505,682,20,18))

    def test_public_network_areas(self):
        boxes={(s['key'],b[4]) for s in D['sections'] for b in s['regions'] if b[5]=='as'}
        for key,asn,operator in [
                ('o_arl',5617,'Orange'),('transit_arl',1299,'Arelion'),
                ('net_meta',32934,'Meta'),('net_return',32934,'Meta'),('net_chat',32934,'Meta'),
                ('ix_meta',32934,'Meta'),('ix_ms',8075,'Microsoft'),('ix_ovh',16276,'OVH'),
                ('ix_ggl',15169,'Google'),('ix_nflx',2906,'Netflix'),('ix_aws',16509,'Amazon'),
                ('ix_cf',13335,'Cloudflare'),('net_apple',714,'Apple')]:
            with self.subTest(role=key):
                node=N[key]
                self.assertIn((node['g'],node['region']),boxes)
                self.assertRegex(node['region'],rf'\bAS{asn}\b')
                self.assertIn(operator,node['region'])
        # A TPIX membership is independent of the transit route to WhatsApp.
        for key in ('ix_meta','ix_ms','ix_ovh'):
            self.assertNotIn('members',N[key])
            self.assertEqual(N[key]['e'],'fact')
            self.assertIn('https://hurt-orange.pl/tpix/uczestnicy-tpix/',sources(key))
            self.assertEqual([(v['k'],v['e']) for v in E if v['a']=='ix_mx' and v['b']==key],
                             [('data','fact')])
        self.assertEqual([v['k'] for v in E if {v['a'],v['b']}=={'ix_meta','net_meta'}],['admin'])

    def test_service_routes_and_evidence(self):
        chat=STORIES['whatsapp-5g']
        outbound=chat['packets'][0]
        self.assertEqual(stops(chat,outbound)[-4:],['o_arl','transit_arl','net_meta','net_chat'])
        self.assertIn('net_return',stops(chat,chat['packets'][1]))
        for packet in chat['packets']:
            route=stops(chat,packet)
            self.assertNotIn('ix_meta',route)
            self.assertTrue(all(E[i]['k']=='data' for i in packet['links'] if i!=-1),packet['name'])
            for a,b,i in zip(route,route[1:],packet['links']):
                if {a,b} & {'transit_arl','net_chat'}:
                    self.assertGreaterEqual(i,0,(a,b,packet['name']))
        self.assertIn('infer',chat['assumptions'].lower())
        for a,b in [('ix_lan','ix_mx'),('ix_mx','ix_ms'),('hosting_linx','net_apple')]:
            self.assertEqual([(v['k'],v['e']) for v in E if (v['a'],v['b'])==(a,b)],[('data','fact')])
        for key in ('net_meta','net_chat','net_return'):
            self.assertEqual(N[key]['e'],'example')
        for edge in E:
            if edge['k']=='data' and {edge['a'],edge['b']} & {'net_meta','net_chat','net_return'}:
                self.assertEqual(edge['e'],'example',edge['id'])
        self.assertEqual(N['net_apple']['e'],'fact')
        self.assertIn('https://www.peeringdb.com/asn/714',sources('net_apple'))
        refs=sources('net_meta')
        self.assertIn('https://www.peeringdb.com/asn/32934',refs)
        self.assertIn('https://dns.google/resolve?name=g.whatsapp.net&type=AAAA',refs)
        self.assertIn('https://stat.ripe.net/data/bgp-state/data.json?resource=2a03:2880:f32e::/48&timestamp=2026-12-19T08:00:00',refs)
        self.assertIn(O['queries'][MAIN['2a01:1000::/21']['key']]['url'],refs)
        for key in ('net_meta','net_chat','net_return','net_apple'):
            self.assertTrue(all(L[i]['check']['ok'] for i in N[key]['r']),key)

    def test_story_routing_domains(self):
        catalog={s['asn']:s for s in D['systems']}
        self.assertEqual(len(catalog),len(D['systems']))
        self.assertTrue({32934,15169,8075,714,16509,2906,13335,5617,1299}<=catalog.keys())
        for asn,system in catalog.items():
            self.assertEqual(N[system['focus']]['region'].split()[0],f'AS{asn}')
        for story in STORIES.values():
            labels=story.get('asns',{})
            self.assertTrue(labels.keys()<=story['nodes'].keys(),story['id'])
            extra={r['asn']:r['name'] for r in story['routing']['extra']}
            self.assertEqual(extra.keys(),set(labels.values()) - catalog.keys(),story['id'])
            self.assertTrue(story['routing']['note'])
            for asn in labels.values():
                self.assertEqual(64496 <= asn <= 65534, story['routing']['kind']=='lab',story['id'])
            self.assertTrue(labels.keys().isdisjoint(story.get('fabric',[])),story['id'])
        chat=STORIES['whatsapp-5g']
        self.assertEqual(chat['asns']['service'],32934)
        for packet in chat['packets']:
            hops=packet['hops']
            roles=[hops[0][0]]+[hop[1] for hop in hops]
            sequence=[key for key,_ in groupby(chat['asns'][k] for k in roles if k in chat['asns'])]
            expected=[5617,1299,32934]
            self.assertEqual(sequence,expected[::-1] if roles[0]=='service' else expected,packet['name'])
        # TPIX switches frames, and the on-net Netflix cache is inside the ISP.
        self.assertEqual(set(STORIES['fibre-https']['fabric']),{'lan','port'})
        self.assertEqual(STORIES['lg-hls']['asns']['cdn'],5617)

    def test_network_scope_and_direction(self):
        def paths(key):
            story=STORIES[key]
            owner=story.get('asns',{})
            for p in story['packets']:
                route=[p['hops'][0][0]]+[hop[1] for hop in p['hops']]
                # Unassigned endpoints do not bridge unknown transit.
                asns=[owner.get(k) for k in route if k not in story.get('fabric',[])]
                yield tuple(n for n,_ in groupby(asns) if n)

        expected={
            'whatsapp-5g': {(5617,1299,32934)},
            'fibre-https': {(5617,29535,13335),(13335,24940)},
            'quic-cache': {(5617,29535,13335)},
            'ds-lite-game': {(5617,16276)},
            'lte-smart-plug': {(5617,16509),(13110,16509)},
            'dns-referrals': {(5617,25152),(5617,211655),(5617,8308)},
            'webrtc-audio': {(5617,13335),(13110,13335),(5617,24940),(13110,24940),(5617,13110)},
            'peering-failover': {(65010,65020,65040),(65010,65020,65030,65040),(65010,65020)},
            'ipv6-path-mtu': {(64499,64500,64502)},
        }
        for key,pairs in expected.items():
            directions={p for p in paths(key) if len(p)>1}
            self.assertEqual(directions,pairs|{p[::-1] for p in pairs},key)
        self.assertEqual({p for p in paths('send-email') if len(p)>1},{
            (5617,15169),(15169,5617),(15169,13335,151847),(151847,15169),
            (13110,13335,151847),(151847,13110)})
        for key in ('office-dhcp','wifi-printer','5g-registration','lg-iptv','private-upload'):
            self.assertFalse(any(paths(key)),key)
        for key in ('fibre-prefix','office-vpn','branch-mpls','lg-hls','udp-traceroute'):
            self.assertEqual({p for p in paths(key) if p},{(5617,)},key)
        self.assertEqual(set(STORIES),set(expected)|{'send-email','office-dhcp','wifi-printer',
            '5g-registration','lg-iptv','private-upload','fibre-prefix','office-vpn','branch-mpls',
            'lg-hls','udp-traceroute'})

    def test_mail_transit_and_media(self):
        for p in STORIES['send-email']['packets']:
            hops=p['hops']
            origin,destination=hops[0][0],hops[-1][1]
            ingress=(origin,destination) in {('mta','mx'),('reader','imap')}
            self.assertEqual(any(h[1]=='shield' for h in hops),ingress)
            if ingress:
                self.assertEqual(hops[1][0],'shield')
                self.assertEqual(hops[0][4:6],hops[1][4:6])
        for p in STORIES['webrtc-audio']['packets']:
            roles=[p['hops'][0][0]]+[h[1] for h in p['hops']]
            if {roles[0],roles[-1]}=={'a','b'}:
                self.assertEqual(set(roles),{'a','b','gw'})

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
        self.assertEqual({key:K[key]['k'] for key in ('hq.vpn','hq.internet','hq.fibre')},
                         {'hq.vpn':'private','hq.internet':'data','hq.fibre':'physical'})
        for story,link in [('branch-mpls','hq.vpn'),('office-vpn','hq.internet')]:
            legs={E[i]['id'] for p in STORIES[story]['packets'] for i in p['links'] if i!=-1}
            self.assertEqual({k for k in legs if k.startswith('hq.')},{link})
        updates=['records_hetz','records_arl','o_arl','o_rrb','o_pe']
        for a,b in zip(updates,updates[1:]):
            self.assertEqual([w['both'] for w in E if (w['a'],w['b'],w['k'])==(a,b,'control')],[False])
        self.assertEqual(K['update.hetzner.arelion']['e'],'observed')
        self.assertEqual(K['update.arelion.orange']['e'],'example')
        self.assertEqual({e['k'] for e in E if e['t'] in ('HTTP · UDS','SQL · UDS')},{'local'})

    def test_packet_paths(self):
        paths={}
        for story in STORIES.values():
            paths[story['id']]=set()
            for packet in story['packets']:
                route=stops(story,packet)
                paths[story['id']].update(route)
                self.assertEqual(len(route),len(packet['links'])+1)
                for a,b,i in zip(route,route[1:],packet['links']):
                    # Some steps abstract several links or use a story-only endpoint.
                    if i==-1:continue
                    self.assertIn(i,range(len(E)))
                    self.assertEqual({E[i]['a'],E[i]['b']},{a,b},packet['name'])
                    self.assertNotIn(E[i]['k'],{'admin','business'})
        fibre=paths['fibre-https']
        self.assertTrue({'access_ont','o_peer','o_mix','ix_lan','ix_cf','hosting_nginx'}<=fibre)
        self.assertFalse({'ix_rs1','ix_rs2'}&fibre)
        self.assertIn('o_dhcp',paths['fibre-prefix'])
        self.assertEqual({'dns_stub','dns_orange','dns_kroot','dns_pl','dns_kirdan'}, paths['dns-referrals'])
        self.assertTrue({'records_edge','hosting_oca'} <= paths['lg-hls'])
        self.assertNotIn('o_local',paths['lg-hls'])
        self.assertTrue(any((v['a'],v['b'],v['k'])==('mob_homeupf','mob_homedn','data') for v in E))
        self.assertEqual({(v['k'],v['t']) for v in E if {v['a'],v['b']}=={'mob_enb','mob_engnb'}},
                         {('control','X2-C'),('data','X2-U')})

    def test_link_validation(self):
        def link(t):return ['a','b','control','standard',t,'description',[1]]
        edges=connections.build([link('one'),link('two')],{'a','b'},list)
        self.assertEqual([(e['id'],e['both']) for e in edges],
                         [('a.b.control.one',False),('a.b.control.two',False)])
        self.assertRaises(ValueError,connections.build,[link('one'),link('one')],{'a','b'},list)
        for index,value in [(1,'missing'),(1,'a'),(2,'unknown'),(3,'unknown'),(6,[])]:
            invalid=link('invalid')
            invalid[index]=value
            self.assertRaises(ValueError,connections.build,[invalid],{'a','b'},list)

    def test_peering_failover(self):
        story=STORIES['peering-failover']
        paths=[]
        control=[]
        for packet in story['packets']:
            wires=[E[i] for i in packet['links'] if i!=-1]
            self.assertEqual(len(wires),len(packet['hops']))
            if wires[0]['k']=='control':
                control.extend(w['id'] for w in wires)
            else:
                self.assertTrue(all(w['k']=='data' for w in wires))
                paths.append(stops(story,packet))
        self.assertEqual(control,['v4.bgp.reg.west']*2)
        direct=['lab_pc','lab_reg','lab_west','lab_ix','lab_host','lab_srv']
        transit=['lab_pc','lab_reg','lab_west','lab_east','lab_up','lab_host','lab_srv']
        guest=json.loads((ROOT/'src/measurements/guest.json').read_text(encoding='utf-8'))
        states=guest['ipv4']['states']
        self.assertEqual(len(states),3)
        for path,state in zip((direct,transit,direct),states):
            self.assertIn(path,paths)
            # The exchange is a bridge. East and west share a routing domain.
            regions=(N[k]['region'] for k in path[2:-1] if k!='lab_ix')
            self.assertEqual([name.split()[0][2:] for name,_ in groupby(regions)],state['path'])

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
        self.assertEqual(len(groups),4)
        for section in ('build','lab','econ'):
            self.assertIn({k for k,n in N.items() if n['g']==section},groups)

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
        self.assertTrue({q['url'] for q in O['queries'].values()}<={r['url'] for r in L})
        for route in O['routes']:
            self.assertEqual(sorted({O['records'][i][1][-1] for i in route['records']}),route['origins'])
        snapshot=MAIN['83.0.0.0/11']
        self.assertIn(O['queries'][snapshot['key']]['url'],sources('o_ris'))
        rows=[O['records'][i] for i in snapshot['records']]
        self.assertEqual(len({r[0].split('-')[0] for r in rows}),23)
        self.assertEqual(len({tuple(r[1]) for r in rows}),258)
        preceding=Counter(next(a for a in reversed(r[1])if a!=5617)for r in rows)
        self.assertEqual(preceding,{5511:208,1299:119,49544:2})
        self.assertIn(f"{len(rows)} BGP paths",N['o_ris']['model'])
        self.assertIn(f"Arelion in {preceding[1299]}",N['o_ris']['d'])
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

    def test_published_trace(self):
        trace,=[t for t in O['traces'] if t['probe']==7698 and t['dst']=='193.0.14.129']
        self.assertIn(O['queries'][trace['key']]['url'],sources('probes_k6'))
        self.assertIn(f"hop {trace['hops'][-1]['hop']}",N['probes_k6']['u'])
        self.assertIn(f"median {trace['rtt']} ms",N['probes_k6']['model'])

if __name__=='__main__':unittest.main(verbosity=2)
