"""Check the dated DNS and RIS evidence linked from Packet Stories, offline."""
from collections import Counter
from ipaddress import ip_address, ip_network
import json
from pathlib import Path
import sys
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from check_sources import paths, receipt

OUTPUT = ROOT / 'src/measurements/story-routes.json'
DNS = 'https://dns.google/resolve?'
RIS = 'https://stat.ripe.net/data/bgp-state/data.json?'


def extract(urls, cache):
    samples = {}
    for url in sorted(urls):
        check = receipt(cache, url)
        if not check['ok']:
            raise ValueError(url)
        body = json.loads(paths(cache, url)[0].read_bytes())
        row = dict(retrieved=check['at'], sha256=check['sha256'])
        if url.startswith(DNS):
            row['answers'] = [r['data'] for r in body['Answer'] if r['type'] in (1, 28)]
        else:
            query = parse_qs(urlsplit(url).query)
            data = body['data']
            if data['timestamp'] != query['timestamp'][0]:
                raise ValueError(url)
            routes = [r['path'] for r in data['bgp_state'] if r['target_prefix']==query['resource'][0]]
            row['origins'] = dict(Counter(str(p[-1]) for p in routes))
            # These two examples cite exact final pairs. Preserve prepends.
            if query['resource'][0] in ('103.168.172.0/24', '2a03:2880:f32e::/48'):
                row['lastTwo'] = dict(Counter(' '.join(map(str,p[-2:])) for p in routes))
        samples[url] = row
    return samples


def validate(samples, stories):
    # Link the sampled endpoint to a separately observed prefix origin.
    # This can support network identity, never an end-to-end forwarding decision.
    origins, answers = {}, {}
    for url, row in samples.items():
        query = parse_qs(urlsplit(url).query)
        if url.startswith(DNS):
            answers[query['name'][0]] = [ip_address(a) for a in row['answers']]
        else:
            prefix = ip_network(query['resource'][0])
            origins[prefix] = row['origins']
            if 'lastTwo' in row and sum(row['lastTwo'].values()) != sum(row['origins'].values()):
                raise ValueError(f'Incomplete AS pair counts for {prefix}')
    endpoints = {
        'g.whatsapp.net': ('whatsapp-5g', 'service'),
        'smtp.gmail.com': ('send-email', 'send'),
        'in1-smtp.messagingengine.com': ('send-email', 'mx'),
        'imap.fastmail.com': ('send-email', 'imap'),
        'stun.cloudflare.com': ('webrtc-audio', 'stun'),
    }
    for host, (story, actor) in endpoints.items():
        asn = str(stories[story]['asns'][actor])
        if not any(a in prefix and asn in owners for a in answers[host] for prefix,owners in origins.items()):
            raise ValueError(f'{story} · no sampled origin AS{asn} for {host}')
    dns = stories['dns-referrals']['asns']
    for key, ip in [('rec','194.204.159.1'),('root','193.0.14.129'),('tld','192.102.225.53'),('auth','195.187.244.8')]:
        if not any(ip_address(ip) in prefix and str(dns[key]) in owners for prefix,owners in origins.items()):
            raise ValueError('Check DNS server origin for ' + key)


def main():
    html = (ROOT / 'Internet-Atlas.html').read_text(encoding='utf-8')
    stories = json.loads(html.split('<script id="data" type="application/json">')[1].split('</script>')[0])['stories']
    urls = {u for s in stories for _,u in s['sources'] if u.startswith((DNS,RIS))}
    saved = json.loads(OUTPUT.read_bytes())
    if urls != saved.keys():
        raise ValueError('Update the story evidence for ' + str(urls ^ saved.keys()))
    validate(saved, {s['id']:s for s in stories})
    if '--cache' in sys.argv and saved != extract(urls, ROOT / 'output/reproduction/story-sources'):
        raise ValueError('Story route evidence differs from cached replies')
    print(len(saved), 'DNS answers and RIS snapshots linked from Packet Stories.')


if __name__ == '__main__':
    main()
