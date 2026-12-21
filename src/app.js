'use strict';
const $=q=>document.querySelector(q), $$=q=>Array.from(document.querySelectorAll(q)), D=JSON.parse($('#data').textContent);
const N=D.nodes,E=D.edges,G=Object.fromEntries(D.sections.map(s=>[s.key,s])),L=D.lib, arr=Object.values(N);
// The visible graph is indexed by role. These lookups keep individual
// implementations and route choices available to search and the inspector.
const originalItems=Object.fromEntries(arr.flatMap(n=>(n.members||[n]).map(m=>[m.id,m])));
const fields=v=>[v.t,v.u,v.model,v.region,v.id,v.d,...(v.alias||[]),...(v.headers||[])].join(' ');
const nodeText=n=>[fields(n),systemOf.has(n.id)?networkName(systemOf.get(n.id)):'',G[n.g].title,...(n.members||[]).map(m=>fields(m)+' '+G[m.g].title),...(n.internal||[]).map(fields)].join(' ');
const box=$('#space'),map=$('#map'),world=$('#world'),tip=$('#tip'),panel=$('#panel'),inside=$('#inside'),topbar=$('#top'),mini=$('#overview');
const esc=v=>String(v??'').replace(/[<>&"']/g,x=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;',"'":'&#39;'}[x]));
const clip=(v,l,h)=>Math.max(l,Math.min(v,h)),fmt=x=>String(x).padStart(3,'0'),letter=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/ł/g,'l');
/* SURFACE */
/* SYSTEMS */
const markerKinds=['control','business','admin'];
const R=(x,y,w,h,r,fill,extra='')=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+r+'" fill="'+fill+'" '+extra+'/>';
const T=(x,y,size,txt,c,cls='',max=0,more='')=>'<text x="'+x+'" y="'+y+'" fill="'+c+'" class="'+cls+'" font-size="'+size+'" '+(max?' data-limit="'+max+'" ':'')+more+'>'+esc(txt)+'</text>';
const group=(key,inner)=>'<g '+key+'>'+inner+'</g>';
const dist=(a,b)=>Math.abs(a[0]-b[0])+Math.abs(a[1]-b[1]);
function curve(line){
 let out='M'+line[0].join(' ');
 for(let i=1;i<line.length-1;i++){
  const a=line[i-1],b=line[i],c=line[i+1],r=Math.min(5,dist(a,b)/2,dist(b,c)/2);
  const towards=t=>b.map((v,j)=>v+Math.sign(t[j]-v)*r).join(' ');
  out+='L'+towards(a)+'Q'+b.join(' ')+' '+towards(c)
 }
 return out+'L'+line.at(-1).join(' ')
}
const neighbor=Object.fromEntries(arr.map(n=>[n.id,[]]));
const nodeIndex=new Map(),edgesIndex=new Map();
function mapKey(){
 const [x,t,w,h]=G.lab.rect, right=G.econ.rect, y=t+h+46, size=G.build.rect[1]+G.build.rect[3]-y,
       dark='#183952',mid='#34556f',pale='#cedeea';
 let s=R(x,y,w,size,24,'#f8fbfd','stroke="'+pale+'" stroke-width="2"')+
       T(x+42,y+63,42,'Reading the connections',dark,'heading')+
       T(x+w-42,y+57,24,'INTERNET ATLAS    /    ORANGE POLSKA',mid,'kicker',0,'text-anchor="end"');
 const entries=[...Object.values(kinds),['Proposed link',mid,'26 9']];
 entries.forEach(([label,c,d],i)=>{
  let u=x+50+(w-70)/5*(i%5),v=y+127+67*Math.floor(i/5);
  s+='<path d="M'+u+' '+v+'h103" fill="none" stroke="'+c+'" stroke-linecap="round" stroke-width="7" stroke-dasharray="'+(d||'none')+'"/>'+T(u+125,v+12,32,label,c,'n-title',(w-70)/5-152);
 });
 s+=T(x+42,y+271,31,'Solid inner boxes with filled labels mark autonomous systems. Dashed boxes group related functions.',mid,'',w-90)+
    T(x+42,y+325,31,'Wires join only at a symbol. Arrows indicate control, dependency or payment direction. Paths may be asymmetric.',mid,'',w-90);
 const [a,,b]=right;
 s+=R(a,y,b,size,24,'#f8fbfd','stroke="'+pale+'" stroke-width="2"')+
   T(a+42,y+63,42,'Reading the symbols',dark,'heading')+
   T(a+b-42,y+57,24,'21 DEC 2026',mid,'kicker',0,'text-anchor="end"');
 Object.values(quality).forEach(([name,c,bg,glyph],i)=>{
  let u=a+42+i*(b-66)/4;
  s+=R(u,y+100,(b-138)/4,73,14,bg)+T(u+24,y+148,32,glyph+'   '+name,c,'n-title',(b-138)/4-45);
 });
 s+=T(a+42,y+223,30,'Labels name the function. Hover or select a symbol in the interactive map for models and specifications.',mid,'',b-84)+
    T(a+42,y+274,30,'One symbol can cover several models or sites. Packet Stories show how traffic moves between them.',mid,'',b-84)+
    T(a+42,y+325,30,'The markers distinguish documented features, measurements, standards and design examples.',mid,'',b-84);
 return s
}

function draw(){
 let regions='',w='',cards='',labels='',marks='<defs>',miniG='',occupied=[];
 for(const k of markerKinds)marks+='<marker id="arrow-'+k+'" viewBox="0 0 12 12" refX="10.8" refY="6" markerWidth="12" markerHeight="12" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0 0L12 6 0 12L3 6Z" fill="'+kinds[k][1]+'"/></marker>';
 marks+='</defs>';
 for(const g of D.sections){
  const [x,y,a,b]=g.rect, ink=g.ink,or=g.key==='orange', click='data-area="'+g.key+'"';
  const nodes=arr.filter(n=>n.g===g.key);
  regions+=R(x,y,a,b,8,or?'#fffcf8':'#fbfdff','stroke="'+(or?'#ea873c':ink)+'" stroke-width="'+(or?3.5:2)+'" stroke-opacity="'+(or?1:.6)+'"');
  const title=R(x+11,y+4,Math.min(a-190,1970),72,6,'transparent')+
    R(x+26,y+16,56,48,4,or?'#ed670b':ink)+T(x+54,y+49,25,g.num,'white','kicker',0,'text-anchor="middle" font-weight="600"')+
    T(x+102,y+54,42,g.title,or?'#98400c':'#23364b','heading',a-330)+
    T(x+a-30,y+49,22,nodes.length+' elements','#4a5565','section-count',0,'text-anchor="end"');
  regions+=group(click,title);
  const sx=x+106+Math.min(1260,Math.ceil(g.title.length*23)+54),sWidth=Math.min(x+a-230,x+1950)-sx;
  if(sWidth>210)regions+=T(sx,y+49,23,g.subtitle,'#515964','section-sub',sWidth);
  occupied.push([x,y,1990,77],[x+a-190,y,190,70]);
  for(const [u,v,width,height,title,type,tw] of g.regions){
   const as=type==='as', asn=as&&Number(title.match(/^AS(\d+)/)?.[1]),net=systems.get(asn);
   const ac=net?.ink||(as?(or?'#b34c0d':ink):'#5a6472');
   const tint=net?net.ink+'12':or?'#fff7ed':g.bg;
   const tag=net?'asTag featuredAS':'asTag';
   regions+=R(u,v,width,height,6,as?tint:'#f4f8fc','stroke="'+(as?ac:'#8b97a7')+'" stroke-opacity="'+(as?.95:.85)+'" stroke-width="'+(as?2.7:1.75)+'" '+(as?'':'stroke-dasharray="10 7"'));
   if(as){
    const peers=net&&nodes.filter(n=>n.region===title);
    const focus=net&&(peers.find(n=>n.id===net.focus)||peers[0]);
    regions+=R(u+12,v+4,tw+3,32,4,ac,'class="'+tag+'" data-asn="'+asn+'"'+(focus?' data-focus="'+focus.id+'"':''))
   }
   regions+=T(u+22,v+27,22,title,as?'#fff':ac,as?tag:'regionTag',tw-16);
   occupied.push([u+8,v,tw+12,39])
  }
  miniG+=R(x,y,a,b,62,or?'#fff0d9':'#eff3f9');
  for(const n of nodes)miniG+=R(n.x-124,n.y-58,248,116,24,or?'#eea265':'#bbc8d8');
 }
 regions+=mapKey();
 for(const n of arr){
  let face=R(-128,-64,256,132,7,'transparent','class="base"');
  face+=R(-46,-58,92,76,3,'transparent','class="hit"')+R(-126,16,252,44,1,'transparent','class="hit"');
  face+='<use class="icon" href="#nticon-'+n.stencil+'" transform="translate(-48 -58)"/>';
  face+=T(0,37,26,oneLine(n.t),'#172e46','n-title',246,'text-anchor="middle"')+T(0,58,18,oneLine(n.u),'#44596e','n-sub',248,'text-anchor="middle"');
  face+=group('class="marker"',symbol(n.e,56,-47,1.1,quality[n.e][1]));
  cards+=group('class="node" data-node="'+n.id+'" aria-label="'+esc(n.t+' · '+n.u)+'" role="button" tabindex="-1" transform="translate('+n.x+' '+n.y+')"',face);
  occupied.push([n.x-130,n.y+12,260,55],[n.x-66,n.y-63,132,75])
 }

 // The router reserves the entire text envelope. Extend the horizontal
 // leads across that clear envelope to the sides of each physical stencil.
 const reach={server:27,control:27,mobile:22,security:31,validation:31,db:34,storage:34,policy:26,prefix:32,rack:35,cache:35,tower:13,monitor:41,client:41,site:36,building:35,dish:29,transport:39,satellite:32};
 function terminate(point,id){
  const n=N[id], [x,y]=point;
  if(Math.abs(x-n.x)===128){
   const side=Math.sign(x-n.x),k=n.stencil;
   let r=reach[k]||44;
   if(k==='tower')r=y<n.y-20?27:12;
   if(k==='switch'||k==='fabric'||k==='optical')r=side===1?44:43;
   if(k==='server'||k==='control')r=26;
   if(k==='rack'||k==='cache')r=side===1?31:35;
   return [n.x+side*r,y]
  }
  if(y<n.y){
   const top={switch:14,fabric:14,optical:10,monitor:6,client:6,transport:30,building:12,cloud:7,vpn:7,policy:4};
   return [x,n.y-58+(top[n.stencil]||3)]
  }
  if(y>n.y)return [x,n.y+64];
  return point
 }
 const runs=E.map(v=>v.line.map((pt,j)=>j===0?terminate(pt,v.a):j===v.line.length-1?terminate(pt,v.b):pt));
 const seg=[];
 runs.forEach((line,i)=>{for(let j=1;j<line.length;j++){let [x,y]=line[j-1],[u,b]=line[j];seg.push([Math.min(x,u)-4,Math.min(y,b)-4,Math.abs(x-u)+8,Math.abs(y-b)+8,i])}});
 const overlap=([x,y,a,b],[p,q,r,t])=>x<p+r&&x+a>p&&y<q+t&&y+b>q;
 E.forEach((v,i)=>{
  neighbor[v.a].push(i);neighbor[v.b].push(i);
  const [name,col,pattern]=kinds[v.k],dash=pattern||(v.e==="example"&&["physical","data","private"].includes(v.k)?"26 9":""),d=curve(runs[i]),mark=markerKinds.includes(v.k)?'marker-end="url(#arrow-'+v.k+')"'+(v.both?' marker-start="url(#arrow-'+v.k+')"':''):'';
  w+=group('data-ew="'+i+'" data-plane="'+v.k+'" class="wire" fill="none" stroke-linejoin="round"','<path class="casing" d="'+d+'"/><path class="ink" d="'+d+'" stroke="'+col+'" '+(dash?'stroke-dasharray="'+dash+'" ':'')+mark+'/><path class="touch" d="'+d+'"/>');
 });
 const priority=i=>E[i].a.startsWith('metro_')&&E[i].k==='physical'?0:
  ['hq.internet','hq.vpn','hq.fibre','endc.x2c'].includes(E[i].id)||['X2-U','NR setup','N9 roaming','N6 home','Advertise','Re-export','iBGP','eBGP','RADIUS','DHCPv6-PD','PPPoE / PPP','HTTP · UDS','SQL · UDS'].includes(E[i].t)?1:2;
 const order=E.map((_,i)=>i).sort((a,b)=>priority(a)-priority(b)),labelled=new Set();
 const emitLabel=(i,rect,leader='',size=18)=>{
  const v=E[i],col=kinds[v.k][1],[x,y,width,height]=rect;
  occupied.push(rect);labelled.add(i);
  labels+=group('class="wire-label" data-plane="'+v.k+'" data-label="'+i+'"',leader+R(...rect,2,'#fff','stroke="none"')+symbol(v.e,x+10,y+height/2,.65,quality[v.e][1])+T(x+width/2+6,y+height/2+6,size,v.t,col,'',width-20,'text-anchor="middle"'))
 };
 order.forEach(i=>{
  const v=E[i],col=kinds[v.k][1];
  let width=Math.min(220,v.t.length*9.5+30);
  const patch=v.a.startsWith('metro_')&&v.k==='physical';
  const ss=runs[i].slice(1).map((b,j)=>[runs[i][j],b]).sort((a,b)=>dist(...b)-dist(...a));
  // The metro drawing overlays control sessions on parallel cable routes.
  // Place physical IDs on a free side of the bundle, with short leaders
  // back to the exact strand. Do not mask another line with the text box.
  const sides=patch?[0,10,22,34,46,58]:[0];
  const shifts=patch?[0,-.19,.19,-.25,.25,-.28,.28,-.32,.32,-.1,.1]:[0,-.19,.19,-.32,.32,-.1,.1];
  placement: for(const extra of sides)for(const shift of shifts)for(let [[x,y],[u,b]] of ss){
   const horiz=y===b,length=dist([x,y],[u,b]);
   if(length<(horiz?width+9:52))continue;
   if(shift&&length*(.5-Math.abs(shift))<(horiz?width/2+8:17))continue;
   const midX=(x+u)/2+(u-x)*shift;
   const midY=(y+b)/2+(b-y)*shift+(patch&&!horiz?(v.t.includes('0–')?-13:13):0);
   let offsets=[0];
   if(patch){
    if(horiz)offsets=extra?[-extra-12,extra+12]:[0];
    else{
     const pair=E.find(e=>e!==v&&e.a===v.a&&e.b===v.b&&e.k==='physical');
     const side=pair?Math.sign(x-pair.line[0][0])||1:1;
     offsets=[side*(width/2+10+extra)]
    }
   }
   for(const offset of offsets){
    const xx=midX+(horiz?0:offset),yy=midY+(horiz?offset:0),bb=[xx-width/2,yy-12,width,24];
    if(bb[0]<6||bb[1]<6||bb[0]+width>D.w-6||bb[1]+24>D.h-6)continue;
    if(occupied.some(t=>overlap(t,bb))||seg.some(t=>i!==t[4]&&overlap(t,bb)))continue;
    let leader='';
    if(offset){
     const delta=offset-Math.sign(offset)*(horiz?12:width/2);
     const line='M'+midX+' '+midY+(horiz?'v':'h')+delta;
     leader='<path d="'+line+'" stroke="#fff" stroke-width="4"/><path d="'+line+'" stroke="'+col+'" stroke-width="1.7"/><circle cx="'+midX+'" cy="'+midY+'" r="2.7" fill="'+col+'"/>';
    }
    emitLabel(i,bb,leader);break placement
   }
  }
 });
 // Short leaders make closely spaced logical services distinguishable on paper.
 // Work in the local corridor only. Never cover another wire with a label,
 // cross a device, or attach a leader at an intersection.
 const leaders=[];
 for(const i of order){
  if(labelled.has(i))continue;
  const e=E[i],color=kinds[e.k][1],width=Math.min(192,e.t.length*8.6+28),height=22;
  const ss=runs[i].slice(1).map((b,j)=>[runs[i][j],b]).sort((a,b)=>dist(...b)-dist(...a));
  let best=null;
  for(const [[x,y],[u,b]] of ss){
   const length=dist([x,y],[u,b]),horizontal=b===y;
   if(length<40)continue;
   const near=[Math.min(x,u)-265,Math.min(y,b)-140,Math.abs(x-u)+530,Math.abs(y-b)+280];
   const taken=occupied.filter(r=>overlap(near,r)),lines=seg.filter(r=>overlap(near,r)),stems=leaders.filter(r=>overlap(near,r));
   const span=(horizontal?height:width)/2;
   for(const shift of [0,-.18,.18,-.2,.2,-.3,.3,-.4,.4,-.08,.08,-.24,.24,-.35,.35,-.45,.45]){
    if(length*(.5-Math.abs(shift))<17)continue;
    const px=x+(u-x)*(.5+shift),py=y+(b-y)*(.5+shift);
    if(lines.some(r=>r[4]!==i&&overlap([px-4,py-4,8,8],r)))continue;
    for(const sign of [-1,1])for(const offset of [7,11,16,22,28,34,40,47,54,62,70,78]){
     // The NR signalling and payload labels share a narrow slot between
     // two fronthaul leads. Stagger them along the same radio span.
     const bias=e.t==='NR setup'?-.16:e.t==='NR-Uu'?.16:0;
     const distance=offset+Math.abs(shift-bias)*28+(e.id==='hq.fibre'&&sign<0?65:0);
     if(best&&distance>=best.score)break;
     const dx=horizontal?0:sign,dy=horizontal?sign:0;
     const box=[px+dx*(offset+span)-width/2,py+dy*(offset+span)-height/2,width,height];
     if(box[0]<6||box[1]<6||box[0]+width>D.w-6||box[1]+height>D.h-6)continue;
     const bar=[px+Math.min(0,dx*offset)-2,py+Math.min(0,dy*offset)-2,4+Math.abs(dx*offset),4+Math.abs(dy*offset)];
     if(taken.some(r=>overlap(r,box)||overlap(r,bar))||lines.some(r=>overlap(r,box))||stems.some(r=>overlap(r,box)||overlap(r,bar)))continue;
     const crossings=lines.filter(r=>r[4]!==i&&overlap(r,bar)).length,score=distance+crossings*18;
     if(crossings>(priority(i)===1?4:3)||best&&best.score<=score)continue;
     best={score,box,bar,px,py,cmd:'M'+px+' '+py+'l'+(dx*offset)+' '+(dy*offset)}
    }
   }
  }
  if(best){
   const {box,bar,px,py,cmd}=best;
   leaders.push(bar);
   emitLabel(i,box,'<path d="'+cmd+'" stroke="#fff" stroke-width="4"/><path d="'+cmd+'" stroke="'+color+'" stroke-width="1.7"/><circle cx="'+px+'" cy="'+py+'" r="2.7" fill="'+color+'"/>',16)
  }
 }
 world.innerHTML=marks+'<g>'+regions+'</g><g>'+w+'</g><g class="labels">'+labels+'</g><g>'+cards+'</g>';
 $$('.node').forEach(el=>nodeIndex.set(el.dataset.node,el));$$('.wire').forEach(el=>edgesIndex.set(+el.dataset.ew,el));
 mini.innerHTML='<svg viewBox="0 0 '+D.w+' '+D.h+'">'+miniG+R(0,0,10,10,40,'#0f6cbd14','stroke="#0f6cbd" stroke-width="95" id="viewport"')+'</svg>';
}
draw();
function adjust(){
 const view=map.getAttribute('viewBox');
 map.setAttribute('viewBox','0 0 '+box.clientWidth+' '+box.clientHeight);
 const previous=world.getAttribute('class')||'';world.classList.remove('overview','compact','far','hideLabels','hideBadges');
 const all=$$('[data-limit]');
 const sizes=[];
 for(const text of all){
  if(!text.matches('.n-title,.n-sub,.wrapName'))continue;
  const natural=text.getComputedTextLength(),target=Number(text.dataset.limit);
  if(natural>target*1.07){
   const minimum=text.matches('.n-sub')?14.5:text.matches('.wrapName')?22:17.5;
   sizes.push([text,Math.max(minimum,Math.round(Number(text.getAttribute('font-size'))*target/natural*1.06))]);
  }
 }
 for(const [text,px]of sizes)text.setAttribute('font-size',px);
 let change=[];for(const label of all){let m=+label.dataset.limit;const width=label.getComputedTextLength();if(width>m*.80)change.push([label,Math.min(width,m)])}
 for(let [l,m] of change){l.setAttribute('textLength',m);l.setAttribute('lengthAdjust','spacingAndGlyphs')}
 world.setAttribute('class',previous);map.setAttribute('viewBox',view)
}
let cx=0,cy=0,z=.6,sel=null,selEdge=-1,queued=false,viewKind='orange',sectionActive='',historyView=[];
const dim=()=>[box.clientWidth||1,box.clientHeight||1],minimum=()=>Math.min(box.clientWidth/D.w,box.clientHeight/D.h)*.92;
const narrowPanel=()=>innerWidth<=760&&!panel.hidden;
function refresh(){
 let [w,h]=dim();z=clip(z,minimum(),3.4);
 cx=clip(cx,Math.min(D.w/2,w/z*.38),Math.max(D.w/2,D.w-w/z*.38));cy=clip(cy,Math.min(D.h/2,h/z*.38),narrowPanel()?D.h+h/z*.24:Math.max(D.h/2,D.h-h/z*.38));
 const v=[cx-w/2/z,cy-h/2/z,w/z,h/z];
 map.setAttribute('viewBox',v.join(' '));
 ['x','y','width','height'].forEach((a,i)=>$('#viewport').setAttribute(a,v[i]));
 $('#percent').textContent=Math.round(z*100)+'%';
 world.classList.toggle('compact',z<.62);
 world.classList.toggle('overview',z<.36);
 world.classList.toggle('far',z<.21);
 mini.hidden=z<=minimum()*1.08||!showMini;queued=false;
 updateRegion();
}
function request(){if(!queued){queued=true;requestAnimationFrame(refresh)}}
function frame(x,y,w,h,pad=32,maximum=1.35){
 const [a,b]=dim();cx=x+w/2;cy=y+h/2;z=Math.min(maximum,(a-pad)/w,(b-pad)/h);refresh()
}
function zone(k){
 const g=G[k],[x,y,w,h]=g.rect,[a,b]=dim();viewKind=k;hideTip();
 const bottom=innerWidth<=760?20:showMini?(innerWidth>1360?122:108):64;
 z=Math.min(1.35,(a-48)/w,(b-bottom-20)/h);
 cx=x+w/2;cy=y+h/2+(bottom-20)/2/z;
 if(!narrowPanel()&&a<1000&&z<.34&&b>a*.78){
  const cols=a<560?2:a<740?3:4;
  z=Math.max(.42,(a-24)/(cols*354-10));cx=x+(a/2-12)/z;cy=y+(b/2-16)/z
 }
 refresh()
}
function fit(){viewKind='all';frame(0,0,D.w,D.h,8)}
function locate(id,zoom=true){
 const n=N[id];cx=n.x;cy=n.y;viewKind='';if(zoom)z=clip(z,.98,1.5);
 if(narrowPanel())cy+=box.clientHeight*.32/z;
 refresh()
}
function magnify(f,x=box.clientWidth/2,y=box.clientHeight/2){
 const nz=clip(z*f,minimum(),3.4);
 cx+=(x-box.clientWidth/2)*(1/z-1/nz);cy+=(y-box.clientHeight/2)*(1/z-1/nz);z=nz;viewKind='';hideTip();request()
}
function mark(id=null,i=-1){
 if(sel)nodeIndex.get(sel)?.classList.remove('pick');if(selEdge>=0)edgesIndex.get(selEdge)?.classList.remove('pick');sel=id;selEdge=i;
 if(id)nodeIndex.get(id)?.classList.add('pick');if(i>=0)edgesIndex.get(i)?.classList.add('pick')
}
function resetLights(){for(let el of $$('#world .active'))el.classList.remove('active');world.classList.remove('lit');for(const el of $$('.wire-label'))el.style.opacity=''}
function light(ids,links){
 resetLights();world.classList.add('lit');
 ids.forEach(id=>nodeIndex.get(id).classList.add('active'));links.forEach(i=>edgesIndex.get(i).classList.add('active'));
 for(const el of $$('.wire-label'))el.style.opacity=links.includes(+el.dataset.label)?'1':'.22'
}
function pointFrame(ids){
 const xx=ids.map(id=>N[id].x),yy=ids.map(id=>N[id].y);
 const ht=Math.max(...yy)-Math.min(...yy)+300,wi=Math.max(...xx)-Math.min(...xx)+340;
 frame(Math.min(...xx)-170,Math.min(...yy)-150,wi,ht,55,1.15);viewKind='';
 if(narrowPanel()){
  z=Math.max(minimum(),Math.min(z,(box.clientHeight*.35-12)/ht));
  cy=(Math.min(...yy)+Math.max(...yy))/2+box.clientHeight*.325/z;refresh()
 }
}
function linkStack(v,reverse=false){
 if(!v.headers)return '';
 const [wire,atA,atB,note]=v.headers, ends=reverse?[atB,atA]:[atA,atB];
 return '<div class="handoff"><small>'+esc(kinds[v.k][0])+'</small><b>'+esc(wire)+'</b><span>'+esc(ends[0])+' → '+esc(ends[1])+'</span>'+(note?'<p>'+esc(note)+'</p>':'')+'</div>'
}

let hoverTimer,hoverTarget='';
function hideTip(){clearTimeout(hoverTimer);hoverTarget='';tip.hidden=true}
function preview(el,evt){
 let node=el.dataset.node,v=node?N[node]:E[+(el.dataset.ew??el.dataset.label)],key=node||'e'+(el.dataset.ew??el.dataset.label);
 if(hoverTarget===key)return;
 hideTip();hoverTarget=key;
 hoverTimer=setTimeout(()=>{
  let title=node?v.t:v.t+'  ·  '+kinds[v.k][0],sub=node?v.u:N[v.a].t+(v.both?' ↔ ':' → ')+N[v.b].t;
  let para=v.d.split('\n')[0];if(para.length>330)para=para.slice(0,320).replace(/\s+\S*$/,'')+'…';
  const tile=node?deviceIcon(v):markIcon(ico('route'),kinds[v.k][1],'#f2f5f9');
  tip.innerHTML=detailHeading(tile,title,sub).replace(' id="panelTitle"','')+'<p>'+esc(para)+'</p>'+modelDetails(v)+'<div class="row">'+itemBadge(v)+'<span class="meta">Click for details</span></div>';
  tip.hidden=false;
  const rect=node?el.getBoundingClientRect():null;
  const right=rect?rect.right+12:evt.clientX+18,left=(rect?rect.left-12:evt.clientX-18)-tip.offsetWidth;
  tip.style.left=clip(right+tip.offsetWidth<=innerWidth-8?right:left,8,innerWidth-tip.offsetWidth-8)+'px';
  tip.style.top=clip(evt.clientY+18,8,Math.max(8,innerHeight-tip.offsetHeight-12))+'px'
 },230)
}
function modelDetails(n){
 if(!n.model)return '';
 return '<div class="equipment">'+(n.scope==='Documented product capability'?'<small>Example installation</small>':'')+n.model.split('\n').map(line=>'<div>'+esc(line)+'</div>').join('')+'</div>'
}
function itemBadge(n){
 return n.scope==='Documented product capability'?'<span class="meta">Documented product capability</span>':badge(n.e)
}
function detailHeading(mark,title,sub){
 return '<div class="head-title">'+mark+'<div><h2 id="panelTitle">'+esc(title)+'</h2>'+(sub?'<div class="sub">'+esc(sub)+'</div>':'')+'</div></div>'
}
function tabs(links){
 return '<div class="inspectorTabs" role="group" aria-label="Element details"><button data-pane="0" aria-pressed="true">Overview</button><button data-pane="1" aria-pressed="false">Connections <span>'+links+'</span></button></div>'
}
function selectPane(value){
 if(sectionActive!=='node')return;
 for(const el of $$('#top [data-pane]'))el.setAttribute('aria-pressed',String(el.dataset.pane===String(value)));
 for(const el of $$('#inside [data-section]'))el.hidden=el.dataset.section!==String(value);
 inside.scrollTop=0
}
function openView(kind,kicker,title,extra='',heading=''){
 hideTip();
 panel.classList.toggle('storyShelf',kind==='stories');
 panel.classList.toggle('arrive',panel.hidden);sectionActive=kind;panel.hidden=false;
 const prev=historyView.length?'<button data-act="previous" title="Back" aria-label="Back to previous panel">'+ico('arrowLeft')+'</button>':'';
 topbar.innerHTML='<div class="row"><div class="over">'+prev+esc(kicker)+'</div><button data-act="close" title="Close (Esc)" aria-label="Close panel">'+ico('close')+'</button></div>'+(heading||'<h2 id="panelTitle">'+esc(title)+'</h2>')+extra;
 inside.replaceChildren();inside.scrollTop=0;selectTool();
 if(!['node','edge'].includes(kind))mark();
 resetLights();
 refresh()
}
function closeView(){
 const returnFocus=panel.contains(document.activeElement);
 hideTip();panel.hidden=true;sectionActive='';historyView=[];mark();resetLights();selectTool();refresh();
 if(returnFocus)box.focus({preventScroll:true})
}
function rememberView(){
 if(panel.hidden||!sectionActive)return;
 const item={kind:sectionActive,sel,selEdge,query:$('#filter')?.value,choice:$('#choose')?.value,
  expanded:$$('#inside [data-member-id][open],#inside [data-case-id][open]').map(el=>el.dataset.memberId||el.dataset.caseId),
  scroll:inside.scrollTop,tab:$('#top [data-pane][aria-pressed=true]')?.dataset.pane,
  cx,cy,z,viewKind};
 historyView.push(item);if(historyView.length>20)historyView.shift()
}
function goBack(){
 const state=historyView.pop();if(!state)return;
 const {kind:t}=state;
 if(t==='node'){showNode(state.sel,false);selectPane(state.tab||0)}
 else if(t==='edge')showEdge(state.selEdge,false);
 else if(actions[t])actions[t]();
 else{closeView();return}
 if($('#filter')){
  if($('#choose'))$('#choose').value=state.choice;
  $('#filter').value=state.query||'';$('#filter').oninput()
 }
 for(const el of $$('#inside [data-member-id],#inside [data-case-id]'))el.open=state.expanded.includes(el.dataset.memberId||el.dataset.caseId);
 cx=state.cx;cy=state.cy;z=state.z;viewKind=state.viewKind;
 refresh();inside.scrollTop=state.scroll
}
function responseLabel(v){
 const c=v.check;
 return !c?'No archived HTTP check':(c.ok?'Retrieved':'Unconfirmed')+' · '+(c.status?'HTTP '+c.status:'No response')+' · '+c.at.slice(0,10)
}
function refs(ids){
 return ids.map(i=>{
 let v=L[i];return '<a target="_blank" rel="noopener noreferrer" class="link" href="'+esc(v.url)+'"><small>'+fmt(i+1)+'　'+esc(v.org)+ico('open')+'</small><b>'+esc(v.title)+'</b><span>'+esc(v.note)+'</span><span class="httpCheck '+(v.check?.ok?'':'uncertain')+'" title="Status of the link when it was checked.">'+esc(responseLabel(v))+'</span></a>'
 }).join('')
}

function refCard(v){
 const measured=v.e==='observed'&&(v.g==='records'||v.g==='probes');
 const stamp=measured?'<p class="meta">'+(v.g==='probes'?'RIPE Atlas · 19 Dec 2026 · 08:00–08:30 UTC':'RIPE RIS · 19 Dec 2026 · main snapshot at 08:00 UTC')+'</p>':'';
 return badge(v.e)+basisNote(v)+stamp+refs(v.r)
}
function paragraphs(txt){return txt.split(/\n\n+/).map(v=>/^Span →|^(?:\d{1,2}|TTL) +\s*\S.*\n/.test(v)?'<pre>'+esc(v)+'</pre>':'<p>'+esc(v)+'</p>').join('')}
function glossary(keys){return '<dl>'+keys.map(k=>'<dt>'+esc(k)+'</dt><dd>'+esc(D.gloss[k])+'</dd>').join('')+'</dl>'}
function terms(n){
 let m=([n,...(n.members||[])].map(v=>[v.t,v.u,v.model,v.d].join(' ')).join(' ')).match(/[a-zA-Z0-9]+(?:-[a-zA-Z0-9]+)*/g)||[];
 let keys=[...new Set(m.filter(k=>Object.hasOwn(D.gloss,k)))].filter(k=>k!=='P');
 return keys.length?'<details><summary>Terminology  ·  '+keys.length+'</summary>'+glossary(keys)+'</details>':''
}
const entry=(attrs,t,u='',k='')=>'<button class="item" '+attrs+'>'+(k?'<small>'+esc(k)+'</small>':'')+'<b>'+esc(t)+'</b>'+(u?'<span>'+esc(u)+'</span>':'')+'</button>';
const jumpTo=(n,member='')=>'<button class="item withIcon" data-go="'+n.id+'"'+(member?' data-member="'+member+'"':'')+'>' +deviceIcon(n)+'<div><b>'+esc(n.t)+'</b><span>'+esc(n.u)+'</span><span>'+esc(G[n.g].title)+' · '+quality[n.e][0]+'</span></div>'+ico('next','cNext')+'</button>';
function parts(i){
 const e=E[i],a=N[e.a],b=N[e.b],arrow=e.both?' ↔ ':' → ';
 return entry('data-edge="'+i+'"',a.t+arrow+b.t,e.t+'  /  '+quality[e.e][0],kinds[e.k][0])
}
function basisNote(item){
 if(!item.scope&&!item.basis)return '';
 const src=(item.basisRefs||[]).map(i=>'#'+fmt(i+1)).join(' · ');
 return '<div class="note">'+(item.scope?'<strong>'+esc(item.scope)+'</strong>':'')+
  (item.basisEvidence?'<div class="support">'+badge(item.basisEvidence)+'<span>'+src+'</span></div>':'')+
  (item.basis?'<p>'+esc(item.basis)+'</p>':'')+'</div>'
}
function citationsFor(v){
 return '<span class="meta">'+v.r.map(i=>'#'+fmt(i+1)).join(' · ')+'</span>'
}
// Some entries describe aspects of one site or role. Name the distinction
// in the inspector, and keep the original titles available to search.
const aspect={
 fiber_wdh:'Transport and storage',o_hubdc:'Tenant cross-connects',ops_wdh:'Server halls and fire protection',
 hosting_wa1:'Racks and cross-connects',cloud_wa1:'Cloud providers',transit_wa:'Transit carriers',
 probes_zg:'Comparing root servers',transit_anchor:'How the probe works',o_atlas:'Comparing traceroute with BGP',
 records_cent:'Origin and neighbours',o_12743:'Propagation through TPNET',
 o_prefix:'More specific routes',records_tp:'IPv4 announcements',records_tp6:'IPv6 announcements',
 ix_cpop:'Cache platforms',o_21395:'Routing and cache selection',records_cpop:'Content prefixes',
 ix_tpnet:'VLANs and peering',o_net:'Reachable networks',ix_mpls:'Next-hop selection',o_33900:'Address and network identity',
 ix_hardware:'Chassis',ix_lc:'Example line card',ix_optic:'Example optical transceiver',
 hosting_oca:'Appliance hardware and software',o_ocache:'Example placement in an ISP',
 o_ris:'Comparing upstreams',transit_rib:'Path counts and AS repetitions',
 mob_pcf:'Policy decisions',mob_policy:'Enforcing session rules'
};
function memberDetails(n,selected){
 if(!n.members)return '';
 const rows=n.members.map(m=>'<details class="variant" data-member-id="'+m.id+'"'+(m.id===selected?' open':'')+'><summary>'+esc(aspect[m.id]||m.t)+'<span>'+esc(m.u)+'</span></summary>'+modelDetails(m)+paragraphs(m.d)+itemBadge(m)+citationsFor(m)+'</details>');
 return '<div class="variants">'+rows.join('')+'</div>'
}
function wireDetails(wires){
 return (wires||[]).map(v=>'<details class="variant" data-case-id="'+v.id+'"><summary>'+esc(v.t)+'<span>'+esc(originalItems[v.a].t+(v.both?' ↔ ':' → ')+originalItems[v.b].t)+'</span></summary>'+paragraphs(v.d)+linkStack(v)+itemBadge(v)+citationsFor(v)+basisNote(v)+'</details>').join('')
}
function showNode(id,focus=true,member=''){
 const n=N[id];if(!n)return;
 const g=G[n.g],links=neighbor[id];
 openView('node',g.num+'　/　'+(n.region||g.title),n.t,tabs(links.length+(n.internal?.length||0)),detailHeading(deviceIcon(n),n.t,n.u));
 mark(id);if(focus)locate(id);
 const commands='<div class="actions"><button data-locate="'+id+'">'+ico('target')+'Centre</button><button data-region="'+g.key+'">'+ico('grid')+'Region</button>'+(links.length?'<button data-around="'+id+'" aria-pressed="false">'+ico('network')+'Neighbours</button>':'')+'</div>';
 const [intro,...rest]=n.d.split(/\n\n+/);
 inside.innerHTML='<section data-section="0" class="detailsCopy">'+systemLinks(id)+paragraphs(intro)+modelDetails(n)+
 (rest.length?paragraphs(rest.join('\n\n')):'')+memberDetails(n,member)+itemBadge(n)+commands+terms(n)+
 '<details class="references"><summary>References ('+n.r.length+')</summary>'+refCard(n)+
 (n.members||[]).map(m=>'<details><summary>'+esc(aspect[m.id]||m.t)+'</summary>'+itemBadge(m)+citationsFor(m)+basisNote(m)+'</details>').join('')+'</details></section>'+
 '<section data-section="1" hidden><p class="intro">Select a neighbour to open its details, or choose Link to inspect the connection.</p>'+links.map(i=>{
  const v=E[i],other=N[v.a===id?v.b:v.a];
  return '<div class="row adjacent"><button class="item withIcon" data-go="'+other.id+'">'+deviceIcon(other)+'<div><b>'+esc(other.t)+'</b><span>'+esc(v.t+'  ·  '+kinds[v.k][0])+'</span></div></button><button class="chip" data-edge="'+i+'">Link '+ico('next')+'</button></div>'
 }).join('')+(n.internal?'<h3>Within this element</h3>'+wireDetails(n.internal):'')+'</section>'
}

function showEdge(i,focus=true){
 let v=E[i],a=N[v.a],b=N[v.b];openView('edge','Connection   /   '+kinds[v.k][0],v.t);
 mark(null,i);
 light([a.id,b.id],[i]);
 if(focus)pointFrame([a.id,b.id]);
 const memberEnds=v.ends?'<p class="meta">'+esc(originalItems[v.ends[0]].t+(v.both?' ↔ ':' → ')+originalItems[v.ends[1]].t)+'</p>':'';
 inside.innerHTML='<h3>'+esc(a.t)+(v.both?' ↔ ':' → ')+esc(b.t)+'</h3>'+memberEnds+paragraphs(v.d)+linkStack(v)+wireDetails(v.cases)+badge(v.e)+'<div class="actions"><button data-pair="'+i+'">Frame link</button></div><h3>Endpoints</h3>'+jumpTo(a)+jumpTo(b)+'<details class="references"><summary>References ('+v.r.length+')</summary><div class="meta smallcode">'+esc(v.id)+'</div>'+refCard(v)+'</details>'
}
const regionEntry=g=>'<button class="item zone '+(currentRegion===g.key?'current':'')+'" data-region="'+g.key+'">'+markIcon(ico(sectionIcon[g.key]),g.ink,g.bg)+'<div><b>'+esc(g.title)+'</b><span>'+esc(g.subtitle)+'</span></div><em>'+g.num+'</em></button>';
// The numbers refer to positions on the sheet. The menu follows the network from access to applications.
const chapters=[
 ['Access and subscriber sessions',['access','subscriber','mob','sat']],
 ['Transport and routing',['fiber','orange','ix','transit','records','probes']],
 ['Internet services',['dns','cloud','hosting','web']],
 ['Operations and engineering',['ops','econ','build','lab']]
];
function jump(){
 openView('jump','Network map　/　'+D.sections.length+' regions','Regions');
 inside.innerHTML='<div class="actions"><button class="primary" data-act="center">'+ico('target')+'IP core</button><button data-act="fit">'+ico('fit')+'Fit entire atlas</button></div>'+chapters.map(([name,keys])=>'<h3>'+esc(name)+'</h3>'+keys.map(k=>regionEntry(G[k])).join('')).join('')
}
function restrict(action,q,render){
 let filter=$('#filter'),select=$('#choose');
 function update(){let toks=letter(filter.value).trim().split(/\s+/);render(s=>toks.every(t=>letter(s).includes(t)),select?.value||'',toks.join(' '));inside.scrollTop=0}
 filter.value=q;filter.oninput=update;
 filter.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();inside.querySelector('button.ptTile,button.item,a.link')?.click()}};
 if(select)select.onchange=update;update();
 if(innerWidth>760||action==='find')filter.focus({preventScroll:true})
}
const field=(hint,opts='')=>'<div class="query">'+ico('search')+'<input type="search" autocorrect="off" autocomplete="off" class="input" id="filter" placeholder="'+esc(hint)+'" aria-label="'+esc(hint)+'"></div>'+(opts?'<select id="choose" aria-label="Filter results">'+opts+'</select>':'');
const opts=(name)=>'<option value="">'+name+'</option>'+D.sections.map(g=>'<option value="'+g.key+'">'+g.num+'  /  '+esc(g.title)+'</option>').join('');
function count(n,txt='matches'){return '<p class="meta">'+n+' '+txt+'</p>'}
function find(q=''){
 openView('find','Search  /  '+arr.length+' elements','Find on the map',field('Try WhatsApp, AS32934, Vogla, MX304…',opts('All regions')));
 restrict('find',q,(match,g,k)=>{
 let matches=arr.filter(n=>(!g||g===n.g||n.members?.some(m=>m.g===g))&&match(nodeText(n))).sort((a,b)=>Number(match([b.t,b.u,b.model].join(' ')))-Number(match([a.t,a.u,a.model].join(' '))));
 let ed=k?E.map((e,i)=>(!g||N[e.a].g===g||N[e.b].g===g)&&match([fields(e),...(e.cases||[]).map(fields),kinds[e.k][0],N[e.a].t,N[e.b].t].join(' '))?i:-1).filter(i=>i>=0):[];
 inside.innerHTML=count(matches.length+' elements  ·  '+ed.length,'matching links')+(!k&&!g?'<div class="actions"><button data-act="networks">Networks</button><button data-go="mob_vogla">Station 14313</button><button data-go="fiber_wdh">Łazy</button><button data-go="ix_rs1">TPIX RS1</button></div>':'')+matches.map(n=>jumpTo(n,k&&n.members?.find(m=>match(fields(m)))?.id)).join('')+(ed.length?'<h3>Connections</h3>'+ed.map(parts).join(''):'')+(!ed.length&&!matches.length?'<p>Try a shorter name or another region.</p>':'')
 })
}
function stories(query=''){
 openView('stories','Follow a packet　/　'+D.stories.length+' stories','Packet Stories',field('Try WhatsApp, AS5617, VPN, DNS…',opts('All regions')));
 restrict('stories',query,(match,g,k)=>{inside.innerHTML=packetPlayer.shelf(match,g,k)})
}
function help(){
 openView('help','Internet Atlas','Reading the map');
 inside.innerHTML='<p>Start at the Orange Polska backbone. Drag to pan and pinch or scroll to zoom. Select a symbol to explore its equipment, connections and references.</p>'+
 '<div class="actions"><button data-act="jump">Regions</button><button data-act="networks">Networks</button><button data-act="terms">Glossary</button></div>'+
 '<h3>Follow a packet</h3><p>Choose a story, then press Space to play or pause and ← or → to step through the hops. Atlas shows the exchange on the map. Flow spreads out the devices. Select a network to jump to the handoff. About this story explains the assumptions and links to the evidence.</p>'+
 '<div class="actions"><button class="primary" data-act="stories">'+ico('route')+'Packet Stories</button></div>'+
 '<h3>Reading boundaries and links</h3><p>Solid areas with filled labels show autonomous systems. The same network can appear in several places. Dashed boxes group related functions. Wires meet at symbols. A white gap separates crossing lines.</p>'+
 '<p>Layers controls which connections, evidence markers and labels appear. The legend explains each line and marker.</p><div class="actions"><button data-act="legend">Map legend</button></div>'+
 '<h3>Keyboard shortcuts</h3><p>Use /, ⌘K or Ctrl+K to search. Press + or − to zoom and the arrow keys to pan. Press 0 to fit the map, O to return to Orange or Esc to close a panel.</p>'
}
function termsView(){openView('terms','Reference desk','Glossary',field('Find an abbreviation…'));restrict('terms','',match=>{inside.innerHTML=glossary(Object.keys(D.gloss).sort().filter(k=>match(k+' '+D.gloss[k])))})}


function download(name,data,mime){
 const a=document.createElement('a'),url=URL.createObjectURL(new Blob([data],{type:mime}));a.download=name;a.href=url;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),120000)
}
function csv(name,rs){
 let dat=rs.map(row=>row.map(field=>'"'+String(field??'').replace(/^\s*[=+@-]/,m=>"'"+m).replaceAll('"','""')+'"').join(',')).join('\r\n');
 download(name+'.csv','\ufeff'+dat,'text/csv;charset=utf-8')
}
function register(list){
 return (list||[]).map(v=>[v.id,v.a&&v.a+(v.both?' ↔ ':' → ')+v.b,v.t,v.u,v.model,v.d,...(v.headers||[]),quality[v.e][0],v.scope,v.r.map(i=>'#'+fmt(i+1)).join(' ')].filter(Boolean).join(' · ')).join('\n\n')
}
function exportMap(){
 let m=map.cloneNode(true);m.setAttribute('width',D.w);m.setAttribute('height',D.h);m.setAttribute('viewBox','0 0 '+D.w+' '+D.h);
 m.querySelector('#svgstyle').textContent=$('#fonts').textContent+css;
 m.querySelectorAll('.pick,.active,.filtered,.over').forEach(el=>el.classList.remove('pick','active','filtered','over'));
 m.querySelector('#world').removeAttribute('class');
 m.querySelectorAll('.wire-label').forEach(el=>el.removeAttribute('style'));
 m.querySelectorAll('.node').forEach(el=>{let title=document.createElementNS('http://www.w3.org/2000/svg','title');const n=N[el.dataset.node];title.textContent=[n.t,n.u,n.model,n.d,...(n.members||[]).map(m=>[m.t,m.u,m.model].filter(Boolean).join(' · ')),quality[n.e][0],n.scope].filter(Boolean).join('\n');el.prepend(title)});
 m.querySelectorAll('[data-ew]').forEach(el=>{
  const e=E[el.dataset.ew],title=document.createElementNS('http://www.w3.org/2000/svg','title');
  el.setAttribute('data-link-id',e.id);title.textContent=[N[e.a].t+(e.both?' ↔ ':' → ')+N[e.b].t,e.t,e.d,...(e.headers||[]),...(e.cases||[]).map(v=>v.t+' · '+v.d),quality[e.e][0],e.scope].filter(Boolean).join('\n');el.prepend(title)
 });
 download('Internet-Atlas.svg',new XMLSerializer().serializeToString(m),'image/svg+xml;charset=utf-8')
}
function save(){
 openView('save','Portable files','Export the atlas');
 inside.innerHTML=
 entry('data-act="svg"','Vector diagram · SVG',D.w+' × '+D.h+' units, all regions, continuous drawing')+
 entry('data-act="print"','Print the full map','Landscape, A0 preferred. Select Save as PDF for a single vector page.')+
 entry('data-act="export"','Map and Packet Stories · JSON','Map elements, connections, networks, stories, glossary and references')+
 entry('data-act="nodes"','Equipment and services · CSV','Location, evidence status, details and reference IDs')+
 entry('data-act="edges"','Connection register · CSV','Endpoints, signal type, evidence and reference IDs')
}
function normal(zoneId){
 closeView();
 if(zoneId==='all')fit();else zone(zoneId)
}
const actions={
 close:closeView,center:()=>normal('orange'),fit:()=>normal('all'),minus:()=>magnify(.8),plus:()=>magnify(1.25),scale:()=>magnify(1/z),
 find:()=>find(),jump,networks,stories,resetStories:stories,terms:termsView,save,help,
 svg:exportMap,print:()=>window.print(),
 export:()=>{const rest={...D};rest.citationIndex='Each r and basisRefs array is zero-based into lib. Add one for the displayed source number. The main claim uses e. basisEvidence qualifies a separate mechanism or observation.';download('Atlas-data.json',JSON.stringify(rest,null,2),'application/json')},
 nodes:()=>csv('Atlas-elements',[['ID','Region','Group','Title','Subtitle','Evidence','Text','Reference numbers','Scope','Basis','Basis evidence','Basis references','Guest transcript','Member IDs','Member details','Internal connections','Model or implementation'],...arr.map(n=>[n.id,G[n.g].title,n.region,n.t,n.u,quality[n.e][0],n.d,n.r.map(x=>x+1).join(' '),n.scope,n.basis,quality[n.basisEvidence]?.[0],(n.basisRefs||[]).map(x=>x+1).join(' '),n.capture,(n.members||[]).map(m=>m.id).join(' '),register(n.members),register(n.internal),n.model])]),
 edges:()=>csv('Atlas-links',[['From','To','Plane','Evidence','Label','Details','Reference numbers','ID','Direction','Scope','Basis','Envelope','At A','At B','Limit','Basis evidence','Basis references','Guest transcript','Specific endpoints','Connection details'],...E.map(e=>[e.a,e.b,e.k,quality[e.e][0],e.t,e.d,e.r.map(x=>x+1).join(' '),e.id,e.both?'both':'forward',e.scope||'',e.basis||'',...(e.headers||['','','','']),quality[e.basisEvidence]?.[0],(e.basisRefs||[]).map(x=>x+1).join(' '),e.capture,(e.ends||[]).join(' '),register(e.cases)])]),
};
document.addEventListener('click',e=>{
 let target=e.target.closest('button');if(!target)return;
 const d=target.dataset;
 if(d.pane!==undefined){selectPane(d.pane);return}
 if(target.closest('header,#bar,footer')&&!['layers','resetLayers','expand'].includes(d.act)){
  historyView=[];
  if(d.act===sectionActive||(d.act==='regions'&&sectionActive==='jump')){closeView();return}
 }
 if(target.closest('#inside')&&(d.go||d.edge!==undefined||['jump','networks','stories','terms','legend','help','find'].includes(d.act)))rememberView();
 if(d.asFilter){stories('AS'+d.asFilter);return}
 if(d.act){actions[d.act]?.();return}
 if(d.region){normal(d.region);return}
 if(d.go){showNode(d.go,true,d.member);return}
 if(d.edge!==undefined){showEdge(+d.edge);return}
 if(d.locate)locate(d.locate);
 if(d.pair!==undefined){let v=E[+d.pair];pointFrame([v.a,v.b])}
 if(d.around){
  let id=d.around,links=neighbor[id],all=[id,...links.map(i=>E[i].a===id?E[i].b:E[i].a)];
  if(world.classList.contains('lit')){resetLights();locate(id);target.innerHTML=ico('network')+'Neighbours';target.setAttribute('aria-pressed','false')}
  else{light(all,links);pointFrame(all);target.innerHTML=ico('network')+'Clear focus';target.setAttribute('aria-pressed','true')}
 }
});
let pointers=new Map(),orig=null,down=null,moved=false;
function gesture(){
 let a=[...pointers.values()];if(!a.length)return null;
 let [x,y]=a[0],distance=1;
 if(a.length>=2){const [u,v]=a[1];distance=Math.hypot(u-x,v-y)||1;x=(x+u)/2;y=(y+v)/2}
 return {x,y,distance}
}
function pt(e){let r=box.getBoundingClientRect();return [e.clientX-r.left,e.clientY-r.top]}
map.addEventListener('pointerdown',e=>{
 if(e.button)return;hideTip();map.setPointerCapture(e.pointerId);pointers.set(e.pointerId,pt(e));
 if(pointers.size===1){down=e.target.closest('[data-node],[data-ew],[data-area],[data-label],rect.featuredAS');moved=false}else moved=true;
 orig=gesture()
});
map.addEventListener('pointermove',e=>{
 if(!pointers.has(e.pointerId)){
  let t=e.target.closest('[data-node],[data-ew],[data-label]');if(!t||e.pointerType==='touch')hideTip();else preview(t,e);return
 }
 pointers.set(e.pointerId,pt(e));const g=gesture();
 if(!moved&&Math.hypot(g.x-orig.x,g.y-orig.y)<4)return;moved=true;box.classList.add('drag');viewKind='';
 cx-=(g.x-orig.x)/z;cy-=(g.y-orig.y)/z;
 if(pointers.size>1)magnify(g.distance/orig.distance,g.x,g.y);else request();orig=g
});
function endGesture(e){
 if(!pointers.has(e.pointerId))return;pointers.delete(e.pointerId);orig=gesture();
 if(orig)return;box.classList.remove('drag');
 if(!moved&&e.type==='pointerup'){
  if(!down){if(!panel.hidden)closeView();return}
  let {node,ew,area,label,focus}=down.dataset;ew??=label;node??=focus;
  if(area)normal(area);
  else if(node){rememberView();showNode(node,true)}
  else if(ew!==undefined){rememberView();showEdge(+ew,true)}
 }
 down=null;
}
map.addEventListener('pointerup',endGesture);map.addEventListener('pointercancel',endGesture);map.addEventListener('lostpointercapture',endGesture);map.addEventListener('pointerleave',hideTip);
map.addEventListener('dblclick',e=>{if(!e.target.closest('[data-node],[data-ew],[data-label]'))magnify(1.65,...pt(e))});
map.addEventListener('wheel',e=>{e.preventDefault();magnify(Math.exp(-clip(e.deltaY*(e.deltaMode===1?17:1),-270,270)*(e.ctrlKey?.009:.0024)),...pt(e))},{passive:false});
function moveMini(e){const r=mini.querySelector('svg').getBoundingClientRect();cx=(e.clientX-r.left)*D.w/r.width;cy=(e.clientY-r.top)*D.h/r.height;viewKind='';request()}
mini.onpointerdown=e=>{mini.setPointerCapture(e.pointerId);moveMini(e)};
mini.onpointermove=e=>{if(mini.hasPointerCapture(e.pointerId))moveMini(e)};
document.addEventListener('keydown',e=>{
 const k=e.key;
 if((e.metaKey||e.ctrlKey)&&k.toLowerCase()==='k'){e.preventDefault();historyView=[];find();return}
 if(e.metaKey||e.ctrlKey||e.altKey)return;
 if(k==='Escape'&&!layerMenu.hidden){setMenu(false);layerToggle.focus();return}
 if(k==='Escape'&&document.body.classList.contains('expanded')){toggleExpand();return}
 const focused=e.target.closest('[data-node]');
 if(focused&&['Enter',' '].includes(k)){e.preventDefault();rememberView();showNode(focused.dataset.node);return}
 if(k==='Escape'){hideTip();if(!panel.hidden)closeView();return}
 if(['INPUT','SELECT','TEXTAREA'].includes(e.target.tagName))return;
 if(k==='/'){e.preventDefault();historyView=[];find();return}
 if(k==='+'||k==='=')magnify(1.25);if(k==='-')magnify(.8);
 if(k==='0')normal('all');if(k.toLowerCase()==='o')normal('orange');
 if(!k.startsWith('Arrow'))return;e.preventDefault();
 const dx=Number(k==='ArrowRight')-Number(k==='ArrowLeft'),dy=Number(k==='ArrowDown')-Number(k==='ArrowUp');
 viewKind='';cx+=145*dx/z;cy+=145*dy/z;request()
});
let saved,savedClasses;
window.addEventListener('beforeprint',()=>{saved=map.getAttribute('viewBox');map.setAttribute('viewBox','0 0 '+D.w+' '+D.h);savedClasses=world.getAttribute('class')||'';world.setAttribute('class','');document.body.classList.add('printing')});
window.addEventListener('afterprint',()=>{document.body.classList.remove('printing');if(saved){map.setAttribute('viewBox',saved);world.setAttribute('class',savedClasses)}refresh()});
new ResizeObserver(()=>{if(document.body.classList.contains('printing'))return;if(viewKind==='all')fit();else if(viewKind)zone(viewKind);else refresh()}).observe(box);
/* PLAYER */
/* INTERACTION */
zone('orange');document.fonts.ready.then(adjust);

