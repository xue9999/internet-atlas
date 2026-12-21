# Packet Stories

[Index](index.md) · [Controls](map.md) · [WhatsApp evidence](whatsapp.md)

Select **AS handoff** or **Lab handoff** to jump to the first crossing. The packet menu shows direction. **About this story** gives assumptions and sources. [Export](../output/verification/exports/Atlas-data.json) · `stories[].id`

## Public AS handoffs

- `whatsapp-5g` · Encrypted chat via Orange → Arelion → Meta · [`_whatsapp()`](../src/traces/mobile.py)
- `fibre-https` · Orange → MIX2 → Cloudflare, separate Hetzner origin fetch · [`_page()`](../src/traces/browsing.py)
- `quic-cache` · HTTP/3 via MIX2, Cloudflare cache hit · [`_quic()`](../src/traces/browsing.py)
- `send-email` · Gmail → Cloudflare → Fastmail MX, separate IMAP session · [`_mail()`](../src/traces/services.py)
- `dns-referrals` · Orange queries K-root, .pl and nask.pl separately, then uses its cache · [`_dns()`](../src/traces/browsing.py)
- `lte-smart-plug` · Orange LTE and INEA fibre each connect to AWS IoT Core · [`_remote()`](../src/traces/iot.py)
- `ds-lite-game` · Orange DS-Lite translation before the OVHcloud game server · [`_game()`](../src/traces/broadband.py)
- `webrtc-audio` · Cloudflare STUN, Hetzner signalling, direct Orange ↔ INEA audio · [`_audio()`](../src/traces/services.py)

## Lab AS handoffs

- `peering-failover` · Private AS65030 carries the TCP retry after peering fails · [`_failover()`](../src/traces/operations.py)
- `ipv6-path-mtu` · AS64499 → AS64500 → AS64502, ICMPv6 error returns · [`_mtu()`](../src/traces/operations.py)

## One provider

- `lg-hls` · Netflix Open Connect cache inside Orange · [`_hls()`](../src/traces/television.py)
- `fibre-prefix` · DHCPv6 prefix delegation and LAN SLAAC · [`_fibre()`](../src/traces/broadband.py)
- `office-vpn` · IKEv2 tunnel via one provider edge · [`_office_vpn()`](../src/traces/vpn.py)
- `branch-mpls` · Asymmetric paths across one MPLS core · [`_branch_vpn()`](../src/traces/vpn.py)
- `udp-traceroute` · Different return routers within Orange · [`_traceroute()`](../src/traces/operations.py)

## Private and local exchanges

- `private-upload` · Orange → Google Cloud over a private VLAN, then NFSv3 · [`_upload()`](../src/traces/services.py)
- `5g-registration` · 5G-AKA and a private test server · [`_attach()`](../src/traces/mobile.py)
- `lg-iptv` · IGMPv3 and managed multicast · [`_managed()`](../src/traces/television.py)
- `office-dhcp` · Campus DHCP relay and ARP · [`_office()`](../src/traces/broadband.py)
- `wifi-printer` · LAN discovery with mDNS and cancellation over IPPS · [`_printer()`](../src/traces/iot.py)
