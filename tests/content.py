"""Pin the reviewed map, references and stories. See regressions.py for scope checks."""
import hashlib
from html.parser import HTMLParser
import json
import re
import unittest

from atlas_data import HTML, RUNTIME_FIELDS


BASELINE = {
    "lib": "00dd6f7ae496f7deabde748d30487765aeda9e56410f6e1d1c0cbd07cf1fe00c",
    "gloss": "f566040d5560ec8289788fc14bf981cda7e838508eafa6119ee52f542f27fd97",
    "sections": "e5720b5bb036c5947b4b7c6a04e397d91bae88850bd18575d3d5cc35a7cc60ee",
    "nodes": "016209d9517d7a8df19bfebc8054afefcda772e9dd247476c812e580eed9dde9",
    "edges": "ee6a3318de2785bb57eefa6412401b08cd55083d3b2cf6033386a825415b6eeb",
    "claims": "c6fe9eb96af8bfa3ab2158f64ba4d62cde1c7ad31d5a037e610790f4d62a365e",
    "groups": "b3b3cf91c3aa9400beb644504b93503cf050dd8b8a44d43b6a8d2b6b6062a57a",
    "systems": "a10047acb6e7a31c400ab4bf421f5994ef48f7ba053ba74a31ee64142f2c59db",
    "stories": "95f5c3232969575e440d23db8f287be40d0d99607c67228fd977ca4b430e0e1c"
}


def signatures(data):
    """Pin region names, grouping, descriptions and model details independently of layout."""
    def fields(item, keys):
        return [item[k] for k in keys.split()]

    values = {k: data[k] for k in ("lib", "gloss")}
    values["sections"] = {
        s["key"]: [s["title"], s["subtitle"], [(b[4],b[5]) for b in s["regions"]]]
        for s in data["sections"]
    }
    values["nodes"] = {
        key: fields(node, "id t u e d r g") + [node["region"], node.get("model")]
        for key, node in data["nodes"].items()
    }
    values["edges"] = [fields(edge, "a b k e t d r") for edge in data["edges"]]
    values['claims']=[{key:item.get(key) for key in ('id','both','scope','headers','basis','basisRefs','basisEvidence','capture')}
                      for item in list(data['nodes'].values())+data['edges']]
    values['groups'] = {
        'elements': [[key,v.get('members'),v.get('internal'),v.get('alias')] for key,v in data['nodes'].items()],
        'links': [[v.get('cases'),v.get('ends')] for v in data['edges']]
    }
    values['systems'] = data['systems']
    values['stories'] = data['stories']
    for key, value in values.items():
        raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        yield key, hashlib.sha256(raw.encode()).hexdigest()


class Document(HTMLParser):
    """Check declared assets and common runtime loaders, leaving citations navigable."""

    def __init__(self):
        super().__init__()
        self.payloads, self.dependencies = [], []
        self.block = None

    def resource(self, value):
        if not value.strip().lower().startswith(("#", "data:", "blob:")):
            self.dependencies.append(value[:100])

    def css(self, value):
        if re.search(r"@import\b", value, re.I):
            self.dependencies.append("CSS @import")
        for url in re.findall(r"""url\(\s*['"]?([^)'"]+)""", value, re.I):
            self.resource(url)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag in ("script", "style"):
            self.block = "data" if tag == "script" and attributes.get("id") == "data" else tag
        for key, value in attrs:
            if key in ("src", "poster", "srcset") or (key == "data" and tag == "object"):
                self.resource(value or "")
            if key in ("href", "xlink:href") and tag != "a":
                self.resource(value or "")
            if key == "style" or (value and "url(" in value.lower()):
                self.css(value or "")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.block = None

    def handle_data(self, text):
        if self.block == "data":
            self.payloads.append(json.loads(text))
        elif self.block == "style":
            self.css(text)
        elif self.block == "script":
            self.dependencies.extend(re.findall(
                r"\b(?:fetch|XMLHttpRequest|Worker|WebSocket|EventSource|import)\s*\("
                r"|^\s*import\s+.*?['\"]", text, re.M
            ))


class Content(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = Document()
        cls.doc.feed(HTML.read_text(encoding="utf-8"))
        cls.doc.close()
        cls.data, = cls.doc.payloads

    def test_engineering_data(self):
        for key, digest in signatures(self.data):
            with self.subTest(dataset=key):
                self.assertEqual(digest, BASELINE[key], f"{key} differs from the audited edition")

    def test_current_payload(self):
        self.assertEqual(self.data.keys(), RUNTIME_FIELDS)

    def test_self_contained_assets(self):
        self.assertEqual(self.doc.dependencies, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
