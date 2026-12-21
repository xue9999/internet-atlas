# Internet Atlas • isolated IPv4 reference build

Reproduce the difference between direct peering and paid transit. Four synthetic autonomous systems, five FRRouting routers, a layer 2 exchange and two hosts run in eight Linux network namespaces. No Orange credentials, real customer prefixes, external DNS queries or production routes are involved.

## Prepare a disposable guest

Use a fresh Debian 12 Bookworm VM with a local console, two virtual CPUs, 2 GiB RAM and the standard Debian kernel. In the guest install the following from the Debian distribution. The test guest used Linux 6.1, FRRouting 8.4.4, Python 3.11, iproute2 6.1, dnsmasq 2.90 and traceroute 2.1.2.

    apt-get install --no-install-recommends python3 frr iproute2 iputils-ping traceroute dnsmasq-base

Copy the extracted lab into the VM. Power down, detach ALL network adapters and start the VM again. From the guest console, change to the directory containing lab.py. The guest should have only lo. Use root inside this guest for the namespace operation.

    ip -brief link
    python3 -I lab.py check
    python3 -I lab.py run

The first Python command compares the manifest against its generated router configurations. The second runs the lab end to end and removes it. No Docker daemon or external downloads are needed at run time. The ordinary FRR service need not participate. For an optional pause after reconvergence use the following command and press Enter to clean up.

    python3 -I lab.py run --hold

In a second console during that pause, try these read-only commands.

    ip -n atlas-west route show
    ip -n atlas-ix link show master fabric
    ip netns exec atlas-pc python3 -I client.py
    ip netns exec atlas-reg vtysh --vty_socket /run/atlas-*/reg -d bgpd -c 'show bgp ipv4 unicast'

## Read the wiring

| Left | Address | Right | Address | Protocol |
|---|---|---|---|---|
| pc lan | 192.0.2.10/24 | reg lan | 192.0.2.1/24 | Customer default gateway |
| reg w | 198.51.100.1/30 | west r | 198.51.100.2/30 | eBGP AS65010 and AS65020 |
| west e | 198.51.100.5/30 | east w | 198.51.100.6/30 | iBGP within AS65020 |
| east u | 198.51.100.9/30 | up e | 198.51.100.10/30 | eBGP AS65020 and AS65030 |
| up h | 198.51.100.13/30 | host u | 198.51.100.14/30 | eBGP AS65030 and AS65040 |
| host lan | 203.0.113.1/24 | srv lan | 203.0.113.10/24 | Service subnet |
| west ixp | 198.51.100.17/30 | ix w | Unnumbered | Ethernet |
| host ixp | 198.51.100.18/30 | ix h | Unnumbered | Ethernet |

The final two veth pairs meet on the unnumbered fabric bridge. West and host establish bilateral eBGP across it. Routers have no default routes. Only pc and srv use defaults to their local gateways. FRR zebra installs routes in each Linux namespace, bgpd exchanges IPv4 NLRI over TCP port 179. Configuration files are copied to a temporary directory for the daemons. No changes are made to /etc/frr.

Reg originates 192.0.2.0/24 and host originates 203.0.113.0/24. Every BGP session has exact import and export filters. Only the client prefix travels right and only the service prefix travels left. The iBGP peers set next-hop-self. Both national routers share one ASN. Neither interface prefixes nor router IDs are exported. The example uses a three-second connection retry, two-second keepalive and six-second hold time. These are accelerated lab settings.

## Read the result

1. With direct peering up, reg selects AS_PATH 65020 65040. Trace shows reg, west, host, srv. The bridge never decrements the IP TTL.
2. With the west exchange port down, reg selects 65020 65030 65040. Trace shows reg, west, east, up, host, srv. Two routers inside AS65020 still contribute just one entry here.
3. Restoring the exchange port restores the shorter path. Existing TCP sessions need not survive a cut. Each phase initiates a fresh request.

The runner checks each path via the regional router's JSON RIB, Linux forwarding entries, ICMP and exact traceroute replies. A fixed-format UDP DNS client queries the lab dnsmasq record www.atlas.test and connects to the returned address over TCP port 8080. It asserts the HTTP status and body. The DNS fixture covers a single local A record. Public recursion, TLS, MPLS, IPv6, hardware throughput and Orange routing policy are outside this test.

## Change and recover

Edit the LINKS, ASN and SESSIONS definitions in lab.py to study alternatives. Update the policy and test expectations consistently, then run python3 -I lab.py generate. This deliberately rewrites the adjacent generated .conf files. Re-run check and run.

Normal exit and Ctrl+C trigger cleanup of this run's children and namespaces. If a VM crashes or the runner is forcibly killed, reboot the disposable guest. The runner refuses a name collision. It creates no interface in the guest's default namespace and never configures the physical host.

## Primary references

- [Debian FRR package](https://packages.debian.org/bookworm/frr)
- [FRR 8.4 BGP configuration](https://docs.frrouting.org/en/stable-8.4/bgp.html)
- [Debian zebra process options](https://manpages.debian.org/bookworm/frr/frr-zebra.8.en.html)
- [Linux network namespaces](https://man7.org/linux/man-pages/man8/ip-netns.8.html)
- [Linux veth pairs](https://man7.org/linux/man-pages/man4/veth.4.html)
- [Debian dnsmasq options](https://manpages.debian.org/bookworm/dnsmasq-base/dnsmasq.8.en.html)
- [Python HTTP server](https://docs.python.org/3.11/library/http.server.html)
- [RFC 6996 private ASNs](https://www.rfc-editor.org/rfc/rfc6996.html)
- [RFC 5737 documentation IPv4](https://www.rfc-editor.org/rfc/rfc5737.html)
- [RFC 2606 reserved domains](https://www.rfc-editor.org/rfc/rfc2606.html)
