"""Original network stencil library. Local coordinates span 96 by 72 units."""
from html import escape

def path(d,fill='none',stroke='none',sw=2):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
def rect(x,y,w,h,fill,r=1):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>'
def oval(x,y,rx,ry,c):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{c}"/>'
def line(d,c='white',w=3):return path(d,'none',c,w)
def use(name):return f'url(#nt-{name})'
def grad(k,colors,vert=False):
    axis='x2="0" y2="1"' if vert else 'x2="1" y2=".2"'
    return f'<linearGradient id="nt-{k}" {axis}>'+''.join(f'<stop offset="{i/(len(colors)-1)}" stop-color="{c}"/>' for i,c in enumerate(colors))+'</linearGradient>'

palettes={
 'blue':('#65c6fa','#167dc1','#0a5593','#07385f'),
 'navy':('#559ed9','#2763a2','#194479','#123353'),
 'teal':('#60d4cc','#138f91','#096972','#064453'),
 'slate':('#a3bed0','#577998','#365978','#203c5a'),
 'violet':('#ae9ee9','#7862be','#53459a','#39306d'),
 'gold':('#ffc785','#f5893a','#c3561c','#8d3916'),
 'red':('#ffb193','#e76748','#b93725','#7e2a20')
}
defs=''
for k,(a,b,c,d) in palettes.items():
    defs+=grad(k,[c,b,c,d])+grad(k+'Top',[a,b],True)+grad(k+'Face',[b,c],True)
def cylinder(k,rx=44,ry=18,top=21,bottom=50):
    a,b,c,d=palettes[k]
    return (path(f'M{48-rx} {top}v{bottom-top}a{rx} {ry} 0 0 0 {rx*2} 0V{top}Z',use(k),d,1.8)
        +oval(48,top,rx,ry,d)+oval(48,top,rx-1,ry-1,use(k+'Top'))
        +path(f'M{49-rx} {top}a{rx-1} {ry-1} 0 0 0 {rx*2-2} 0','none',a,1.8))
arrows=path('M44 19L29 12L35 9L17 10L20 18L25 15L39 22ZM52 23L67 30L61 33L79 32L76 24L71 27L57 20ZM75 10L58 17L54 14L51 22L69 21L63 19L80 12ZM21 32L38 25L42 28L45 20L27 21L33 23L16 30Z','white')
def router(k):
    return cylinder(k)+arrows+rect(30,48,36,8,'#042d4f',2)+''.join(rect(i,50,5,4,c)for i,c in [(33,'#67f6d4'),(41,'#89dafa'),(49,'#ffd188'),(57,'#5988a0')])
def chassis(k,top=14,height=26,depth=16):
    a,b,c,d=palettes[k];y=top+depth
    return (path(f'M3 {y}l14 -{depth}h76L79 {y}Z',use(k+'Top'),d,1.6)+
      path(f'M79 {y}l14 -{depth}v{height}L79 {y+height}Z',d,d)+
      path(f'M3 {y}h76v{height}H3Z',use(k+'Face'),d,1.6)+line(f'M5 {y+1}h73',a,1.5))
def ports(x,y,num=7):
    return ''.join(rect(x+i*9,y,7,9,'#0b2d42')+rect(x+1+i*9,y+1,5,2,'#83deec') for i in range(num))
def switch(k='teal'):
    return chassis(k)+ports(9,39)+path('M26 21H56L60 17L70 20L56 24L57 22H26ZM65 25H37L39 23L24 26L34 29L36 27H65Z','white')
def rack(k,stack=3):
    a,b,c,d=palettes[k]
    return ''.join(path(f'M13 {y}l11 -7h59l-11 7Z',a,d,1.5)+path(f'M72 {y}l11 -7v15l-11 7Z',d,d)+
      rect(12,y,61,16,use(k+'Face'),2)+rect(18,y+5,28,5,d)+rect(53,y+6,5,4,'#67ffd3')+rect(61,y+6,5,4,'#b3e8fc') for y in range(12,12+stack*20,20))
def tower(k):
    a,b,c,d=palettes[k]
    return (path('M22 11L35 3H74L61 11Z',a,d)+path('M61 11L74 3V59L61 68Z',d,d)+rect(21,10,41,59,use(k+'Face'),2)+
       ''.join(rect(27,y,28,7,d)+rect(30,y+2,15,2,a)+rect(49,y+2,3,3,'#7bfbd7')for y in [16,27,38])+oval(42,56,4,4,'#cbf3ff'))
def database(k):
    return ''.join(cylinder(k,33,11,y,y+14) for y in (43,28,13))
def cloud(k):
    return path('M23 60C-2 60 -3 26 19 25C21 3 55 -4 66 17C78 13 88 23 85 34C99 40 95 60 79 60Z',use(k+'Top'),palettes[k][2],2.5)+line('M16 34Q18 30 25 30Q29 10 46 12','#ffffff99',3)
def shield(k):
    return path('M48 3Q64 12 78 13C78 45 70 58 48 69C26 58 18 45 18 13Q32 12 48 3Z',use(k+'Face'),palettes[k][3])+path('M48 8L24 17Q24 50 48 63Z',palettes[k][1])+line('M34 34L44 44L63 24','white',6)
def screen(k):
    return path('M42 52H54V62H68V67H28V62H42Z','#344e65')+rect(7,6,82,51,'#223b57',5)+rect(12,11,72,39,use(k+'Top'),2)+line('M18 33H30L39 20L48 42L57 27L62 33H77','white',3)
def cabinet():
    return ''.join(f'<g transform="translate({x} 3) scale(.5 1)">'+tower('slate')+'</g>'for x in (20,-6,46))
s={
 'router':router('blue'),'border':router('navy'),'gateway':router('teal'),
 'switch':switch(),'fabric':switch('blue'),'server':tower('slate'),'control':tower('violet'),
 'rack':rack('slate'),'cache':rack('teal'),'site':cabinet(),'db':database('violet'),'storage':database('teal'),
 'security':shield('gold'),'validation':shield('violet'),'monitor':screen('violet'),'client':screen('blue'),
 'cloud':cloud('blue'),'vpn':cloud('teal')+line('M28 46L48 25L68 46Z','white',3)+''.join(oval(x,y,5,5,'white') for x,y in [(28,46),(48,25),(68,46)]),
 'firewall':chassis('red',7,42,12)+line('M4 33H78M4 47H78M28 20V33M55 20V33M16 33V47M42 33V47M67 33V47M28 47V60M55 47V60','#ffe2d7',2.4),
 'optical':chassis('slate',10,35,12)+ports(9,29)+ports(9,42),
 'tower':line('M30 66L48 19L66 66M36 51H60L41 38H55L36 51M29 66H67','#23527c',4)+oval(48,18,6,6,'#0086c7')+line('M35 9Q26 19 35 29M61 9Q70 19 61 29M26 3Q12 19 26 35M70 3Q84 19 70 35','#1587bc',4),
 'mobile':rect(27,2,42,68,'#153e61',7)+rect(31,8,34,51,use('blueTop'),3)+oval(48,64,3,2,'white'),
 'wireless':switch('navy')+line('M16 32V4M76 32V4','#233e61',4),
 'transport':line('M8 36H88','#487a9b',12)+line('M8 36H88','#acdffb',4)+rect(10,21,15,30,'#13496b',2)+rect(71,21,15,30,'#13496b',2),
 'policy':rect(22,4,52,64,use('violetFace'),5)+''.join(line(f'M30 {y}l4 4 7 -8M47 {y}H66','white',3)for y in (20,36,52)),
 'prefix':oval(48,36,32,32,use('blueTop'))+line('M17 36H79M22 20H74M22 52H74M48 5C25 21 25 51 48 67C71 51 71 21 48 5Z','white',2.7),
 'building':path('M7 64H89V69H7ZM13 64V22L46 5V64M51 64V14L83 31V64',use('slateFace'))+''.join(rect(x,y,7,7,'#c6ebff') for x in (21,34,58,71) for y in (32,44,56)),
 'satellite':path('M3 11H31V34H3ZM65 38H93V61H65Z',use('blueTop'),'#124b79')+line('M17 11V34M3 22H31M79 38V61M65 49H93','#d4f2ff',2)+path('M28 38L42 13L67 27L53 52Z',use('slateTop'),'#2c5279')+line('M40 43L27 64M18 38Q21 61 49 55','#226798',5),
 'dish':path('M13 8L79 46Q22 65 13 8Z',use('blueTop'),'#174c6b')+line('M45 47L37 65H62L51 47M45 27L57 8','#294e70',4)+oval(57,8,5,5,'#148bba')
}

roles={}
for shape,keys in {
 'router':'core pe whpe tpnet arelion optimum peer', 'border':'border ixpeer pni', 'gateway':'bng gateway mobilepe ce vrf',
 'switch':'lan nni', 'fabric':'ix split', 'optical':'dwdm olt','transport':'fibre dia sea backhaul private last',
 'control':'rr rs resolver auth root upf cloudgw', 'server':'web compute gpu hosting origin', 'cache':'cache cdn shield',
 'db':'db tld','storage':'storage','site':'dc colo','security':'soc','validation':'rpki ca',
 'tower':'ran','mobile':'mobile','wireless':'ont','client':'home app','monitor':'noc assure','building':'gov uke hq sub bill small',
 'cloud':'wancloud region zone branch lb oti','vpn':'wan l3vpn vpc','satellite':'sat','dish':'dish ground',
 'policy':'standards build order sdwan','prefix':'iana holder rir','rack':'land'
}.items():
    roles.update(dict.fromkeys(keys.split(),shape))

# A display name or a change of equipment must not change the symbol.
overrides={
    'access_fw':'firewall','access_branchce':'firewall','access_dist':'switch',
    'cloud_jupiter':'switch','ix_pni':'transport','ops_patch':'transport',
    'hosting_imap':'server','o_cloud':'cloud','ops_noc':'monitor','o_lookup':'policy',
    'o_filter':'policy','ix_policy':'policy','ops_change':'policy','dns_stub':'client','lab_ix':'fabric'
}
def shape(n):
    if n['id'].startswith('build_'):return 'policy'
    if n['g']=='econ':return 'building'
    return overrides.get(n['id'],roles[n['icon']])

def compile_stencils(nodes):
    for n in nodes.values():n['stencil']=shape(n)
    return defs+''.join(f'<g id="nticon-{name}" stroke-linejoin="round" stroke-linecap="round">{body}</g>' for name,body in s.items())

