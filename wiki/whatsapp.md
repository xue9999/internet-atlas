# Does WhatsApp enter Meta AS32934?

**Yes in this example.** Choose **Networks → Watch the handoff to Meta**. [Hop 8](../output/verification/trace-handoff.png) highlights Arelion AS1299 → Meta AS32934. Press **→** to reach WhatsApp. Orange AS5617 is the access network. The transit path is inferred.

## What supports this route?

[Map references](../src/networks.py) are numbered in the [export](../output/verification/exports/Atlas-data.json). [Look up a number](index.md).

- Meta lists WhatsApp (#933). Its proxy guide identifies `g.whatsapp.net` (#935).
- DNS returned an address in `2a03:2880:f32e::/48` on 21 December 2026 at 09:10 UTC (#939).
- On 19 December at 08:00 UTC, all 327 sampled advertisements for that prefix ended at Meta, 96 via Arelion (#940). Orange’s prefix appears separately in #641. These snapshots cannot establish the phone’s actual path or exchange. Meta’s presence at TPIX does not imply traversal.

## Who can read the message?

In [`whatsapp-5g`](../src/traces/mobile.py), packet 1 ends at `net_chat`. WhatsApp terminates the outer channel and forwards the still-encrypted copy to the linked desktop over a separate connection in packet 5 (#936–937). Packet 9 reports delivery. Reading happens separately.

[Stories](stories.md) · [Evidence](evidence.md)
