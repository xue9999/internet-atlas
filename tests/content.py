"""Freeze the audited edition. See regressions.py for independent scope checks.

The original topic, IPv4 package and AS5617 snapshot digests are retained.
The expansion adds independently checked graph and evidence fields.
"""
import base64
import hashlib
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import re
import unittest
import zipfile


HTML = Path(__file__).resolve().parents[1] / "Internet-Atlas.html"
BASELINE = {
    "paths": "176170394aadeb888b44ddb95577db56172cafa67b34b1fa52a4604c6e8f322c",
    "topics": "e5bd4d1516570f22404e7b5c95a0ccc240376ee19acc67e30f7b01fd82ad21cf",
    "lib": "b9c195b2b319bd95f0550992638a29b9ded137532e116187006ba9d8a70c5cbc",
    "gloss": "f566040d5560ec8289788fc14bf981cda7e838508eafa6119ee52f542f27fd97",
    "ris": "b94f21edde122fae6491770e54914bc40cc8c903f33c97935f546b5b63c315e4",
    "bom": "93e6c77bd580a93ff77eb83be0d65ce5f4e0511ebbe9546a281d6009cfbb1e34",
    "files": "158f135d19d28301579ef4b2c0e5740dbd4cf175f431872c895de3111b1d1bfa",
    "sections": "3e4514d536be0013b57b7c5700632a5b48c669cf14d719b2de243f20e1e7dfac",
    "nodes": "1cd3137299e151744299b6275f25e4eb51bea6bfcee69ec4574ed0575d1986c7",
    "edges": "f23fc9779db93c5d1b00069682081a124d10b71e098b19db790a5d7eb438ed36",
    "observations": "e816cc5f997fed347504b2937f251c0187e8bd928a74a7abaa28347b4c188c0c",
    "observationRefs": "a566892a3505399910aa1d3010efd046af8af61c607d6ed06305df4dcbb0f74b",
    "methodRefs": "4cbee8ebeaad57649b7a86cbdb9af7931ea3c363b712d4e416bf26e33dbdc2d3",
    "experiment": "c2bf602230ae165f10bbf2535d52b98ea14c6c7ac28b1e6775765519dde98b2d",
    "metroFiles": "e993f2bb4b68aa3567e8083b2f1586620f9916b84820da7af20c8c38bd8030c8",
    "claims": "e708f2f5f0ffc20a225046202c2e1980f7f142871df70260624e022b90f336ca",
    "groups": "b847573b183982cc947bf9c8d3492c051a14109ea472903383b47b58d2880a8a",
    "stories": "3be1db06e68db5b1678b0e2a941b5ad7827c63c054bcc52eff4eb55c90941a4c"
}


def signatures(data):
    """Pin region names, grouping, descriptions and model details independently of layout."""
    def fields(item, keys):
        return [item[k] for k in keys.split()]

    values = {k: data[k] for k in ("paths", "topics", "lib", "gloss", "ris", "bom", "files")}
    values["sections"] = {
        s["key"]: [s["title"], s["subtitle"], [(b[4],b[5]) for b in s["regions"]]]
        for s in data["sections"]
    }
    values["nodes"] = {
        key: fields(node, "id t u e d r g") + [node["region"], node.get("model")]
        for key, node in data["nodes"].items()
    }
    values["edges"] = [fields(edge, "a b k e t d r") for edge in data["edges"]]
    for field in ('observations','observationRefs','methodRefs','experiment','metroFiles'):
        values[field]=data[field]
    values['claims']=[{key:item.get(key) for key in ('id','both','scope','headers','basis','basisRefs','basisEvidence','capture')}
                      for item in list(data['nodes'].values())+data['edges']]
    values['groups'] = {
        'elements': [[key,v.get('members'),v.get('internal'),v.get('alias')] for key,v in data['nodes'].items()],
        'links': [[v.get('cases'),v.get('ends')] for v in data['edges']]
    }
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

    def test_downloadable_lab(self):
        # Compression settings and timestamps may vary. Each payload must be exact.
        files = self.data["files"]
        raw = base64.b64decode(self.data["lab"], validate=True)
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            prefix = "Internet-Atlas-Lab/"
            self.assertCountEqual(archive.namelist(), [prefix + name for name in files])
            for name, content in files.items():
                with self.subTest(file=name):
                    self.assertEqual(archive.read(prefix + name), content.encode())

    def test_self_contained_assets(self):
        self.assertEqual(self.doc.dependencies, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
