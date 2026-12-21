from design import *
import connections, packets, consolidation
from wiring import route
import sys,html,hashlib
def read(n):return (root/n).read_text()
def j(o):return json.dumps(o,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
s,n,o=grid()
packets.prepare(s)
dev='--draft' in sys.argv
if not dev: assert len(s)==len(layout),set(layout)-s.keys()
icons=json.loads(read('fluent-icons.json'))
roles=[key for key in icons if not key.startswith('ui_')]
srcs=json.loads(read('refs.json'))
refs={i+1:i for i in range(len(srcs))}
ud={v['url']:i for i,v in enumerate(srcs)}
for name,sources in [(k,v['sources']) for k,v in s.items()]+[('transit',networks.SOURCES)]:
    for k,(org,title,url,note) in sources.items():
        assert k not in refs and url.startswith(('https://','http://')),k
        if url not in ud:
            ud[url]=len(srcs)
            srcs.append(dict(org=org,title=title,url=url,note=note,topic=name))
        else:
            rec=srcs[ud[url]]
            if note and note not in rec['note']:rec['note']+=' '+note
        refs[k]=ud[url]
def r(ids):
    for i in ids:
        if i not in refs and not dev:raise ValueError(i)
    return list(dict.fromkeys(refs[i] for i in ids if i in refs))
es=[e for e in edges(s) if (e[0] in n and e[1] in n) or not dev]
ed=connections.build(es,n,r)
nodes={};sect=[]
for key,section in s.items():
    sect.append({k:v for k,v in section.items() if k not in ['sources','edges','nodes','boxes']})
    for id,c,row,t,u,icon,e,body,refs0,*details in section['nodes']:
        assert icon in roles and e in ('example','standard','observed','fact') and refs0,(id,icon)
        x,y=n[id]
        region=next((t for x1,y1,w,h,t,*_ in section['boxes'] if x1<=c<x1+w and y1<=row<y1+h),'')
        nodes[id]=dict(id=id,x=x,y=y,t=t,u=u,icon=icon,e=e,d=body,r=r(refs0),g=key,region=region)
        if details:
            model,=details
            assert isinstance(model,str) and model.strip(),id
            nodes[id]['model']=model
if 'transit' in s:
    nodes['o_atlas']['r']=r(['transit_probe','transit_atlas','transit_trace',400])
packets.enrich(nodes,ed,srcs,refs)
checks=json.loads(read('source-audit.json'))
for source in srcs:
    url=source['url'].partition('#')[0]
    if url in checks:source['check']=checks[url]
    elif not dev:raise ValueError('Missing source receipt '+url)
# The new service roles reuse cells freed by consolidation. Preserve the
# one-cell check on the old source grid and on the complete visible map.
base=[xy for key,xy in n.items() if not key.startswith('net_')]
assert nodes.keys()==n.keys() and len(set(base))==len(base)
nodes,ed=consolidation.publish(nodes,ed)
display,n,o=grid(compact=True)
assert nodes.keys()==n.keys() and len(set(n.values()))==len(nodes)
for section in sect:
    view=display[section['key']]
    section['regions']=view['regions']
    for key,c,row,*_ in view['nodes']:
        node=nodes[key]
        node['x'],node['y']=n[key]
        node['region']=next((t for x,y,w,h,t,*_ in view['boxes'] if x<=c<x+w and y<=row<y+h),'')
es=[[e['a'],e['b']] for e in ed]
print(len(n),'cards',len(es),'links',len(srcs),'unique URLs',len(s),'sections')
wires=route(n,es,o)
for item,line in zip(ed,wires):
    assert all(3<x<W-3 and 3<y<H-3 for x,y in line),line
    item['line']=line
gloss=json.loads(read('glossary.json'))
gloss.update({'AAA':'Authentication, authorisation and accounting','B4':'Basic Bridging BroadBand element in DS-Lite','ASBR':'Autonomous system boundary router','AFTR':'Address Family Transition Router','AMF':'Access and Mobility Management Function','CGN':'Carrier-grade NAT','CGNAT':'Carrier-grade network address translation','CU':'Central unit','DNN':'Data network name','DU':'Distributed unit','ECMP':'Equal-cost multipath','EN-DC':'E-UTRA and NR dual connectivity','EPC':'Evolved Packet Core','FEC':'Forward error correction','FIB':'Forwarding information base','GTP-U':'GPRS Tunnelling Protocol, user plane','IGP':'Interior gateway protocol','IX':'Internet exchange','LAG':'Link aggregation group','LTE':'Long Term Evolution','MTU':'Maximum transmission unit','NR':'New Radio','NSA':'Non-standalone','P':'Provider core router','P-GW':'Packet data network gateway','RD':'Route distinguisher','RIB':'Routing information base','RIS':'Routing Information Service','ROV':'Route origin validation','RR':'Route reflector','RS':'Route server','RT':'Route target','RTR':'RPKI to Router protocol','SA':'Standalone','S-GW':'Serving gateway','SMF':'Session Management Function','SR':'Segment routing','UE':'User equipment','UTP':'Unshielded twisted pair','WDM':'Wavelength division multiplexing','5GC':'5G core network','OCA':'Open Connect Appliance','OSPF':'Open Shortest Path First','XGS-PON':'10-gigabit-capable symmetric passive optical network'})
data=dict(w=W,h=H,sections=sect,nodes=nodes,edges=ed,lib=srcs,gloss=gloss)
from packet_stories import build as packet_stories
data['stories']=packet_stories(nodes,ed)
data['systems']=networks.systems(nodes,data['stories'])
from stencils import compile_stencils
network_defs=compile_stencils(nodes)
ui={k[3:]:v for k,v in icons.items() if k.startswith('ui_')}
symbols='<metadata>'+html.escape(read('fluent-license.txt'))+'</metadata><defs>'+network_defs+''.join(
    '<g id="sym-'+k+'">'+icons[k]+'</g>' for k in roles)+'</defs>'
surface=read('surface.js').replace('/* UI ICONS */',j(ui)).replace('/* MAP CSS */',j(read('map.css')))
player=read('trace.js').replace('/* ROUTE MAP */',read('trace_layout.js')+'\n'+read('trace_map.js'))
script=read('app.js').replace('/* SYSTEMS */',read('systems.js')).replace('/* PLAYER */',player).replace('/* SURFACE */',surface).replace('/* INTERACTION */',read('workspace.js'))
content=read('index.html').replace('%%FONTS%%',read('fonts.css')).replace('%%STYLE%%',read('style.css')+read('trace.css')).replace('%%SYMBOLS%%',symbols).replace('%%DATA%%',j(data)).replace('%%APP%%',script)
out=root.parent/'Internet-Atlas.html'
out.write_text(content)
print(out,out.stat().st_size,'bytes',hashlib.sha256(out.read_bytes()).hexdigest()[:10])
