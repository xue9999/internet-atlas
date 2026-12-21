"""Offline cross-check of the atlas's six-router IPv6 design.

Run anywhere with Python 3.9+: python3 tests/metro.py
No packets are sent. The outage checks establish graph reachability only.
"""

from collections import Counter, defaultdict
from ipaddress import IPv6Interface, IPv6Network
from itertools import product
import json
from pathlib import Path
import re
import runpy
import unittest


SRC = Path(__file__).resolve().parents[1] / "src"
ROUTERS = "ABCDXY"
HOSTS = "ABCD"
ASN = dict(zip(ROUTERS, [64499, 64499, 64502, 64502, 64500, 64501]))


def node(site):
    return "metro_" + site.lower()


def host(site):
    return "metro_host" + site.lower()


class Metro(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        bom = json.loads((SRC / "bom.json").read_text(encoding="utf-8"))
        build = json.loads((SRC / "data/build.json").read_text(encoding="utf-8"))
        cls.text = {n[0]: n[7] for n in build["nodes"]}
        cls.parts = {name: (qty, spare, notes) for name, qty, spare, notes in bom["rows"]}
        cls.nic = re.search(r"MCX\d+A-\w+", build["sources"]["build_nic"][3])[0]
        cls.wires = bom["wires"]
        # Execute the same drawing builder as the packager, even when the test
        # and the atlas module have the same basename.
        runpy.run_path(str(SRC / "metro.py"))["add_metro"](build, bom)
        cls.boxes = [b for b in build["boxes"] if b[5] == "as"]
        cls.nodes = {n[0]: n for n in build["nodes"] if n[0].startswith("metro_")}
        cls.edges = [e for e in build["edges"] if e[2] == "physical"]
        cls.routes = [r[1].split() for r in build["routes"] if r[1].startswith("metro_")]

    def test_patch_schedule_and_parts(self):
        plan = self.text["build_paths"]
        spans = re.findall(r"([1-9a])\s+([ABCDXY][0-3]) ↔ ([ABCDXY][0-3])", plan)
        self.assertCountEqual([k for k, _, _ in spans], list("123456789a"))
        local = re.findall(r"[ABCD]3", plan)
        self.assertCountEqual(local, [s + "3" for s in HOSTS])
        expected = [(k, a, b, "100GBASE-LR4 · duplex SMF") for k, a, b in spans]
        expected += [("Host " + a[0], a, "Linux " + a[0], "100G QSFP28 DAC") for a in local]
        self.assertCountEqual([tuple(w) for w in self.wires], expected)
        sockets = [v for _, a, b in spans for v in (a, b)] + local
        self.assertCountEqual(sockets, [s + p for s, p in product(ROUTERS, "0123")])
        counts = {"Juniper MX204": (6, 1), "Router AC supplies": (12, 2),
                  "Duplex fibre spans": (10, 0), "100GBASE-LR4 optics": (20, 2),
                  "100G direct attach": (4, 1), "Linux workload hosts": (4, 0),
                  "ConnectX-5 EN": (4, 1)}
        for part, pair in counts.items():
            self.assertEqual(self.parts[part][:2], tuple(map(str, pair)), part)
        self.assertIn(self.nic, self.parts["ConnectX-5 EN"][2])
        self.assertIn(self.nic, self.text["build_kit"])

    def test_boundaries_and_loopbacks(self):
        origins = dict(re.findall(r"AS(\d+) to (2001:db8:\w+::/48)", self.text["build_alloc"]))
        self.assertEqual(set(map(int, origins)), set(ASN.values()))
        self.assertEqual(len(set(origins.values())), 4)
        self.assertEqual(len(self.boxes), 4)
        for i, site in enumerate(ROUTERS, start=101):
            n = self.nodes[node(site)]
            prefix = IPv6Network(origins[str(ASN[site])])
            addr = IPv6Interface(n[4])
            self.assertEqual(addr.network.prefixlen, 128)
            self.assertEqual(addr.ip, prefix.network_address + (2 if site in "BD" else 1))
            self.assertIn("Router ID 192.0.2." + str(i), n[7])
            self.assertIn("Loopback " + str(addr), n[7])
            self.assertIn("AS" + str(ASN[site]), n[7])
            role = "Access" if site in "AB" else "Hosting" if site in "CD" else "Transit"
            self.assertEqual(n[3], f"{role} router {site}")
            self.assertIn("MX204", n[9])
            for endpoint in [n] + ([self.nodes[host(site)]] if site in HOSTS else []):
                x, y = endpoint[1:3]
                boundaries = [int(re.search(r"AS(\d+)", title)[1])
                              for bx, by, w, h, title, _ in self.boxes
                              if bx <= x < bx + w and by <= y < by + h]
                self.assertEqual(boundaries, [ASN[site]], endpoint[0])

    def test_rendered_wires_and_ipv6(self):
        actual = {e[4]: e for e in self.edges}
        self.assertEqual(len(actual), len(self.edges))
        self.assertEqual(len(actual), 14)
        networks, ports = [], defaultdict(list)
        protocols = Counter()
        ip = self.text["build_ip"]
        self.assertIn("2001:db8:ff:h::2/127", ip)
        for k, a, b, medium in self.wires:
            site = a[0]
            is_host = k.startswith("Host ")
            e = actual["DAC " + a if is_host else a + "–" + b]
            self.assertEqual(e[:2], [node(site), host(site) if is_host else node(b[0])])
            self.assertIn(a + " ↔ " + b, e[5])
            self.assertIn(medium, e[5])
            addresses = [IPv6Interface(s) for s in re.findall(r"2001:db8:[\da-f:]+/\d+", e[5])]
            self.assertEqual(len(addresses), 2)
            left, right = addresses
            self.assertEqual(left.network, right.network)
            self.assertFalse(any(net.overlaps(left.network) for net in networks))
            networks.append(left.network)
            ports[site].append((a, b, str(left)))
            if is_host:
                lan = f"2001:db8:{'10' if site in 'AB' else '40'}:{site.lower()}::"
                self.assertIn(lan, ip)
                self.assertEqual(left, IPv6Interface(lan + "1/64"))
                self.assertEqual(right, IPv6Interface(lan + "10/64"))
                h = self.nodes[host(site)]
                self.assertEqual(h[4], str(right))
                self.assertIn(str(left.ip) + " as the gateway", h[7])
                self.assertIn(self.nic, h[7])
                if site in "CD":
                    self.assertIn(str(right.ip), self.text["build_dns"])
                    for suffix in ("53", "54", "55"):
                        self.assertIn(lan + suffix, h[7])
                protocols["host"] += 1
            else:
                self.assertEqual(left.network, IPv6Network(f"2001:db8:ff:{k}::2/127"))
                self.assertEqual((left.ip, right.ip), tuple(left.network.hosts()))
                ports[b[0]].append((b, a, str(right)))
                if ASN[site] == ASN[b[0]]:
                    self.assertIn("IS-IS level 2 with metric " + "10", e[5])
                    protocols["IS-IS"] += 1
                else:
                    self.assertIn(f"eBGP between AS{ASN[site]} and AS{ASN[b[0]]}", e[5])
                    protocols["eBGP"] += 1
        self.assertEqual(protocols, {"IS-IS": 4, "eBGP": 6, "host": 4})
        for site in ROUTERS:
            drawn = re.findall(r"^([ABCDXY]\d) ⇄ (.+?)\s+·\s+(\S+)$",
                               self.nodes[node(site)][7], re.MULTILINE)
            self.assertCountEqual(drawn, ports[site], site)
            self.assertEqual(len(drawn), 4)

    def test_single_fault_matrix(self):
        # Keep distinct parallel fibres as distinct failure targets. Only paths
        # access -> carrier(s) -> hosting may deliver the simulated traffic.
        roles = {node(s): r for s, r in zip(ROUTERS, [0, 0, 2, 2, 1, 1])}
        roles.update({host(s): roles[node(s)] for s in HOSTS})
        spans = [e[4] for e in self.edges if not e[4].startswith("DAC")]
        nominal = [host("A"), node("A"), node("X"), node("C"), host("C")]
        backup = [host("A"), *map(node, "ABYDC"), host("C")]
        self.assertIn(nominal, self.routes)
        self.assertIn(backup, self.routes)
        checks = 0
        for outage in [None, *spans, node("X"), node("Y")]:
            graph = defaultdict(set)
            for a, b, _, _, label, *_ in self.edges:
                if outage in (label, a, b):
                    continue
                for u, v in ((a, b), (b, a)):
                    if roles[u] <= roles[v]:
                        graph[u].add(v)
            if outage in (None, node("X")):
                path = nominal if outage is None else backup
                for u, v in zip(path, path[1:]):
                    self.assertIn(v, graph[u], (outage, u, v))
            for source, dest in product("AB", "CD"):
                pending, seen = [host(source)], set()
                while pending:
                    current = pending.pop()
                    if current not in seen:
                        seen.add(current)
                        pending.extend(graph[current] - seen)
                self.assertIn(host(dest), seen, (source, dest, outage))
                checks += 1
        self.assertEqual(checks, 52)


if __name__ == "__main__":
    unittest.main(verbosity=2)
