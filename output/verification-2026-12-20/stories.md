# Packet stories in Trace

Open the [interactive Atlas](../../Internet-Atlas.html) and select **Trace**. Choose a story from the [gallery](trace-gallery.png) or search by application or protocol. Press **Play** to follow the orange packet. The [whole exchange](trace-start.png) stays in view as it moves. Compare the [outgoing message](trace-change.png) with the [acknowledgement on a different route](trace-reply.png). The devices stay in place as the arrows change direction.

Select a device or line to jump to its step, or choose a packet from the list above the map. Expand a [long fibre route](trace-fibre.png) for more room, use **0** to fit the route again or switch to [Flow](trace-flow.png) for a simplified diagram. On a [phone](trace-phone.png), scroll down to the packet inspector.

Each row below represents a complete playback check. The packet column counts selected transmissions, including signalling messages and representative packets from longer sequences. A hop is one directed step in the animation. Some steps span a logical path or represent a local handoff. The Atlas column counts steps on existing map connections. The final column counts added example spans, drawn with dashes. All routes, session values and playback times are illustrative.

| # | Story | Packets | Hops | Atlas | Added |
|---:|---|---:|---:|---:|---:|
| 1 | Send a WhatsApp message from an iPhone | 10 | 51 | 34 | 17 |
| 2 | Connect to a corporate VPN over Wi-Fi | 10 | 66 | 54 | 12 |
| 3 | Switch on a smart plug over LTE | 14 | 68 | 46 | 22 |
| 4 | Watch live IPTV on an LG TV | 8 | 54 | 42 | 12 |
| 5 | Open a web page over fibre | 27 | 85 | 85 | 0 |
| 6 | Plug in an office PC | 14 | 24 | 14 | 10 |
| 7 | Send email across providers | 50 | 50 | 46 | 4 |
| 8 | Trace a route to Katowice | 8 | 20 | 20 | 0 |
| 9 | Reconnect to 5G after airplane mode | 52 | 80 | 80 | 0 |
| 10 | Read a branch sensor over an MPLS VPN | 2 | 26 | 24 | 2 |
| 11 | Cancel a print job over Wi-Fi | 16 | 48 | 32 | 16 |
| 12 | Stream a clip in an LG TV app | 24 | 112 | 66 | 46 |
| 13 | Revisit a site over HTTP/3 | 13 | 13 | 13 | 0 |
| 14 | Bring a fibre router online | 17 | 18 | 15 | 3 |
| 15 | Upload a file over a private WAN | 9 | 36 | 36 | 0 |
| 16 | Keep a download alive after a cut | 13 | 54 | 54 | 0 |
| 17 | Look up a name twice | 10 | 10 | 10 | 0 |
| 18 | Join an IPv4 game over IPv6 | 8 | 16 | 16 | 0 |
| 19 | Make a browser audio call | 25 | 45 | 20 | 25 |
| 20 | Rescue a stalled IPv6 upload | 7 | 26 | 26 | 0 |
| | **Total** | **337** | **902** | **733** | **169** |

The [browser results](browser.json) record 348 hops that traverse a map connection in reverse drawing order. The inspector compares each hop with the preceding hop of the same packet. The browser checked all 1,179 flagged differences and their previous values. The [test procedure](README.md) explains how playback was checked.

## Scenarios and references

### 1 · Send a WhatsApp message from an iPhone

You tap Send on an iPhone using standalone 5G. Follow the message to a friend whose phone is offline but whose linked desktop is connected.

The linked desktop received the chat. The two grey checks can appear while your friend’s phone is offline. Reading the chat is a separate event.

**Starting conditions and scope**  
The phone already has a radio bearer and a 5G data session. Both apps have keys, resolved addresses and open Noise channels. Follow one copy for an online linked desktop. TCP port 443, sizes, receipt timing and the asymmetric IPv6 paths are illustrative. The UPF routes at N6. The example condenses external networks into Ethernet handoffs. The phone and central unit terminate radio encryption. The scheduler sees protected user data.

[Meta · device-specific encrypted copies](<https://engineering.fb.com/2021/07/14/security/whatsapp-multi-device/>) · [Meta · Signal and the Noise chat channel](<https://engineering.fb.com/2024/03/06/security/whatsapp-messenger-messaging-interoperability-eu/>) · [WhatsApp · sent, delivered and read indicators](<https://faq.whatsapp.com/665923838265756/>) · [RFC 9293 · TCP sequence and acknowledgement numbers](<https://www.rfc-editor.org/rfc/rfc9293>) · [3GPP TS 38.401 · split base station and bearer setup](<https://www.etsi.org/deliver/etsi_ts/138400_138499/138401/18.01.00_60/ts_138401v180100p.pdf>) · [3GPP TS 29.281 · GTP-U tunnel headers and forwarding](<https://www.etsi.org/deliver/etsi_TS/129200_129299/129281/18.01.00_60/ts_129281v180100p.pdf>) · [3GPP TS 38.415 · QoS flow identifiers on N3](<https://www.etsi.org/deliver/etsi_ts/138400_138499/138415/18.02.00_60/ts_138415v180200p.pdf>)

### 2 · Connect to a corporate VPN over Wi-Fi

You click Connect on a work laptop at a satellite office. The office offers Internet access. The company time service is reachable only through your VPN.

The VPN is up. The time client received a valid sample from a private server. It can compare further samples before adjusting the clock.

**Starting conditions and scope**  
Staff Wi-Fi authentication, link keys and the DHCP lease are ready. Radio fields show the endpoint view after Wi-Fi decryption. The profile has the server IP and trusted certificates. Only the private subnet uses this tunnel. Two sites share a provider edge in this example. The internal resolver has a cached answer.

[ARP · RFC 826](<https://www.rfc-editor.org/rfc/rfc826.html>) · [IKEv2 · RFC 7296](<https://www.rfc-editor.org/rfc/rfc7296.html>) · [Authenticated encryption in IKEv2 · RFC 5282](<https://www.rfc-editor.org/rfc/rfc5282.html>) · [UDP encapsulation for ESP · RFC 3948](<https://www.rfc-editor.org/rfc/rfc3948.html>) · [IPsec tunnel processing · RFC 4301](<https://www.rfc-editor.org/rfc/rfc4301.html>) · [ESP · RFC 4303](<https://www.rfc-editor.org/rfc/rfc4303.html>) · [AES-GCM in ESP · RFC 4106](<https://www.rfc-editor.org/rfc/rfc4106.html>) · [DNS messages · RFC 1035](<https://www.rfc-editor.org/rfc/rfc1035.html>) · [NTPv4 · RFC 5905](<https://www.rfc-editor.org/rfc/rfc5905.html>) · [NTP client ports · RFC 9109](<https://www.rfc-editor.org/rfc/rfc9109.html>)

### 3 · Switch on a smart plug over LTE

You tap On in Gdańsk. Your smart plug is at home in Poznań. How can the command reach a private Wi-Fi address from another region?

The plug reports that its relay closed. Command 42 joins the two conversations even though TCP sequences, NAT mappings, TLS keys and MQTT packet IDs differ.

**Starting conditions and scope**  
Example cloud broker on a shared edge network. The LTE bearer and home GPON connection are active. Both clients already opened authenticated MQTT 5 sessions over TLS on TCP 8883 and subscribed at QoS 1. Each link shows logical headers. Intermediate transport spans and radio retries are condensed.

[LTE user plane · 3GPP TS 23.401 §5.1.2](<https://www.etsi.org/deliver/etsi_ts/123400_123499/123401/18.08.00_60/ts_123401v180800p.pdf#page=132>) · [GTP-U tunnels · 3GPP TS 29.281](<https://www.etsi.org/deliver/etsi_TS/129200_129299/129281/18.01.00_60/ts_129281v180100p.pdf>) · [MQTT 5.0 · OASIS §§3–4](<https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html>) · [Address and port translation · RFC 3022](<https://www.rfc-editor.org/rfc/rfc3022>) · [TLS 1.3 handshakes and records · RFC 8446](<https://www.rfc-editor.org/rfc/rfc8446>) · [TCP sequence numbers and acknowledgements · RFC 9293](<https://www.rfc-editor.org/rfc/rfc9293>) · [GPON encapsulation · ITU-T G.984.3](<https://www.itu.int/rec/T-REC-G.984.3/en>)

### 4 · Watch live IPTV on an LG TV

You tune to a live channel on an LG Smart TV connected by HDMI to a fibre provider’s set-top box. How does one stream serve many homes?

The box received the multicast stream and supplied the picture over HDMI. Leaving the group freed capacity on this branch without stopping the headend.

**Starting conditions and scope**  
Example managed service. The box has an IPv4 lease, a gateway MAC and a secure guide session. Its TV port bridges VLAN 420. The router already sees the clear feed on another interface. This box is the sole listener on its TV subnet. Repeat reports, routine queries, RTCP and repeated media packets are condensed.

[LG · Connect a set-top box over HDMI](<https://www.lg.com/uk/support/product-support/troubleshoot/help-library/cs-CT00008333-20153096002102/>) · [ITU-T · XGS-PON and multicast](<https://www.itu.int/epublications/publication/itu-t-g-9807-1-2023-amd-1-2025-05>) · [IGMPv3 membership and queries · RFC 9776](<https://www.rfc-editor.org/rfc/rfc9776.html>) · [IGMP snooping · RFC 4541](<https://www.rfc-editor.org/rfc/rfc4541.html>) · [IPv4 multicast on Ethernet · RFC 1112](<https://www.rfc-editor.org/rfc/rfc1112.html>) · [MPEG transport packets in RTP · RFC 2250](<https://www.rfc-editor.org/rfc/rfc2250.html>) · [RTP payload type 33 · RFC 3551](<https://www.rfc-editor.org/rfc/rfc3551.html>) · [TLS 1.3 · RFC 8446](<https://www.rfc-editor.org/rfc/rfc8446.html>)

### 5 · Open a web page over fibre

You open the report on your laptop. Both caches are empty. Watch the browser, two proxies and the origin cooperate to fetch one small page.

The report appears in the browser. Both caches can reuse it while fresh, and the browser has learned that the edge also supports HTTP/3.

**Starting conditions and scope**  
The fibre session, DNS result and neighbour entries are ready. Laptop TCP and TLS are roles on the same device. Setup and ACKs show the sender’s link. The GET and reply expand the IPv6 route. We model native IP, a private test site and a symmetric path. Real return routes can differ. The CDN topology, segment sizes and identifiers are illustrative.

[TCP · RFC 9293](<https://www.rfc-editor.org/rfc/rfc9293.html>) · [TLS 1.3 · RFC 8446](<https://www.rfc-editor.org/rfc/rfc8446.html>) · [HTTP/2 · RFC 9113](<https://www.rfc-editor.org/rfc/rfc9113.html>) · [HTTP/1.1 · RFC 9112](<https://www.rfc-editor.org/rfc/rfc9112.html>) · [HTTP caching · RFC 9111](<https://www.rfc-editor.org/rfc/rfc9111.html>) · [Cloudflare · Tiered Cache](<https://developers.cloudflare.com/cache/how-to/tiered-cache/>) · [ITU-T · XGS-PON](<https://www.itu.int/rec/T-REC-G.9807.1/en>) · [PPPoE · RFC 2516](<https://www.rfc-editor.org/rfc/rfc2516.html>) · [IPv6 over PPP · RFC 5072](<https://www.rfc-editor.org/rfc/rfc5072.html>) · [IPv6 forwarding · RFC 8200](<https://www.rfc-editor.org/rfc/rfc8200.html>)

### 6 · Plug in an office PC

You connect a PC by Ethernet. It has no IPv4 address yet. How does it find and reach its first router?

The PC holds 10.20.10.42/24 and the gateway answers. Internet access and the configured DNS service still need their own tests.

**Starting conditions and scope**  
Example campus with a wired staff port in VLAN 10. The link is up and the port is authorised. Kea runs on a separate server subnet with working neighbour entries. The relay preserves the server IP in client-facing replies.

[DHCPv4 leases · RFC 2131](<https://www.rfc-editor.org/rfc/rfc2131>) · [Relay behaviour · RFC 1542](<https://www.rfc-editor.org/rfc/rfc1542>) · [Address conflicts · RFC 5227](<https://www.rfc-editor.org/rfc/rfc5227>) · [ARP · RFC 826](<https://www.rfc-editor.org/rfc/rfc826>) · [ICMP echo · RFC 792](<https://www.rfc-editor.org/rfc/rfc792>)

### 7 · Send email across providers

You send Leo an email asking “Noon?”. Your provider queues the note, another provider delivers it and Leo’s mail app fetches a copy.

Leo’s app has the message. Each provider could process its own copy. The separate TLS sessions protected each transfer without providing end-to-end message encryption.

**Starting conditions and scope**  
Gmail and Fastmail illustrate submission and retrieval roles. The domains, provider internals and routes are examples. Submission, queue, LMTP and IMAP sessions are already secure and authenticated. Leo has selected Inbox. DNS answers are cached. Long arrows show the last Ethernet hop. TLS flights and mail headers are shortened. Routine TCP ACKs and connection closure are omitted.

[Google · Gmail submission](<https://developers.google.com/workspace/gmail/imap/imap-smtp>) · [Fastmail · Mail exchangers](<https://www.fastmail.com/help/articles/1500000280261/>) · [Fastmail · IMAP settings](<https://www.fastmail.com/help/articles/1500000278342/>) · [SMTP and MX selection · RFC 5321](<https://datatracker.ietf.org/doc/html/rfc5321>) · [SMTP enhanced status codes · RFC 2034](<https://datatracker.ietf.org/doc/html/rfc2034>) · [SMTP STARTTLS · RFC 3207](<https://datatracker.ietf.org/doc/html/rfc3207>) · [Implicit TLS · RFC 8314](<https://datatracker.ietf.org/doc/html/rfc8314>) · [Local mail transfer · RFC 2033](<https://datatracker.ietf.org/doc/html/rfc2033>) · [IMAP · RFC 9051](<https://datatracker.ietf.org/doc/html/rfc9051>) · [TLS 1.3 · RFC 8446](<https://datatracker.ietf.org/doc/html/rfc8446>)

### 8 · Trace a route to Katowice

You run UDP traceroute from the enterprise edge. Which routers reply, and can you tell how their answers got back?

The four rows show Łódź, Warsaw, Kraków and Katowice. The last two replies passed through Poznań on the way back. Each time measures the whole round trip. Traceroute alone cannot reveal that return path.

**Starting conditions and scope**  
Illustrative IPv4 routing on the Atlas backbone, with known neighbour addresses and no MPLS labels. Each TTL gets one probe. The routes, addresses and times are examples.

[UDP probe behaviour · Linux traceroute](<https://man7.org/linux/man-pages/man8/traceroute.8.html>) · [ICMP error messages · RFC 792](<https://www.rfc-editor.org/rfc/rfc792.html>) · [Router TTL and ICMP source addresses · RFC 1812](<https://www.rfc-editor.org/rfc/rfc1812.html>)

### 9 · Reconnect to 5G after airplane mode

You switch off airplane mode, enable cellular data and ping a test server. What has to happen before the first reply can reach your phone?

The phone registered, obtained an IPv4 address and received an echo reply over a new bearer. This tests the route to the lab server. Other destinations may follow different policies.

**Starting conditions and scope**  
A fresh, non-roaming 5G standalone registration uses 5G-AKA, a split base station, one routing UPF and local session policy. Core links and associations are ready. Addresses and IDs are examples. Each control step tracks a message, condensing radio scheduling, segmentation, lower-layer ACKs and ancillary subscription updates. Protected fields show the endpoint view.

[3GPP TS 23.502 · registration and PDU sessions, §§4.2.2 and 4.3.2](<https://www.etsi.org/deliver/etsi_ts/123500_123599/123502/18.07.00_60/ts_123502v180700p.pdf>) · [3GPP TS 33.501 · 5G-AKA, §6.1.3.2](<https://www.etsi.org/deliver/etsi_ts/133500_133599/133501/18.08.00_60/ts_133501v180800p.pdf>) · [3GPP TS 29.244 · PFCP session messages](<https://www.etsi.org/deliver/etsi_ts/129200_129299/129244/16.13.00_60/ts_129244v161300p.pdf>) · [3GPP TS 38.401 · split base station and bearer setup](<https://www.etsi.org/deliver/etsi_ts/138400_138499/138401/18.01.00_60/ts_138401v180100p.pdf>) · [3GPP TS 29.281 · GTP-U tunnel headers and forwarding](<https://www.etsi.org/deliver/etsi_TS/129200_129299/129281/18.01.00_60/ts_129281v180100p.pdf>) · [3GPP TS 38.415 · QoS flow identifiers on N3](<https://www.etsi.org/deliver/etsi_ts/138400_138499/138415/18.02.00_60/ts_138415v180200p.pdf>) · [RFC 792 · ICMP echo exchange](<https://datatracker.ietf.org/doc/html/rfc792>)

### 10 · Read a branch sensor over an MPLS VPN

You check the temperature in a branch equipment room from headquarters. A small CoAP request crosses the provider’s private routed service.

The dashboard shows 21.4 °C. Both directions used the same private routing service despite taking different core paths. MPLS separates customer routes. The application bytes travel in clear after Wi-Fi decryption.

**Starting conditions and scope**  
Wi-Fi, address leases and neighbour entries are ready. The provider edges already learned both site routes through MP-BGP. This example expands VPN transport into core hops with uniform TTL, a branch handoff at Kraków and different paths each way. The IP addresses, labels and VLANs are illustrative.

[BGP/MPLS IP VPNs · RFC 4364](<https://www.rfc-editor.org/rfc/rfc4364.html>) · [Label stack encoding · RFC 3032](<https://www.rfc-editor.org/rfc/rfc3032.html>) · [Uniform TTL and penultimate hop popping · RFC 3443](<https://www.rfc-editor.org/rfc/rfc3443.html>) · [CoAP acknowledgements · RFC 7252](<https://www.rfc-editor.org/rfc/rfc7252.html>)

### 11 · Cancel a print job over Wi-Fi

You tap Cancel for job 73 on your phone. The office printer has a new IP address, so the app first finds the right queue on your LAN.

The printer confirms job 73 was canceled before printing. Discovery used local multicast. The control messages then ran directly over an authenticated TLS connection.

**Starting conditions and scope**  
Example office LAN. The phone takes the Wi-Fi client role shown as an office laptop on the Atlas. The phone has joined Wi-Fi and the wired printer shares VLAN 20. The client remembers the queue and job ID, trusts the local CA and has valid credentials. The printer retains recent jobs. Header fields are logical views. Extra multicast copies, link ACKs and optional TLS messages are omitted.

[Multicast DNS · RFC 6762](<https://www.rfc-editor.org/rfc/rfc6762>) · [DNS-based service discovery · RFC 6763](<https://www.rfc-editor.org/rfc/rfc6763>) · [Printer service discovery · IPP Everywhere 1.1 §4.2](<https://ftp.pwg.org/pub/pwg/candidates/cs-ippeve11-20200515-5100.14.pdf#page=20>) · [ARP · RFC 826](<https://www.rfc-editor.org/rfc/rfc826>) · [TCP sequence numbers and acknowledgements · RFC 9293](<https://www.rfc-editor.org/rfc/rfc9293>) · [TLS 1.3 handshakes and records · RFC 8446](<https://www.rfc-editor.org/rfc/rfc8446>) · [IPP over HTTPS · RFC 7472](<https://www.rfc-editor.org/rfc/rfc7472>) · [IPP message encoding · RFC 8010](<https://www.rfc-editor.org/rfc/rfc8010>) · [IPP job control and states · RFC 8011](<https://www.rfc-editor.org/rfc/rfc8011>)

### 12 · Stream a clip in an LG TV app

You press Play in a webOS app. The LG Smart TV requests a short video in two pieces, choosing a sharper picture for the second half.

The app played the entire clip and switched quality after four seconds. The cache sent encrypted unicast responses to this TV, while the player decided what to request next.

**Starting conditions and scope**  
Illustrative HLS service and on-net cache. The webOS TV 24 example has wired IPv6, neighbour entries and a playlist URL. The active PPPoE session represents the underlying fibre access. TCP numbers are relative. Repeated segments and ACKs are condensed. This example uses HTTPS with no separate content encryption.

[LG · webOS TV streaming support](<https://webostv.developer.lge.com/develop/specifications/streaming-protocol-drm>) · [LG · TLS support and trust anchors](<https://webostv.developer.lge.com/develop/specifications/tls>) · [HLS playlists and variant switching · RFC 8216](<https://www.rfc-editor.org/rfc/rfc8216.html>) · [Persistent HTTP/1.1 · RFC 9112](<https://www.rfc-editor.org/rfc/rfc9112.html>) · [TLS 1.3 · RFC 8446](<https://www.rfc-editor.org/rfc/rfc8446.html>) · [TCP sequence numbers and acknowledgements · RFC 9293](<https://www.rfc-editor.org/rfc/rfc9293.html>) · [PPP over Ethernet · RFC 2516](<https://www.rfc-editor.org/rfc/rfc2516.html>) · [IPv6 over PPP · RFC 5072](<https://www.rfc-editor.org/rfc/rfc5072.html>)

### 13 · Revisit a site over HTTP/3

You revisit the report ten seconds later. The edge has both the report and the site icon. See how two replies share a connection and finish in a different order.

The icon and report appear from the Warsaw cache. The browser opened two independent request streams without a new TCP connection or origin fetch.

**Starting conditions and scope**  
The browser retained DNS and Alt-Svc but evicted both local objects. We model QUIC v1 without early data, Retry or loss. The laptop’s QUIC and HTTP/3 roles use one socket. Each step shows one packet in a UDP datagram at the sending link. Packet numbers and frame contents are decoded at endpoints. The route and private site are illustrative.

[QUIC transport · RFC 9000](<https://www.rfc-editor.org/rfc/rfc9000.html>) · [TLS in QUIC · RFC 9001](<https://www.rfc-editor.org/rfc/rfc9001.html>) · [HTTP/3 · RFC 9114](<https://www.rfc-editor.org/rfc/rfc9114.html>) · [Alternative services · RFC 7838](<https://www.rfc-editor.org/rfc/rfc7838.html>) · [HTTP caching · RFC 9111](<https://www.rfc-editor.org/rfc/rfc9111.html>)

### 14 · Bring a fibre router online

You power up a fibre router. Before the PC can reach the provider over IPv6, the router needs a network of its own.

The provider routes a /56 to the home. The PC used one address from a /64 inside it and received the answer without address translation.

**Starting conditions and scope**  
Example PPPoE line. Optical registration, subscriber authentication, IPv6CP and link-local address checks have completed. The optical span is one logical PPP link. Kea and the broadband gateway share a server LAN. DUID labels abbreviate device identifiers.

[DHCPv6 and prefix delegation · RFC 9915](<https://www.rfc-editor.org/rfc/rfc9915>) · [Home IPv6 routers · RFC 7084](<https://www.rfc-editor.org/rfc/rfc7084>) · [PPPoE · RFC 2516](<https://www.rfc-editor.org/rfc/rfc2516>) · [IPv6 over PPP · RFC 5072](<https://www.rfc-editor.org/rfc/rfc5072>) · [Neighbor Discovery · RFC 4861](<https://www.rfc-editor.org/rfc/rfc4861>) · [Address autoconfiguration · RFC 4862](<https://www.rfc-editor.org/rfc/rfc4862>) · [ICMPv6 echo · RFC 4443](<https://www.rfc-editor.org/rfc/rfc4443>)

### 15 · Upload a file over a private WAN

You drop a small inventory file into your company portal. The browser sends it from a branch to a private application in Warsaw.

The browser shows a completed upload after the file server confirms a stable write. The browser talks to a proxy, the proxy talks to the pod, and the pod writes to a private file share.

**Starting conditions and scope**  
Example Layer 3 Partner Interconnect using the Atlas branch routes. DNS, neighbour discovery, BGP, sign-in, both HTTPS sessions and the NFSv3 mount are ready. The cloud circuit and attachment are logical boundaries. The MPLS core uses one transit router and uniform TTL. Routes, labels and sizes are illustrative. Intermediate pure ACKs are omitted.

[Google Cloud · Partner Interconnect](<https://docs.cloud.google.com/network-connectivity/docs/interconnect/concepts/partner-overview>) · [Google Cloud · Internal Application Load Balancer](<https://docs.cloud.google.com/load-balancing/docs/l7-internal>) · [Google Cloud · Filestore](<https://docs.cloud.google.com/filestore/docs/overview>) · [MPLS hop limits · RFC 3443](<https://datatracker.ietf.org/doc/html/rfc3443>) · [IP VPNs over MPLS · RFC 4364](<https://datatracker.ietf.org/doc/html/rfc4364>) · [NFSv3 stable writes · RFC 1813](<https://datatracker.ietf.org/doc/html/rfc1813>) · [HTTP semantics · RFC 9110](<https://datatracker.ietf.org/doc/html/rfc9110>)

### 16 · Keep a download alive after a cut

You download the test page and disable direct peering mid-transfer. Can the same connection survive a change of route?

Transit adds two routers and one AS to the direct route. The client receives the full page on its original connection. A longer outage could exceed the application timeout.

**Starting conditions and scope**  
The IPv4 lab verified both routes with separate requests. This example keeps one connection open with a longer client timeout. DNS and ARP are warm, BGP is up and four-octet ASNs are negotiated. Packet timing, segmentation and retries are illustrative.

[FRRouting 8.4 · BGP selection and link failure](<https://docs.frrouting.org/en/stable-8.4/bgp.html>) · [BGP route replacement and hold timers · RFC 4271](<https://www.rfc-editor.org/rfc/rfc4271.html>) · [Four-octet AS numbers · RFC 6793](<https://www.rfc-editor.org/rfc/rfc6793.html>) · [TCP acknowledgements and close · RFC 9293](<https://www.rfc-editor.org/rfc/rfc9293.html>) · [Retransmission timer · RFC 6298](<https://www.rfc-editor.org/rfc/rfc6298.html>)

### 17 · Look up a name twice

You ask your laptop for the IPv6 address of www.atlas.example. Follow two referrals to an authoritative answer, then repeat the same question.

The resolver needed eight packets to answer the first lookup and just two for the second. The fresh result is still usable for 255 seconds.

**Starting conditions and scope**  
A private lab root delegates the reserved .example zone. All five actors share an Ethernet subnet with known MAC addresses. The resolver uses name minimisation and classic UDP DNS. We show one nameserver per zone and omit DNSSEC. The repeat bypasses local caching.

[Resolvers and delegation · RFC 1034](<https://www.rfc-editor.org/rfc/rfc1034.html>) · [DNS messages · RFC 1035](<https://www.rfc-editor.org/rfc/rfc1035.html>) · [Query name minimisation · RFC 9156](<https://www.rfc-editor.org/rfc/rfc9156.html>) · [Referral glue · RFC 9471](<https://www.rfc-editor.org/rfc/rfc9471.html>)

### 18 · Join an IPv4 game over IPv6

You click Join on an IPv4-only game. The router has just come online with IPv6 access. It finds the provider’s shared IPv4 gateway just before the game sends its first packet.

Your first move appeared in the server’s world update. Encapsulation carried IPv4 across the provider’s IPv6 network. The AFTR alone translated addresses and ports.

**Starting conditions and scope**  
Example DS-Lite access. The PC has a lease and knows the gateway MAC. The lobby supplied the server IP. The router already knows its on-link resolver. One logical tunnel spans the ISP. The test game server sits on the AFTR’s IPv4 LAN. Game messages are invented and unencrypted.

[Dual-Stack Lite · RFC 6333](<https://www.rfc-editor.org/rfc/rfc6333>) · [AFTR discovery · RFC 6334](<https://www.rfc-editor.org/rfc/rfc6334>) · [IPv6 tunnels · RFC 2473](<https://www.rfc-editor.org/rfc/rfc2473>) · [UDP translation · RFC 4787](<https://www.rfc-editor.org/rfc/rfc4787>) · [DHCPv6 · RFC 9915](<https://www.rfc-editor.org/rfc/rfc9915>)

### 19 · Make a browser audio call

You call Mia from your laptop. The browsers use a shared service to set up the call and then exchange encrypted audio directly.

The call ends after both of you hear speech. The call service handled the invitations and hangup. The peer path carried encrypted audio with visible RTP timing and sequence fields.

**Starting conditions and scope**  
Example WebRTC app with secure WebSockets already open, trusted signalling and completed DNS. The home NAT reuses one UDP mapping. Mia has a reachable IPv4 address. Signalling sizes, ICE values and routes are illustrative. Internet spans show the final Ethernet hop. SDP, DTLS flights, repetitive media, TCP ACKs and teardown are condensed.

[WebRTC overview · RFC 8825](<https://datatracker.ietf.org/doc/html/rfc8825>) · [ICE checks and nomination · RFC 8445](<https://datatracker.ietf.org/doc/html/rfc8445>) · [STUN · RFC 8489](<https://datatracker.ietf.org/doc/html/rfc8489>) · [DTLS roles and fingerprints · RFC 5763](<https://datatracker.ietf.org/doc/html/rfc5763>) · [DTLS-SRTP · RFC 5764](<https://datatracker.ietf.org/doc/html/rfc5764>) · [SRTP and SRTCP · RFC 3711](<https://datatracker.ietf.org/doc/html/rfc3711>) · [Opus over RTP · RFC 7587](<https://datatracker.ietf.org/doc/html/rfc7587>) · [WebRTC security architecture · RFC 8827](<https://datatracker.ietf.org/doc/html/rfc8827>)

### 20 · Rescue a stalled IPv6 upload

You upload a file over HTTPS. The last large packet hits a link with a smaller maximum transmission unit (MTU). How can the upload finish without starting over?

The client learned a smaller path limit. Two TCP segments carried the same TLS record, the server stored the file and the client received HTTP 201. The forward and return paths can have different size limits.

**Starting conditions and scope**  
The metro lab tested a 1,400-byte link at C with ICMPv6 Echo. This example uses that topology for an HTTP PUT. Neighbours, TCP and TLS 1.3 are ready. The new bottleneck affects the last record. Assume no IPv6 extension headers or TCP options on data, a 1,440-byte peer MSS and unpadded AES-128-GCM records.

[Path MTU discovery · RFC 8201](<https://www.rfc-editor.org/rfc/rfc8201.html>) · [ICMPv6 Packet Too Big · RFC 4443](<https://www.rfc-editor.org/rfc/rfc4443.html>) · [IPv6 forwarding · RFC 8200](<https://www.rfc-editor.org/rfc/rfc8200.html>) · [TCP segment sizing · RFC 6691](<https://www.rfc-editor.org/rfc/rfc6691.html>) · [TLS 1.3 records · RFC 8446](<https://www.rfc-editor.org/rfc/rfc8446.html>) · [AES-GCM tag length · RFC 5116](<https://www.rfc-editor.org/rfc/rfc5116.html>) · [HTTP PUT and 201 Created · RFC 9110](<https://www.rfc-editor.org/rfc/rfc9110.html>)
