# Internet Atlas

[**Download the offline Atlas**](https://github.com/xue9999/internet-atlas/releases/latest/download/Internet-Atlas.html) · [Wiki](wiki/index.md) · [A0 PDF](Internet-Atlas-A0.pdf) · [SVG](Internet-Atlas.svg) · [Full project](https://github.com/xue9999/internet-atlas/releases/latest)

Open `Internet-Atlas.html` in a browser. The map and Packet Stories work offline. Following an external citation requires a connection.

Choose **Networks → Watch the handoff to Meta**. The orange arrow shows where an encrypted WhatsApp message enters Meta AS32934. Press **→** to follow it to the service. [Why this path is inferred](wiki/whatsapp.md)

![WhatsApp handoff from Arelion AS1299 to Meta AS32934, with the packet inspector open](output/verification/trace-handoff.png)

In [Packet Stories](wiki/stories.md), select **AS handoff** to jump to a crossing or search by ASN. Try **AS151847** and open packet 15 to see the [email example](output/verification/trace-mail.png).

Explore [regions](wiki/regions.md) and [operators](wiki/networks.md). Open **References** on a map item for supporting evidence.

To verify a checkout or extracted project with Python 3.12, run `python3 -I -B tools/verify.py --rebuild`. See [how to edit and release](wiki/build.md).
