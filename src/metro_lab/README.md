# Internet Atlas · isolated IPv6 and IPv4 labs

The guest models a four-AS federation on one machine. It uses reserved addresses, private services and generated test credentials. None of its AS policies, devices or measurements describes an Orange Polska production network.

## Replay the supplied evidence

Keep `metro_lab` and `lab` next to one another. From the directory containing both folders, run these checks with Python 3.11 or later. No network, administrative rights, QEMU or additional Python packages are needed for replay.

```sh
python3 -I metro_lab/design_v6.py
python3 -I metro_lab/verify.py
python3 -I metro_lab/junos_candidate.py
```

The design check regenerates the BGP and IS-IS text in memory and rejects drift. The verifier checks the hashes of all supplied guest inputs against the console manifest. It also checks the 25 states, 100 endpoint pairs by state, both directions, failed-wire exclusions, next hops, recorded AS paths, TCP port correlation, hop limits, ICMPv6 trace addresses, application results, validator outages, PMTU control and IPv4 failover. It compares the result with [verified.json](results/verified.json). This verifies consistency with the archived runs. The logs are local records without independent attestation. [Hardware candidates and the traffic plan](operations/acceptance.md) have a separate consistency check. They remain uncommissioned.

## Start a fresh run

The tested host was Apple Silicon, Python 3.12.2, QEMU 11.0.2 with HVF. Install a system QEMU providing `qemu-system-aarch64` and a recent `curl`. For example, with Homebrew use `brew install qemu`. KVM on compatible arm64 Linux is available through `--accel kvm`. Software emulation uses `--accel tcg` and may need a larger outer timeout. The published timings are specific to the tested host. Slow emulation may exceed guest protocol timers.

The [lock file](packages.json) lists 112 package versions, paths, SHA-256 digests and lengths totalling 175,476,272 bytes. For a fresh online preparation, run the fetch command once. A supplied package cache can be used in its place. Only the host fetch step requires network access. The commands below run the guest without downloads. Allow at least 3 GiB of free disk and memory for a 2 GiB guest plus the host-side builder.

```sh
CACHE="$HOME/.cache/internet-atlas/bookworm-arm64"
python3 -I metro_lab/run_qemu.py fetch --cache "$CACHE"
python3 -I metro_lab/run_qemu.py smoke --offline --cache "$CACHE"
mkdir -p rerun
python3 -I metro_lab/run_qemu.py ipv4 --offline --cache "$CACHE" >rerun/ipv4.txt 2>&1
python3 -I metro_lab/run_qemu.py ipv6 --offline --cache "$CACHE" >rerun/ipv6.txt 2>&1
python3 -I metro_lab/verify.py --results rerun --write
```

An existing workspace cache is in `output/reproduction/package-cache` relative to the project root. With that cache, skip `fetch` and point `CACHE` at its absolute path. Use a fresh private cache directory for a new build. The ZIP contains the lock and driver. Downloaded Debian packages are kept separately. Upstream mirrors may eventually retire these exact versions.

Do not run the in-guest daemons or namespace scripts as root on the host. The unprivileged wrapper verifies package sizes and hashes, constructs a fresh Linux kernel and newc archive in a temporary directory, copies only named exercise inputs and starts the VM without a NIC, disk, host mount, display or control monitor. Debian maintainer scripts do not run on the host. `--offline` aborts before boot if a required package is missing or damaged. A successful guest emits its PASS record, lists only loopback in the initial namespace, checks for leftover namespaces and exits with code zero. `--diagnose` on IPv6 adds route and cache detail. A kernel PMU warning is unrelated to the routing checks. The IPv4 log includes early ZAPI warnings during startup. The later route, return next hop and service checks must all pass.

## IPv6 topology

| Role | ASN | Origin | Local endpoint |
|---|---|---|---|
| A and B | 64499 | `2001:db8:10::/48` | Linux clients and validating Unbound instances |
| X | 64500 | `2001:db8:20::/48` | Transit between customer edges and Y |
| Y | 64501 | `2001:db8:30::/48` | Transit between customer edges and X |
| C and D | 64502 | `2001:db8:40::/48` | Six BIND instances and two web servers |

[Topology](topology.json) and [generator](design_v6.py) define all sockets, addresses and policies. For a deliberate design change run `python3 -I metro_lab/design_v6.py generate` in a working copy and obtain two new transcripts. Never overwrite the original evidence with unverified output.

* Each of the six routers has four numbered data ports. Span IDs 1 through a are hexadecimal. Each carries a /127. Four host LANs use /64s. Host addresses end in ::10. Ten data spans and four access links are veth pairs. All six management interfaces attach to a separate Linux bridge in the eleventh namespace. The guest suppresses DAD for its prechecked static addresses and uses no IPv4 forwarding in this exercise.
* A–B and C–D each form two parallel IS-IS level 2 adjacencies with metric 10. Both paths to the remote loopback must be installed before a restored state passes. The host networks and loopbacks are passive. Two loopback iBGP sessions set next-hop-self. The six eBGP sessions form only after validator checks. Exact prefix lists, customer AS-path checks, maximum-prefix limits and import/export policies constrain propagation. Provider-learned routes are never exported by an access or service customer to its other provider. X and Y prefer routes learned directly from customers.
* The guest uses four static discard aggregates. A host cable failure or failure of a customer router is outside this matrix. Those faults can blackhole traffic until a component-aware policy withdraws a route. A production plan needs an independent management network, source validation, capacity and hardware tests.
* A local Krill 0.16.2 testbed issues four exact /48 ROAs. Krill runs as an amd64 binary inside the arm64 guest through the packaged user-mode emulator. Two arm64 Routinator 0.16.2 processes use independent repositories and the same exercise TAL. RRDP runs over local HTTPS. Each FRR 8.4.4 router uses RTR at 192.0.2.10 or .11 on TCP 3323. The exercise stops each process in turn, checks selection of the survivor on all six routers and verifies HTTPS. Identical VRPs can appear twice during switchover. Count distinct (prefix, maxLength, ASN) values and separately verify the active listener. The two processes still share a host and clock. The lab tests positive BGP best-path validation and separate offline negative origin fixtures. It does not test a live invalid BGP announcement, expiry of both caches or production key custody.
* The DNS root, test. and metro.test. each have two authoritative instances at the C and D networks’ ::53, ::54 and ::55. Fresh keys sign each zone. Parent DS records and a local root DNSKEY give a private validation chain. Unbound returns AD for both expected AAAA records and authenticated NXDOMAIN. It must reject a deliberately inconsistent test RRset. www.metro.test. has TTL zero. Delegations and other records may remain cached. Clients contact both IPv6 addresses with a new TLS 1.3 connection, check the service name, HTTP/1.1 status, backend identity and body digest, and reject a wrong name. The longer browser demonstration elsewhere in the atlas uses a different, illustrative HTTP/2 scenario.

## What was measured

[IPv6 console](results/ipv6.txt) and [IPv4 console](results/ipv4.txt) contain the exact guest inputs and test records. The baseline and twelve outage batches each exercise four client/server pairs. The twelve restoration batches repeat all four. An outage installs 100% netem egress loss at both ends of a selected span. For a carrier test all four data ports of X or Y are isolated. Management and router processes continue. This is a silent black hole, not power removal. The model separately checks cable continuity, with no BGP or timing assumptions.

Each batch records milliseconds from the start of the change to completion of injection, observed routing checks and successful application checks. The latter is a sampled upper observation including polling, scheduling and client overhead. It is not the first instant the network could pass traffic. ICMPv6 Echo runs every 50 ms from each client during the change. Sent and received counts include warm-up and a short post-check interval. The longest gap compares adjacent timestamps on received replies. Packet loss before the first or after the final reply is outside this gap calculation.

After convergence, a second set of requests records the forward SYN and returning SYN-ACK for each of the four TCP connections. Temporary tcpdump files on each active guest span contain at most 74 bytes per frame, enough for untagged Ethernet, IPv6 without extension headers and the fixed TCP header in this exercise. Port pairs must agree and hop limits decrease by one per virtual router. Raw captures disappear with the guest. The log retains the ordered wire IDs, client port, flags and hop limits. Each direction is checked against a separate FIB lookup, selected BGP AS path and ICMPv6 traceroute. Hashing may select different parallel wires for different probes.

A 1,500-byte IPv6 packet passes in both directions for every pair. A separate temporary 1,400-byte bottleneck returns Packet Too Big and admits the smaller retry. Three independent 2-second UDP checks use 10 Mb/s offered load from A to C. None exercises 100G optics, switching silicon, electrical feeds, shared ducts, the 60 Gb/s offered-load goal or production recovery times. See [the commissioning plan](operations/acceptance.md) for the open field checks.

## Input provenance

The lock was assembled from Debian Bookworm 12.15 indices dated 11 July 2026 and NLnet Labs Bookworm indices dated 23 November 2026. Package files are checked against the pinned lock on every run. Compare an updated mirror or lock independently before accepting a new release. The wrapper does not run apt or perform a fresh archive-signature verification.

| Index | SHA-256 of downloaded input |
|---|---|
| [Debian arm64](https://deb.debian.org/debian/dists/bookworm/main/binary-arm64/Packages.xz) | `2ddb1737692e8c45c53e8d57c0ce4cd21c78c5703b830c3226b1423566a06c00` |
| [Debian amd64](https://deb.debian.org/debian/dists/bookworm/main/binary-amd64/Packages.xz) | `9e0b5aabb2465b3d2e7a7fe27f9913846277833f7a2826e7767acccff5b588c5` |
| [NLnet Labs arm64](https://packages.nlnetlabs.nl/linux/debian/dists/bookworm/main/binary-arm64/Packages) | `6ead4186c8b37a99409ae86ef29764ab2e38e2e87e04289748115dc10ad1f83f` |
| [NLnet Labs amd64](https://packages.nlnetlabs.nl/linux/debian/dists/bookworm/main/binary-amd64/Packages) | `7420e39c7631321c450b514417fc981e9270c43d5f70827137edce5f03f8bb41` |

See [FRR BGP and RTR](https://docs.frrouting.org/en/stable-8.4/bgp.html), [IS-IS](https://docs.frrouting.org/en/stable-8.4/isisd.html), [Krill trust anchors](https://krill.docs.nlnetlabs.nl/en/latest/trust-anchor.html), [Routinator](https://routinator.docs.nlnetlabs.nl/en/stable/manual-page.html), [BIND](https://bind9.readthedocs.io/en/v9.18.39/), [Unbound](https://unbound.docs.nlnetlabs.nl/en/latest/manpages/unbound.conf.html) and [netem](https://man7.org/linux/man-pages/man8/tc-netem.8.html). Reproduction means identical topology, tested invariants and declared inputs. Session ports, generated credentials, DNS signatures, next-hop IDs, ECMP choices and timing vary.
