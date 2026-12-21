"""Verify packet stories in the released HTML without relying on authoring inputs."""
import copy
import json
from pathlib import Path
import re
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from trace_checks import validate


class PacketStories(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = (ROOT / 'Internet-Atlas.html').read_text(encoding='utf-8')
        data = json.loads(source.split('<script id="data" type="application/json">')[1]
                          .split('</script>')[0])
        cls.stories = data['stories']
        cls.nodes = data['nodes']
        cls.edges = data['edges']

    def check(self, stories):
        return validate(stories, self.nodes, self.edges)

    def packets(self, story):
        return next(s['packets'] for s in self.stories if s['id'] == story)

    def test_mobile_protection_and_return_path(self):
        for key in ('whatsapp-5g', '5g-registration'):
            for packet in self.packets(key):
                for a, b, link, ip, transport, body, trailer, _ in packet['hops']:
                    if (a, b) == ('ue', 'du') and 'DRB' in link or 'F1-U TEID' in transport:
                        self.assertNotRegex(' '.join((ip, transport, body, trailer)),
                                            r'2001:db8:|10\.45\.1\.2|TCP \d|ICMP Echo')
                    if 'N3 TEID' in transport:
                        self.assertRegex(body, r'IPv[46] · ')
        packets = self.packets('whatsapp-5g')
        outgoing, reply = [p['hops'] for p in packets[:2]]
        self.assertNotEqual([h[:2] for h in outgoing], [h[1::-1] for h in reversed(reply)])
        self.assertIn('Noise ciphertext', outgoing[-1][5])
        self.assertIn('0 B', reply[0][4])
        self.assertEqual('peer', packets[6]['hops'][0][0])
        self.assertEqual('ue', packets[8]['hops'][-1][1])

    def test_whatsapp_network_boundaries(self):
        story = next(s for s in self.stories if s['id'] == 'whatsapp-5g')
        for key, atlas_id in dict(edge='o_mobile', isp='o_bng', border='o_arl',
                                  transit='transit_arl', meta='net_meta',
                                  alt='net_return', service='net_chat').items():
            self.assertEqual(story['nodes'][key][1], atlas_id)
        paths = {
            ('ue', 'service'): 'ue du up anchor n6 edge border transit meta service',
            ('service', 'ue'): 'service alt transit border edge n6 anchor up du ue',
            ('service', 'peer'): 'service meta transit border isp home peer',
            ('peer', 'service'): 'peer home isp border transit meta service',
        }
        for packet in story['packets']:
            hops = packet['hops']
            with self.subTest(packet=packet['name']):
                endpoints = hops[0][0], hops[-1][1]
                self.assertEqual([hops[0][0], *[h[1] for h in hops]], paths[endpoints].split())
                # The N6 switch relays a frame without spending an IP hop.
                # Include the inner packet on N3 but skip opaque radio data.
                frames = [h for h in hops if h[3].startswith('IPv6') or 'N3 TEID' in h[4]]
                limits = []
                addresses = set()
                for a, b, _, ip, transport, payload, *_ in frames:
                    inner = payload if 'N3 TEID' in transport else ip
                    addresses.add(inner.split(' · HL ')[0])
                    limit = int(re.search(r'HL (\d+)', inner)[1])
                    expected = limits[-1] - (a != 'n6') if limits else 64
                    self.assertEqual(limit, expected, (a, b))
                    limits.append(limit)
                self.assertEqual(len(addresses), 1)
                self.assertEqual(limits[-1], 59)
                # The same bytes must survive both AS handoffs.
                core = [h for h in hops if 'transit' in h[:2]]
                self.assertEqual(len(core), 2)
                self.assertEqual(core[0][4:6], core[1][4:6])
                self.assertNotEqual(core[0][2], core[1][2])

    def test_broker_and_chat_streams(self):
        # TCP acknowledgements are cumulative per client connection, even
        # when the service generates a new message for a different client.
        for key, server in (('whatsapp-5g', 'service'), ('lte-smart-plug', 'broker')):
            streams = {}
            for p in self.packets(key):
                hops = p['hops']
                a, b = hops[0][0], hops[-1][1]
                self.assertIn(server, (a, b))
                headers = {tuple(map(int, m.groups())) for h in hops
                           if (m := re.search(r'seq (\d+) · ack (\d+) · (\d+) B', h[4]))}
                self.assertEqual(len(headers), 1)
                seq, ack, size = headers.pop()
                self.assertEqual(streams.get((a, b), seq), seq)
                self.assertEqual(streams.get((b, a), ack), ack)
                streams[a, b], streams[b, a] = seq + size, ack
            self.assertEqual(len(streams), 4)

    def test_tunnel_and_translation_boundaries(self):
        for i, p in enumerate(self.packets('office-vpn')[6:]):
            hops = p['hops']
            outside = hops[1:] if i % 2 else hops[:-1]
            inside = hops[0] if i % 2 else hops[-1]
            self.assertIn('10.90.0.23', inside[3])
            self.assertIn('DNS' if i < 2 else 'NTP', inside[5])
            self.assertTrue(any('61001' in h[4] for h in outside))
            for h in outside:
                self.assertIn('ESP', h[4])
                self.assertIn('Ciphertext', h[5])
                self.assertNotRegex(' '.join(h[3:7]), r'time\.corp|10\.90\.|10\.40\.')
        for p in self.packets('lte-smart-plug'):
            hops = p['hops']
            client_side, broker_side = (hops[0], hops[-1]) if hops[-1][1] == 'broker' else (hops[-1], hops[0])
            ports = ('51432', '44001') if 'phone' in client_side[:2] else ('49620', '61020')
            self.assertIn(ports[0], client_side[4])
            self.assertIn(ports[1], broker_side[4])

    def test_iptv_is_multicast_until_the_box(self):
        packets = self.packets('lg-iptv')
        join, data, display, leave, query = [p['hops'] for p in packets[3:]]
        for control in (join, leave, query):
            self.assertIn('IGMPv3', control[0][4])
            self.assertIn('239.42.0.7', control[0][5])
        for i, hop in enumerate(data):
            self.assertIn('239.42.0.7', hop[3])
            self.assertIn('TTL 15' if i else 'TTL 16', hop[3])
            self.assertIn('RTP v2', hop[4])
        self.assertEqual(data[-1][1], display[0][0])
        self.assertIn('HDMI', display[0][2])
        for p in self.packets('lg-hls'):
            for h in p['hops'][:-1]:
                self.assertNotIn('playlist', h[5].lower())

    def reject(self, first, reason):
        with self.assertRaisesRegex(ValueError, reason):
            self.check([first, *self.stories[1:]])

    def test_published_stories(self):
        counts = self.check(self.stories)
        print('Packet stories', counts)
        packets = [packet for story in self.stories for packet in story['packets']]
        self.assertEqual(len(packets), counts['packets'])
        self.assertEqual(sum(len(p['hops']) for p in packets), counts['hops'])
        self.assertEqual(sum(p['links'].count(-1) for p in packets), counts['illustrative'])
        self.assertGreater(counts['mapped'], 0)
        # A story must exercise real communication in both directions. An
        # application reply need not use the same path or the same protocol.
        for story in self.stories:
            with self.subTest(story=story['id']):
                starts = {p['hops'][0][0] for p in story['packets']}
                ends = {p['hops'][-1][1] for p in story['packets']}
                self.assertTrue(starts & ends, 'No packet recipient ever sends a packet')
                self.assertGreater(len(starts), 1, 'No second packet source')

    def test_required_examples_and_unique_stories(self):
        with self.assertRaisesRegex(ValueError, 'at least 20'):
            self.check(self.stories[:19])
        with self.assertRaisesRegex(ValueError, 'duplicate story ID'):
            self.check(self.stories + [self.stories[0]])
        with self.assertRaisesRegex(ValueError, 'duplicate packet sequence'):
            self.check(self.stories + [dict(self.stories[0], id='renamed-copy')])
        without_app = re.sub('WhatsApp', 'chatapp', json.dumps(self.stories), flags=re.I)
        with self.assertRaisesRegex(ValueError, 'missing .*WhatsApp'):
            self.check(json.loads(without_app))

    def test_parallel_service_choices(self):
        # A geometric match alone cannot distinguish the two VLANs on an
        # enterprise trunk, or a radio data bearer from the signalling bearer.
        for story in self.stories:
            for packet in story['packets']:
                for hop, index in zip(packet['hops'], packet['links']):
                    pair = {story['nodes'][k][1] for k in hop[:2]}
                    wire = self.edges[index] if index >= 0 else {}
                    context = (story['id'], packet['name'], hop[:2])
                    vlan = re.search(r'\bVLAN (110|210)\b', hop[2])
                    if pair == {'access_ce', 'o_pe'} and vlan:
                        expected = 'hq.vpn' if vlan[1] == '210' else 'hq.internet'
                        self.assertEqual(wire.get('id'), expected, context)
                    if pair in ({'mob_nr', 'mob_du'}, {'mob_lte', 'mob_enb'}):
                        if 'DRB' in hop[2]:
                            self.assertEqual(wire.get('k'), 'data', context)
                        elif re.search(r'SRB|PRACH|random access response', hop[2], re.I):
                            self.assertEqual(wire.get('k'), 'control', context)
                    if pair == {'access_ont', 'o_bng'} and 'IA_PD' in hop[5]:
                        self.assertEqual(wire.get('id'), 'fixed.pd', context)
                    if pair == {'access_ont', 'access_home'} and re.search(
                            r'(?:Neighbor|Neighbour|Router) (?:Solicitation|Advertisement)', hop[4]):
                        self.assertEqual(wire.get('id'), 'fixed.lan', context)

    def test_story_fields_and_sources(self):
        for key in ('title', 'intro', 'assumptions', 'outcome', 'category'):
            with self.subTest(key=key):
                self.reject(dict(self.stories[0], **{key: ' '}), key)
        self.reject(dict(self.stories[0], sources=[]), 'sources')
        for url in ('javascript:void(0)', 'https:///paper', 'https://reader@test.org/doc',
                    'https://bad host.org/doc', 'https://test.org:99999/doc'):
            with self.subTest(url=url):
                self.reject(dict(self.stories[0], sources=[('Paper', url)]), 'URL')
        for key in ('phase', 'name', 'story'):
            with self.subTest(key=key):
                sample = copy.deepcopy(self.stories[0])
                del sample['packets'][0][key]
                self.reject(sample, key)

    def test_actor_and_hop_fields(self):
        sample = copy.deepcopy(self.stories[0])
        first = sample['packets'][0]['hops'][0]
        actor = sample['nodes'][first[0]]
        old, actor[1] = actor[1], 'removed_role'
        self.reject(sample, 'unknown Atlas role')
        actor[1] = old
        for i in range(len(first)):
            with self.subTest(field=i):
                old, first[i] = first[i], '  '
                self.reject(sample, 'nonblank')
                first[i] = old
        first[1] = 'undefined_recipient'
        self.reject(sample, 'unknown actor')
        first.pop()
        self.reject(sample, '8 entries')

    def test_hop_order_and_indices(self):
        sample = copy.deepcopy(self.stories[0])
        packet = sample['packets'][0]
        first = packet['hops'][0]
        packet.update(hops=[first, first], links=[-1, -1])
        self.reject(sample, 'expected sender')
        packet['hops'].pop()
        self.reject(sample, 'links')
        for index in (-2, len(self.edges), False, 0.0, '0'):
            with self.subTest(index=index):
                packet['links'] = [index]
                self.reject(sample, 'invalid wire')

    def test_wrong_map_connection(self):
        sample = copy.deepcopy(self.stories[0])
        packet = sample['packets'][0]
        a, b = packet['hops'][0][:2]
        roles = {sample['nodes'][k][1] for k in (a, b)}
        packet['links'][0] = next(i for i, e in enumerate(self.edges)
                                  if e['k'] == 'data' and {e['a'], e['b']} != roles)
        self.reject(sample, 'does not connect')
        # Matching the endpoints of a payment or dependency does not make
        # that relationship a packet transfer.
        for plane in ('business', 'admin'):
            i = next(i for i, e in enumerate(self.edges) if e['k'] == plane)
            sample['nodes'][a][1] = self.edges[i]['a']
            sample['nodes'][b][1] = self.edges[i]['b']
            packet['links'][0] = i
            self.reject(sample, 'non-packet wire')


if __name__ == '__main__':
    unittest.main(verbosity=2)
