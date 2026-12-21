"""Offline checks for packet stories, before packaging and after JSON export.

The source checks cover the shape of the links. Source relevance, availability
and the protocol meaning of each example are reviewed separately by the authors.
"""
import re
from urllib.parse import urlsplit


_REQUIRED = {
    'WhatsApp on a 5G iPhone': (r'whatsapp', r'iphone', r'5g'),
    'Office Wi-Fi VPN': (r'office', r'wi\W*fi', r'vpn'),
    'Home IoT over LTE': (r'lte', r'home', r'iot|smart|sensor|thermostat|lamp|plug'),
    'LG IPTV': (r'lg', r'iptv'),
}
_HOP_FIELDS = ('sender', 'receiver', 'link layer', 'network layer', 'transport',
               'payload', 'integrity', 'narration')


def _require(condition, where, reason):
    if not condition:
        raise ValueError(f'{where} · {reason}')


def _text(value, where):
    _require(isinstance(value, str) and value.strip(), where, 'expected nonblank text')


def _fields(record, keys, where):
    _require(isinstance(record, dict), where, 'expected an object')
    for key in keys:
        _text(record.get(key), f'{where} · {key}')


def _array(value, where, size=None):
    # Authoring uses tuples for rows and JSON turns them into lists.
    _require(isinstance(value, (tuple, list)) and value, where, 'expected a nonempty array')
    if size is not None:
        _require(len(value) == size, where, f'expected {size} entries, got {len(value)}')


def _reference(row, where):
    _array(row, where, 2)
    title, url = row
    _text(title, where + ' title')
    _text(url, where + ' URL')
    try:
        parts = urlsplit(url)
        host = parts.hostname or ''
        valid = (parts.scheme in ('http', 'https') and parts.username is None
                 and '.' in host and parts.port != 0
                 and all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]*[a-z0-9])?', label)
                         for label in host.split('.'))
                 and not re.search(r'[\s\x00-\x1f\\<>"]|%(?![\da-fA-F]{2})', url))
    except ValueError:
        valid = False
    _require(valid, where, f'invalid reference URL {url!r}')
    return url


def _actors(actors, nodes, where):
    _require(isinstance(actors, dict) and actors, where, 'missing actors')
    for key, row in actors.items():
        label = f'{where} · actor {key}'
        _text(key, label)
        _require(re.fullmatch(r'[a-z0-9_]+', key), label, 'invalid actor key')
        _array(row, label, 2)
        _text(row[0], label)
        _require(isinstance(row[1], str) and (row[1] == '' or row[1] in nodes),
                 label, f'unknown Atlas role {row[1]!r}')


def _packet(packet, actors, edges, where):
    _fields(packet, ('phase', 'name', 'story'), where)
    hops, links = packet.get('hops'), packet.get('links')
    _array(hops, where + ' · hops')
    _array(links, where + ' · links', len(hops))
    previous = None
    for number, (hop, index) in enumerate(zip(hops, links), 1):
        site = f'{where} · hop {number}'
        _array(hop, site, len(_HOP_FIELDS))
        for field, value in zip(_HOP_FIELDS, hop):
            _text(value, f'{site} · {field}')
        a, b = hop[:2]
        _require(a in actors and b in actors, site, f'unknown actor in {a} → {b}')
        _require(a != b, site, 'sender and receiver coincide')
        _require(previous is None or a == previous, site, f'expected sender {previous}, got {a}')
        previous = b
        # bool is an int subclass, but true and false are not wire indices.
        _require(type(index) is int and -1 <= index < len(edges), site, f'invalid wire {index!r}')
        if index == -1:
            continue
        edge = edges[index]
        _require(edge['k'] not in ('admin', 'business'), site, f'non-packet wire {index}')
        # The hop specifies direction. The same geometry can carry the reply.
        ends = actors[a][1], actors[b][1]
        _require((edge['a'], edge['b']) in (ends, ends[::-1]), site,
                 f'wire {index} does not connect {a} to {b}')


def validate(stories, nodes, edges):
    """Validate published role IDs and one link selection per directed hop."""
    _array(stories, 'stories')
    _require(len(stories) >= 20, 'stories', 'at least 20 scenarios required')
    identifiers, sequences, references, covered = set(), set(), set(), set()
    packets = hops = mapped = 0
    for i, story in enumerate(stories, 1):
        _fields(story, ('id', 'title', 'category', 'intro', 'assumptions', 'outcome'), f'story {i}')
        key = story['id']
        _require(re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9._-]*', key), key, 'invalid ID')
        _require(key not in identifiers, key, 'duplicate story ID')
        identifiers.add(key)
        actors = story.get('nodes')
        _actors(actors, nodes, key)
        _array(story.get('sources'), key + ' · sources')
        for number, row in enumerate(story['sources'], 1):
            references.add(_reference(row, f'{key} · source {number}'))
        _array(story.get('packets'), key + ' · packets')
        words = [story[k] for k in ('title', 'intro', 'assumptions', 'outcome')]
        words.extend(label for label, _ in actors.values())
        sequence = []
        for j, packet in enumerate(story['packets'], 1):
            _packet(packet, actors, edges, f'{key} · packet {j}')
            packets += 1
            hops += len(packet['hops'])
            mapped += sum(index >= 0 for index in packet['links'])
            words.extend(packet[k] for k in ('name', 'story', 'phase'))
            sequence.append(tuple(map(tuple, packet['hops'])))
        # A renamed copy of the exact same traffic is not a new scenario.
        signature = tuple(sequence)
        _require(signature not in sequences, key, 'duplicate packet sequence')
        sequences.add(signature)
        text = ' '.join(words).casefold()
        for name, terms in _REQUIRED.items():
            if all(re.search(r'\b(?:' + term + r')\b', text) for term in terms):
                covered.add(name)
    missing = _REQUIRED.keys() - covered
    _require(not missing, 'stories', 'missing ' + ', '.join(sorted(missing)))
    return dict(stories=len(stories), packets=packets, hops=hops, mapped=mapped,
                illustrative=hops-mapped, sources=len(references))
