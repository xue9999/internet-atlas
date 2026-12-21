"""Resolve packet examples against the published graph without inventing map wires."""
from collections import defaultdict
from importlib import import_module

MODULES = ('mobile','vpn','iot','television','browsing','broadband','services','operations')

def bind(stories,edges):
    lookup=defaultdict(list)
    for i,e in enumerate(edges):
        if e['k'] not in ('admin','business'):
            lookup[frozenset((e['a'],e['b']))].append(i)
    for scenario in stories:
        for packet in scenario['packets']:
            links=[]
            for hop in packet['hops']:
                a,b=(scenario['nodes'][k][1] for k in hop[:2])
                choices=lookup[frozenset((a,b))]
                # A packet can be a response on a directed control dependency.
                # Preserve the actual orientation in the hop, never infer a
                # reverse forwarding route or create a missing adjacency.
                if len(choices)>1:
                    headers=' '.join(hop[2:6]).lower()
                    if {a,b}=={'access_ce','o_pe'}:
                        selected='hq.vpn' if '210' in hop[2] else 'hq.internet'
                        choices=[i for i in choices if edges[i]['id']==selected]
                    elif {a,b}=={'access_ont','o_bng'}:
                        selected='fixed.pd' if 'ia_pd' in headers or 'dhcpv6' in headers else None
                        choices=[i for i in choices if edges[i]['id']==selected]
                    else:
                        if a.startswith('metro_'):
                            preferred='physical'
                        elif a.startswith('lab_'):
                            preferred='control' if 'bgp' in hop[5].lower() else 'data'
                        elif {a,b}=={'access_home','access_ont'}:
                            preferred='control' if any(t in headers for t in ('solicitation','advertisement','icmpv6 type 13')) else 'data'
                        elif a.startswith('mob_'):
                            preferred='control' if any(t in headers for t in ('rrc','srb','nas ·','x2-c','prach','random access response')) else 'data'
                        else:
                            preferred='control' if 'dhcp' in headers else 'data'
                        choices=[i for i in choices if edges[i]['k']==preferred]
                links.append(choices[0] if len(choices)==1 else -1)
            packet['links']=links
    return stories

def build(nodes,edges):
    from trace_checks import validate
    by_topic=[import_module('traces.'+name).stories() for name in MODULES]
    # Lead with the four everyday examples, then alternate subject areas.
    stories=[topic[i] for i in range(max(map(len,by_topic))) for topic in by_topic if i<len(topic)]
    bind(stories,edges)
    print('Packet stories',validate(stories,nodes,edges))
    return stories
