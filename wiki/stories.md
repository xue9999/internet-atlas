# Packet Stories

[Index](index.md) · [Playback controls](map.md) · [WhatsApp handoff](whatsapp.md)

**About this story** gives assumptions and references. Routes and timings are illustrative. Find each [story ID](../output/verification/exports/Atlas-data.json) in `stories[].id`.

## Getting online and finding a destination

- `office-dhcp` · Ethernet, DHCPv4 relay and gateway ARP · [`_office()`](../src/traces/broadband.py)
- `5g-registration` · Reconnect after airplane mode with 5G-AKA · [`_attach()`](../src/traces/mobile.py)
- `fibre-prefix` · DHCPv6 prefix delegation and LAN SLAAC · [`_fibre()`](../src/traces/broadband.py)
- `dns-referrals` · AAAA referrals then a resolver cache hit · [`_dns()`](../src/traces/browsing.py)
- `ds-lite-game` · IPv4 over IPv6 and translation at the AFTR · [`_game()`](../src/traces/broadband.py)

## Messages, calls and devices

- `whatsapp-5g` · Encrypted chat from iPhone via Meta to desktop · [`_whatsapp()`](../src/traces/mobile.py)
- `send-email` · Gmail to Fastmail via SMTP, retrieval by IMAP · [`_mail()`](../src/traces/services.py)
- `webrtc-audio` · STUN, ICE and direct SRTP audio · [`_audio()`](../src/traces/services.py)
- `lte-smart-plug` · LTE to Wi-Fi via an MQTT broker · [`_remote()`](../src/traces/iot.py)
- `wifi-printer` · Discover with mDNS, cancel via IPP over HTTPS · [`_printer()`](../src/traces/iot.py)

## Web and TV

- `fibre-https` · HTTP/2 cache miss and separate origin fetch · [`_page()`](../src/traces/browsing.py)
- `quic-cache` · HTTP/3 over QUIC, Cloudflare hit · [`_quic()`](../src/traces/browsing.py)
- `lg-iptv` · IGMPv3 multicast to a set-top box · [`_managed()`](../src/traces/television.py)
- `lg-hls` · LG TV app streams cached Netflix segments · [`_hls()`](../src/traces/television.py)

## Private networks and storage

- `office-vpn` · IKEv2 and IPsec to a private NTP server · [`_office_vpn()`](../src/traces/vpn.py)
- `branch-mpls` · CoAP over MPLS with asymmetric routing · [`_branch_vpn()`](../src/traces/vpn.py)
- `private-upload` · WAN upload via proxy and pod to NFSv3 · [`_upload()`](../src/traces/services.py)

## Route diagnosis and recovery

- `udp-traceroute` · Katowice trace with unknown return path · [`_traceroute()`](../src/traces/operations.py)
- `peering-failover` · BGP rerouting and TCP retransmission · [`_failover()`](../src/traces/operations.py)
- `ipv6-path-mtu` · ICMPv6 Packet Too Big unblocks HTTP PUT · [`_mtu()`](../src/traces/operations.py)
