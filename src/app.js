'use strict';
const $=q=>document.querySelector(q), $$=q=>Array.from(document.querySelectorAll(q)), D=JSON.parse($('#data').textContent);
const N=D.nodes,E=D.edges,G=Object.fromEntries(D.sections.map(s=>[s.key,s])),P=D.paths,L=D.lib, arr=Object.values(N);
// The visible graph is indexed by role. These lookups keep individual
// implementations and route choices available to search and the inspector.
const originalItems=Object.fromEntries(arr.flatMap(n=>(n.members||[n]).map(m=>[m.id,m])));
const fields=v=>[v.t,v.u,v.model,v.region,v.id,v.d,...(v.alias||[]),...(v.headers||[])].join(' ');
const nodeText=n=>[fields(n),G[n.g].title,...(n.members||[]).map(m=>fields(m)+' '+G[m.g].title),...(n.internal||[]).map(fields)].join(' ');
const routeNode=(p,j)=>{
 const n=N[p.p[j]],m=originalItems[p.steps?.[j]];
 if(!n.members||!m)return n;
 if(m.id==='o_ocache')return {...n,u:'Example · cache hit inside the ISP'};
 if(n.id==='records_tp'&&j>0)return {...n,u:'AS5617 · transit for '+originalItems[p.steps[j-1]].t};
 return {...n,u:m.t+' · '+m.u,model:m.model}
};
const routeWire=(p,j)=>{
 const wire=E[p.links[j]];
 return wire.cases?.find(e=>e.id===p.linkIds[j])||wire
};
const box=$('#space'),map=$('#map'),world=$('#world'),tip=$('#tip'),panel=$('#panel'),inside=$('#inside'),topbar=$('#top'),mini=$('#overview'),track=$('#tracker');
const esc=v=>String(v??'').replace(/[<>&"']/g,x=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;',"'":'&#39;'}[x]));
const clip=(v,l,h)=>Math.max(l,Math.min(v,h)),fmt=x=>String(x).padStart(3,'0'),letter=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/ł/g,'l');
/* SURFACE */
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
   T(a+b-42,y+57,24,'20 DEC 2026',mid,'kicker',0,'text-anchor="end"');
 Object.values(quality).forEach(([name,c,bg,glyph],i)=>{
  let u=a+42+i*(b-66)/4;
  s+=R(u,y+100,(b-138)/4,73,14,bg)+T(u+24,y+148,32,glyph+'   '+name,c,'n-title',(b-138)/4-45);
 });
 s+=T(a+42,y+223,30,'Labels name the function. Hover or select a symbol in the interactive map for models and specifications.',mid,'',b-84)+
    T(a+42,y+274,30,'One symbol can cover several models or sites. Journey steps identify the specific equipment or route in use.',mid,'',b-84)+
    T(a+42,y+325,30,'The markers distinguish documented features, measurements, standards and design examples.',mid,'',b-84);
 return s
}

function draw(){
 let regions='',w='',cards='',labels='',marks='<defs>',miniG='',occupied=[];
 for(const k of markerKinds)marks+='<marker id="arrow-'+k+'" viewBox="0 0 12 12" refX="10.8" refY="6" markerWidth="12" markerHeight="12" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0 0L12 6 0 12L3 6Z" fill="'+kinds[k][1]+'"/></marker>';
 marks+='</defs>';
 for(const g of D.sections){
  const [x,y,a,b]=g.rect, ink=g.ink,or=g.key==='orange', click='data-area="'+g.key+'"';
  const accent=or?'#d85c10':ink;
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
   const as=type==='as', ac=as?(or?'#b34c0d':ink):'#5a6472';
   regions+=R(u,v,width,height,6,as?(or?'#fff7ed':g.bg):'#f4f8fc','stroke="'+(as?accent:'#8b97a7')+'" stroke-opacity="'+(as?.95:.85)+'" stroke-width="'+(as?2.7:1.75)+'" '+(as?'':'stroke-dasharray="10 7"'));
   if(as)regions+=R(u+12,v+4,tw+3,32,3,ac,'class="asTag"');
   regions+=T(u+22,v+27,22,title,as?'#fff':ac,as?'asTag':'regionTag',tw-16);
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
 world.innerHTML=marks+'<g>'+regions+'</g><g>'+w+'</g><g class="labels">'+labels+'</g><g>'+cards+'</g><g id="numbers" class="stops"></g>';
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
let cx=0,cy=0,z=.6,sel=null,selEdge=-1,live=-1,stop=-1,queued=false,viewKind='orange',sectionActive='',historyView=[];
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
 if(narrowPanel())cy+=box.clientHeight*(live>=0?.28:.32)/z;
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
function resetLights(){for(let el of $$('#world .active'))el.classList.remove('active');world.classList.remove('lit');$('#numbers').innerHTML='';for(const el of $$('.wire-label'))el.style.opacity=''}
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
  const lift=live<0?0:54;
  z=Math.max(minimum(),Math.min(z,(box.clientHeight*.35-lift-12)/ht));
  cy=(Math.min(...yy)+Math.max(...yy))/2+(box.clientHeight*.325-lift/2)/z;refresh()
 }
}
function clearPath(){live=-1;stop=-1;track.hidden=true;resetLights();mark()}
function pathLight(){
 const p=P[live];light(p.p,p.links);let counts={};
 p.p.forEach((id,j)=>(counts[id]??=[]).push(j+1));
 $('#numbers').innerHTML=Object.entries(counts).map(([id,is])=>{
  const n=N[id],label=is.join('·'),w=label.length*11+23;
  return group('transform="translate('+(n.x-52-w/2)+' '+(n.y-58)+')"',R(-w/2,-16,w,32,14,is.includes(stop+1)?'#d9540d':'#17334b')+T(0,6,18,label,'white','',0,'text-anchor="middle"'))
 }).join('')
}
function tracker(){
 let p=P[live];track.hidden=false;
 track.innerHTML='<button data-act="routeMenu" aria-label="Path details">'+ico('route')+'</button><button data-act="prev" aria-label="Previous step" '+(stop<0?'disabled':'')+'>'+ico('back')+'</button><small>'+(stop<0?'All':stop+1)+' / '+p.p.length+'</small><button class="focus" data-act="where">'+esc(stop<0?p.t:routeNode(p,stop).t)+'</button><button data-act="next" aria-label="Next step" '+(stop>=p.p.length-1?'disabled':'')+'>'+ico('next')+'</button><button data-act="whole" aria-label="Frame route">'+ico('fit')+'</button><button data-act="end" aria-label="End trace">'+ico('close')+'</button>'
}
function step(i){
 const p=P[live];if(!p)return;stop=clip(i,-1,p.p.length-1);pathLight();tracker();
 if(stop<0){mark();pointFrame(p.p)}else{mark(p.p[stop]);locate(p.p[stop]);}
 if(sectionActive==='route')renderRoute();
}
function run(i){live=i;stop=-1;openView('route','Trace '+fmt(i+1),P[i].t);step(-1)}
function phaseAt(p,j){
 const phases=p.phases||[];
 return phases.filter(x=>x[0]<=Math.max(0,j-1)).at(-1)
}
function renderRoute(){
 const p=P[live],phases=p.phases||[], active=phaseAt(p,stop);
 const select=phases.length?'<select class="atlas-select" id="phase" aria-label="Jump to a phase"><option value="-1">All '+phases.length+' phases</option>'+phases.map(([k,t],i)=>'<option value="'+(k+1)+'" '+(stop>0&&active[0]===k?'selected':'')+'>'+(i+1)+' · '+esc(t)+'</option>').join('')+'</select>':'';
 let hit=p.links.filter(i=>E[i].e==='example').length;
 const summary='<div class="meta">'+p.links.length+' steps · '+hit+' illustrative'+(hit?' · scenario':'')+'</div>';
 const start='<p>'+esc(p.d)+'</p><div class="actions"><button data-act="whole">Frame path</button><button data-act="paths">All journeys</button><button data-act="end">End trace</button></div>'+summary;
 inside.innerHTML=start+select+p.p.map((id,j)=>{
  let n=routeNode(p,j),v=j?routeWire(p,j-1):null,phase=phases.find(x=>x[0]===j-1);
  let caption=phase?'<h3 class="phaseTitle">'+esc(phase[1])+'</h3>':'';
  let detail=j===stop&&v?'<div class="note stepDetail"><strong>'+esc(N[p.p[j-1]].t)+' → '+esc(n.t)+'</strong>'+(active?'<p>'+esc(active[2])+'</p>':'')+linkStack(v,(p.steps||p.p)[j-1]!== (v.ends?.[0]||v.a))+'</div>':'';
  return caption+'<button class="item '+(j===stop?'hot':'')+'" data-step="'+j+'" '+(j===stop?'aria-current="step"':'')+'><small>'+(v?esc(v.t+'  ·  '+quality[v.e][0]):'START')+'</small><b><em class="pathnum">'+(j+1)+'</em>　'+esc(n.t)+'</b><span>'+esc(n.u)+'</span></button>'+(j===stop?detail+'<div class="actions"><button class="primary" data-go="'+id+'">Inspect element</button>'+(v?'<button data-edge="'+p.links[j-1]+'">Inspect connection</button>':'')+'</div>':'')
 }).join('');
 const a=inside.querySelector('.hot');
 if(a)inside.scrollTop=Math.max(0,inside.scrollTop+a.getBoundingClientRect().top-inside.getBoundingClientRect().top-(select?86:18));
 else inside.scrollTop=0;
 if($('#phase'))$('#phase').onchange=e=>step(+e.target.value)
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
function tabs(links,sources){
 return '<div class="inspectorTabs" role="group" aria-label="Element details"><button data-pane="0" aria-pressed="true">Overview</button><button data-pane="1" aria-pressed="false">Connections <span>'+links+'</span></button><button data-pane="2" aria-pressed="false">Sources <span>'+sources+'</span></button></div>'
}
function selectPane(value){
 if(sectionActive!=='node')return;
 for(const el of $$('#top [data-pane]'))el.setAttribute('aria-pressed',String(el.dataset.pane===String(value)));
 for(const el of $$('#inside [data-section]'))el.hidden=el.dataset.section!==String(value);
 inside.scrollTop=0
}
function openView(kind,kicker,title,extra='',heading=''){
 hideTip();
 panel.classList.toggle('storyShelf',kind==='paths');
 panel.classList.toggle('arrive',panel.hidden);sectionActive=kind;panel.hidden=false;
 const prev=historyView.length?'<button data-act="previous" title="Back" aria-label="Back to previous panel">'+ico('arrowLeft')+'</button>':'';
 topbar.innerHTML='<div class="row"><div class="over">'+prev+esc(kicker)+'</div><button data-act="close" title="Close (Esc)" aria-label="Close panel">'+ico('close')+'</button></div>'+(heading||'<h2 id="panelTitle">'+esc(title)+'</h2>')+extra;
 inside.replaceChildren();inside.scrollTop=0;selectTool();
 if(!['node','edge','route'].includes(kind))mark();
 if(live<0)resetLights();
 refresh()
}
function closeView(){
 const returnFocus=panel.contains(document.activeElement);
 hideTip();panel.hidden=true;sectionActive='';historyView=[];mark();if(live<0)resetLights();selectTool();refresh();
 if(returnFocus)box.focus({preventScroll:true})
}
function rememberView(){
 if(panel.hidden||!sectionActive)return;
 const item={kind:sectionActive,sel,selEdge,live,stop,query:$('#filter')?.value,choice:$('#choose')?.value,
  expanded:$$('#inside [data-member-id][open],#inside [data-case-id][open]').map(el=>el.dataset.memberId||el.dataset.caseId),
  scroll:inside.scrollTop,tab:$('#top [data-pane][aria-pressed=true]')?.dataset.pane,
  file:$('#panelTitle')?.textContent,obsRow,obsASN,traceFilter,cx,cy,z,viewKind};
 historyView.push(item);if(historyView.length>20)historyView.shift()
}
function goBack(){
 const state=historyView.pop();if(!state)return;
 const {kind:t}=state;obsRow=state.obsRow;obsASN=state.obsASN;traceFilter=state.traceFilter;
 if(live!==state.live)clearPath();
 if(state.live>=0){live=state.live;stop=state.stop;pathLight();tracker()}
 if(t==='node'){showNode(state.sel,false);selectPane(state.tab||0)}
 else if(t==='edge')showEdge(state.selEdge,false);
 else if(t==='route')actions.routeMenu();
 else if(t==='file')kitFile(state.file);
 else if(t==='mfile')metroFile(state.file);
 else if(t==='traces')traces();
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
 let v=L[i];return '<a target="_blank" rel="noopener noreferrer" class="link" href="'+esc(v.url)+'"><small>'+fmt(i+1)+'　'+esc(v.org)+ico('open')+'</small><b>'+esc(v.title)+'</b><span>'+esc(v.note)+'</span><span class="httpCheck '+(v.check?.ok?'':'uncertain')+'" title="These receipts describe access to the URL. See the sources CSV for timing and SHA-256.">'+esc(responseLabel(v))+'</span></a>'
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
const pathEntry=i=>'<button class="item withIcon" data-path="'+i+'">'+markIcon(ico('route'),G[P[i].g].ink,G[P[i].g].bg)+'<div><b>'+esc(P[i].t)+'</b><span>'+P[i].p.length+' steps · '+esc(G[P[i].g].title)+'</span></div>'+ico('next','cNext')+'</button>';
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
 const rows=n.members.map(m=>'<details class="variant" data-member-id="'+m.id+'"'+(m.id===selected?' open':'')+'><summary>'+esc(aspect[m.id]||m.t)+'<span>'+esc(m.u)+'</span></summary>'+modelDetails(m)+paragraphs(m.d)+itemBadge(m)+citationsFor(m)+memberCommands(m)+'</details>');
 return '<div class="variants">'+rows.join('')+'</div>'
}
function wireDetails(wires,selected=''){
 return (wires||[]).map(v=>'<details class="variant" data-case-id="'+v.id+'"'+(selected===v.id?' open':'')+'><summary>'+esc(v.t)+'<span>'+esc(originalItems[v.a].t+(v.both?' ↔ ':' → ')+originalItems[v.b].t)+'</span></summary>'+paragraphs(v.d)+linkStack(v)+itemBadge(v)+citationsFor(v)+basisNote(v)+'</details>').join('')
}
function showNode(id,focus=true,member=''){
 const n=N[id];if(!n)return;
 const g=G[n.g],links=neighbor[id],paths=P.map((p,i)=>p.p.includes(id)?i:null).filter(i=>i!==null);
 openView('node',g.num+'　/　'+(n.region||g.title),n.t,tabs(links.length+(n.internal?.length||0),n.r.length),detailHeading(deviceIcon(n),n.t,n.u));
 mark(id);if(focus)locate(id);
 let special='';
 if(id.startsWith('lab_'))special='<button data-act="kit">Lab files</button><button data-mfile="results/ipv4.txt">Measured run</button>';
 if(n.g==='build')special='<button data-act="bom">Parts &amp; ports</button><button data-act="failure">Link failure</button>';
 if(id.startsWith('metro_')||n.capture==='ipv6')special+='<button data-mfile="results/ipv6.txt">Guest transcript</button>';
 special+=evidenceCommands(id);
 const commands='<div class="actions"><button data-locate="'+id+'">'+ico('target')+'Centre</button><button data-region="'+g.key+'">'+ico('grid')+'Region</button>'+(live<0&&links.length?'<button data-around="'+id+'" aria-pressed="false">'+ico('network')+'Neighbours</button>':'')+special+'</div>';
 const more=paths.length?'<details><summary>Journeys through this element ('+paths.length+')</summary>'+paths.map(pathEntry).join('')+'</details>':'';
 if(!member&&live>=0&&P[live].p[stop]===id&&!(id==='records_tp'&&stop>0))member=P[live].steps?.[stop];
 const [intro,...rest]=n.d.split(/\n\n+/);
 inside.innerHTML='<section data-section="0" class="detailsCopy">'+paragraphs(intro)+modelDetails(n)+
 (rest.length?paragraphs(rest.join('\n\n')):'')+memberDetails(n,member)+itemBadge(n)+commands+terms(n)+more+'</section>'+
 '<section data-section="1" hidden><p class="intro">Select a neighbour to open its details, or choose Link to inspect the connection.</p>'+links.map(i=>{
  const v=E[i],other=N[v.a===id?v.b:v.a];
  return '<div class="row adjacent"><button class="item withIcon" data-go="'+other.id+'">'+deviceIcon(other)+'<div><b>'+esc(other.t)+'</b><span>'+esc(v.t+'  ·  '+kinds[v.k][0])+'</span></div></button><button class="chip" data-edge="'+i+'">Link '+ico('next')+'</button></div>'
 }).join('')+(n.internal?'<h3>Within this element</h3>'+wireDetails(n.internal):'')+'</section><section data-section="2" hidden>'+refCard(n)+
 (n.members||[]).map(m=>'<details><summary>'+esc(aspect[m.id]||m.t)+'</summary>'+itemBadge(m)+citationsFor(m)+basisNote(m)+'</details>').join('')+'</section>'
}

function showEdge(i,focus=true){
 let v=E[i],a=N[v.a],b=N[v.b];openView('edge','Connection   /   '+kinds[v.k][0],v.t);
 mark(null,i);
 if(live<0)light([a.id,b.id],[i]);
 if(focus)pointFrame([a.id,b.id]);
 const memberEnds=v.ends?'<p class="meta">'+esc(originalItems[v.ends[0]].t+(v.both?' ↔ ':' → ')+originalItems[v.ends[1]].t)+'</p>':'';
 const selected=live>=0&&P[live].links[stop-1]===i?P[live].linkIds[stop-1]:'';
 inside.innerHTML='<h3>'+esc(a.t)+(v.both?' ↔ ':' → ')+esc(b.t)+'</h3>'+memberEnds+paragraphs(v.d)+linkStack(v)+wireDetails(v.cases,selected)+badge(v.e)+'<div class="actions"><button data-pair="'+i+'">Frame link</button>'+(v.capture?'<button data-mfile="results/'+esc(v.capture)+'.txt">Guest transcript</button>':'')+(a.id.startsWith('metro_')?'<button data-act="failure">Link failure</button><button data-act="bom">Patch schedule</button>':'')+'</div><h3>Endpoints</h3>'+jumpTo(a)+jumpTo(b)+'<details><summary>Sources ('+v.r.length+')</summary><div class="meta smallcode">'+esc(v.id)+'</div>'+refCard(v)+'</details>'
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
 openView('find','Search  /  '+arr.length+' elements','Find on the map',field('Try AS5617, Vogla, MX304, NASK…',opts('All regions')));
 restrict('find',q,(match,g,k)=>{
 let matches=arr.filter(n=>(!g||g===n.g||n.members?.some(m=>m.g===g))&&match(nodeText(n))).sort((a,b)=>Number(match([b.t,b.u,b.model].join(' ')))-Number(match([a.t,a.u,a.model].join(' '))));
 let ed=k?E.map((e,i)=>(!g||N[e.a].g===g||N[e.b].g===g)&&match([fields(e),...(e.cases||[]).map(fields),kinds[e.k][0],N[e.a].t,N[e.b].t].join(' '))?i:-1).filter(i=>i>=0):[];
 inside.innerHTML=count(matches.length+' elements  ·  '+ed.length,'matching links')+(!k&&!g?'<div class="actions"><button data-go="mob_vogla">Station 14313</button><button data-go="fiber_wdh">Łazy</button><button data-go="ix_rs1">TPIX RS1</button></div>':'')+matches.map(n=>jumpTo(n,k&&n.members?.find(m=>match(fields(m)))?.id)).join('')+(ed.length?'<h3>Connections</h3>'+ed.map(parts).join(''):'')+(!ed.length&&!matches.length?'<p>Try a shorter name or another region.</p>':'')
 })
}
function library(){
 openView('library','Library  /  '+L.length+' distinct URLs','Evidence & references',field('Source number, publisher, title, RFC…','<option value="">All references</option><option value="review">Unconfirmed HTTP checks</option><option value="ok">Retrieved successfully</option><option value="new">Added to the atlas</option><option value="old">Original 400 entries</option>'+D.sections.map(g=>'<option value="'+g.key+'">'+esc(g.title)+'</option>').join('')));
 restrict('library','',(match,g,k)=>{
 let ids=new Set();
 if(G[g]){for(const n of arr)if(n.g===g)n.r.forEach(i=>ids.add(i));for(const e of E)if(N[e.a].g===g||N[e.b].g===g)e.r.forEach(i=>ids.add(i))}
 const found=L.map((v,i)=>[v,i]).filter(([v,i])=>(!g||g==='review'&&!v.check?.ok||g==='ok'&&v.check?.ok||g==='old'&&i<400||g==='new'&&i>=400||ids.has(i))&&match(fmt(i+1)+' '+responseLabel(v)+' '+v.org+' '+v.title+' '+v.note+' '+v.url+' '+(v.check?.sha256||''))).map(v=>v[1]);
 inside.innerHTML=count(found.length,'source links')+'<p class="intro">The HTTPS audit retrieved '+L.filter(v=>v.check?.ok).length+' of '+L.length+' citations. A response confirms access at that time. Read the source note for the claim it supports. The CSV includes UTC, response size, destination and SHA-256. External links require a connection.</p><div class="actions"><button data-act="topics">Original notes</button><button data-act="terms">Glossary</button><button data-act="refcsv">CSV</button></div>'+refs(found)
 })
}
function topics(){
 openView('topics','Reading room  /  background','Original field notes',field('Find a technical concept…'));
 restrict('topics','',(m,g,k)=>{inside.innerHTML='<p class="intro">The 85 original explanations are retained as background. References to positions or drawing symbols describe the original atlas. For current deployment evidence use the elements on this map.</p>'+D.topics.filter(n=>m(n.t+' '+n.u+' '+n.d)).map(n=>'<details><summary>'+esc(n.t+'  /  '+n.u)+'</summary>'+paragraphs(n.d)+basisNote(n)+refs(n.r)+'</details>').join('')})
}
function paths(){
 openView('paths','Trace  /  '+D.stories.length+' packet stories · '+P.length+' map journeys','Follow a packet',field('Try WhatsApp, VPN, DNS, fibre…',opts('All regions')));
 restrict('paths','',(match,g)=>{
 let ids=P.map((p,i)=>[p,i]).filter(([p])=>(!g||g===p.g)&&match(p.t+' '+p.d+' '+(p.phases||[]).flat().join(' ')+' '+p.p.map((id,j)=>{const m=routeNode(p,j);return [m.t,m.u,m.model,...(m.alias||[])].join(' ')}).join(' '))).map(v=>v[1]);
 const showcase=P.findIndex(p=>p.t==='FTTH · sign-in to displayed response');
 inside.innerHTML=packetPlayer.shelf(match,g)+'<section class="ptJourneys"><h3>Map journeys · '+ids.length+'</h3>'+(!g&&ids.includes(showcase)?'<div class="actions"><button class="primary" data-path="'+showcase+'">Follow a complete FTTH request</button></div>':'')+'<p class="intro">Numbers show the selected sequence, including return visits. A stop may be a service boundary, a control exchange or a site. Only explicitly measured paths represent observations.</p>'+ids.map(pathEntry).join('')+'</section>'
 })
}
/* OBSERVATORY */
/* METRO */
function readKit(){
 openView('kit','Engineering  /  reproducible guests','Build kit');
 const files=Object.keys(D.metroFiles);
 const list=filter=>files.filter(filter).map(f=>entry('data-mfile="'+esc(f)+'"',f,'','IPv6 · '+D.metroFiles[f].length.toLocaleString('en-US')+' characters')).join('');
 const evidence=matrix.rtr.map(q=>'192.0.2.'+q.stopped+' stopped · '+elapsedTime(q.checked_ms)).join('<br>');
 inside.innerHTML='<p class="intro">Two isolated exercises use a pinned, diskless Debian guest. The metro design uses documentation addresses and its own trust anchors. Orange’s production configuration is outside these exercises.</p>'+
 '<h3>01　Six-router IPv6 guest</h3><div class="row">'+badge('observed')+'<span class="meta">25 states · 4 pairs · 2 directions</span></div>'+
 '<div class="note"><b>52 baseline and fault checks · 48 restores</b><p>All passed with DNSSEC, TLS 1.3, the expected HTTP body and 1,500-byte IPv6 tests. Longest sampled batch to application checks · '+elapsedTime(batchMax)+'.</p></div>'+
 '<div class="actions"><button class="primary" data-act="metrozip">Reproduce both labs ↓</button><button data-act="trialcsv">Results CSV ↓</button></div>'+
 entry('data-act="failure"','Test a link failure','Compare cable reachability with each measured TCP direction and recovery')+
 entry('data-mfile="README.md"','Run and verify the lab','Packages, QEMU, offline checks and measurement limits')+
 '<details><summary>Validator outages and path MTU</summary><p>Both private validators provided four distinct authorisations. All six routers selected the remaining validator during each outage. The value below is elapsed time to observed selection in the virtual guest.</p><div class="note">'+evidence+'</div><p>Each surviving cache served the expected set. FRR can show duplicate entries during a switch. Check the unique records and active session together.</p><p>A forced 1,400-byte bottleneck generated ICMPv6 Packet Too Big for a 1,500-byte datagram. The 1,400-byte retry succeeded. The lower MTU was reset before the fault matrix.</p><p>The four origin-state fixtures use the guest’s validated records offline. They exercise valid, wrong-origin, too-specific and uncovered inputs. The guest does not inject false routes.</p></details>'+
 '<details><summary>Console runs and measurements</summary>'+list(f=>f.startsWith('results/'))+entry('data-act="trialjson"','Verified records · JSON',byTime(matrix.start.utc))+'</details>'+
 '<details><summary>Topology and router configurations</summary>'+list(f=>f.startsWith('frr/')||['topology.json','design_v6.py','zebra.conf','roas.txt'].includes(f))+'</details>'+
 '<details><summary>Guest builder, services and checks</summary>'+list(f=>!f.includes('/')&&!['topology.json','design_v6.py','zebra.conf','roas.txt','README.md'].includes(f))+'</details>'+
 '<h3>02　Six-site physical design</h3>'+badge('example')+'<p class="intro">Six MX204 routers, four 100G hosts and ten inter-router spans. Hardware qualification, optical tests and sustained 60 Gb/s acceptance are pending.</p>'+
 entry('data-path="'+P.findIndex(p=>p.p.includes('build_charter'))+'"','16-step commissioning sequence','Planning, addressing, policy, trust, service tests and handover')+
 entry('data-act="bom"','Equipment & patch schedule','Installed and reserve quantities with port assignments')+
 (files.some(f=>f.startsWith('junos/'))?'<details><summary>Junos candidates and acceptance plan</summary><p class="intro">No Junos commit or hardware run. Each draft leaves BGP inactive. The projected loads apply 15 Gb/s per pair per direction to the guest paths. Field results start blank.</p>'+list(f=>f.startsWith('junos/')||f.startsWith('operations/'))+'</details>':'')+
 P.map((p,i)=>p.g==='build'&&p.p[0].startsWith('metro_')?pathEntry(i):'').join('')+'<div class="actions"><button data-region="build">Show build region</button><button data-act="bomcsv">Parts CSV ↓</button></div>'+
 '<h3>03　Isolated IPv4 guest</h3>'+badge('observed')+'<p class="intro">FRR 8.4.4, five routers, four ASes, an exchange bridge and two hosts. Routing, DNS and HTTP passed before and after the direct peering cut.</p><div class="note"><b>Peering → transit → restored</b><br>4 → 6 → 4 IP hops. Read the console for startup warnings.</div>'+
 '<div class="actions"><button data-mfile="results/ipv4.txt">Latest transcript</button><button data-act="labzip">Original IPv4 ZIP ↓</button><button data-region="lab">On map</button></div>'+
 P.map((p,i)=>p.g==='lab'?pathEntry(i):'').join('')+'<details><summary>Original IPv4 exercise files</summary>'+['README.md','test-run.txt',...Object.keys(D.files).filter(f=>!['README.md','test-run.txt'].includes(f))].map(f=>entry('data-file="'+esc(f)+'"',f)).join('')+'</details>'
}
function metroFile(f){
 if(!Object.hasOwn(D.metroFiles,f))return;
 openView('mfile','Two-guest kit  /  metro_lab',f);
 inside.innerHTML='<div class="actions"><button data-act="kit">All files</button><button data-act="metrozip">Complete ZIP ↓</button><button data-kitdownload="'+esc(f)+'">Save file ↓</button></div><pre>'+esc(D.metroFiles[f])+'</pre>'
}
function bom(){
 const b=D.bom;openView('bom','Reference hardware  /  proposed',b.title);
 inside.innerHTML='<div class="actions"><button data-act="kit">Build kit</button><button data-act="bomcsv">Parts CSV ↓</button><button data-act="wirecsv">Links CSV ↓</button><button data-act="failure">Test a link failure</button></div><p class="intro">'+esc(b.note)+'</p><div class="actions"><button data-mfile="operations/acceptance.md">Field plan</button><button data-kitdownload="operations/projected-load.csv">Projected loads ↓</button><button data-kitdownload="operations/field-results.csv">Blank field record ↓</button></div><h3>Patch schedule</h3>'+cableList()+'<h3>Order and acceptance</h3>'+b.rows.map(([n,x,y,d])=>'<div class="item"><b>'+esc(n)+'</b><small>'+esc(x+' installed　/　'+y+' reserve')+'</small><span>'+esc(d)+'</span></div>').join('')+'<h3>Build specifications</h3>'+refs(b.refs)
}
function kitFile(f){
 if(!Object.hasOwn(D.files,f))return;openView('file','Isolated reference lab',f);
 inside.innerHTML='<div class="actions"><button data-act="kit">All files</button><button data-act="labzip">ZIP ↓</button></div><pre>'+esc(D.files[f])+'</pre>'
}
function help(){
 openView('help','Internet Atlas  /  field guide','Reading the diagram');
 inside.innerHTML='<p>The Orange Polska IP backbone is at the centre. Drag, pinch or scroll to navigate. Hover over a symbol or a line for a preview. Select it to read how it works, see its equipment or follow a connection. The small inset shows your position.</p><div class="actions"><button data-act="jump">Regions</button><button data-act="terms">Glossary</button><button data-act="kit">Build kit</button></div><h3>What each border means</h3><p>Numbered areas organise the drawing. The orange area connects the backbone to the services it carries. Solid inner boundaries with filled labels identify routing domains. Dashed enclosures group functions. An AS can reappear at different sites. Repeated labels describe the same routing identity.</p><h3>Evidence</h3>'+
 Object.keys(quality).map((e,i)=>'<p>'+badge(e)+' '+['An operator service, product capability or installation.','A time-bound observation at stated vantage points.','Protocol behaviour or an architectural definition.','A proposed deployment or path. The exact installation or session is unconfirmed.'][i]+'</p>').join('')+'<p>Each symbol and connection has its own marker. A design may use a documented product. Open Sources to check which part is confirmed. Long dashes show proposed IP, private or physical links.</p><h3>Wires and layers</h3>'+
 Object.values(kinds).map(([v,c],i)=>'<p><b style="color:'+c+'">'+v+'</b>　'+['Payload or service reachability. Direction depends on the selected flow.','Tenant forwarding or dedicated handoff on shared or private infrastructure.','Local software on one machine, including Unix sockets and host APIs.','A control exchange or dependency. Two arrowheads allow both directions.','Independent resolver queries and responses.','Media, attachment or a transport segment.','The payer points to the supplier. Check the contract scope.','Administrative relationship, site presence, identity or build dependency.'][i]+'</p>').join('')+'<h3>Follow a packet</h3><p>Open Trace and choose a story. Press Space to play or pause and ← or → to move one hop. Atlas shows the whole exchange. Orange marks the current hop, teal shows the part already crossed, blue shows the rest of the packet’s route and grey shows other exchanges. Select a device or line to jump to its step. The packet list sits above the map. Flow spreads out the same devices. Zoom with + and −, drag to pan and press 0 to fit the route. Select Before this hop in the inspector to compare the changed fields. Scenario &amp; sources explains the starting conditions and route assumptions.</p><div class="actions"><button data-act="paths">Open Trace</button></div><h3>Interpreting paths</h3><p>Lines meet only at a labelled element. White gaps separate crossings. Every element has its own function. An AS label, cloud region, VLAN or virtual service does not add a physical hop. Packet, BGP, DNS and optical journeys count different things. Omitted connections remain unknown.</p><h3>Controls</h3><p>Use /, ⌘K or Ctrl+K to search. Layers controls which connections, evidence markers and labels appear. Hover or select a role to see hardware and software. Search also finds model numbers. Select an element to read its overview, connections or sources. Use + or − to zoom and arrow keys to pan. During a trace use ← and → to step, including repeat visits. 0 fits the entire drawing and O returns to Orange. Esc closes a panel or ends a trace. The export menu includes a full-size SVG, structured data and print options.</p>'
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
 m.querySelector('#numbers').innerHTML='';m.querySelectorAll('.pick,.active,.filtered,.over').forEach(el=>el.classList.remove('pick','active','filtered','over'));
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
 inside.innerHTML='<p class="intro">The HTML already contains the full map, measurements and lab files. These optional exports work offline.</p>'+
 entry('data-act="svg"','Vector diagram · SVG',D.w+' × '+D.h+' units, all regions, continuous drawing')+
 entry('data-act="print"','Print the full map','Landscape, A0 preferred. Select Save as PDF for a single vector page.')+
 entry('data-act="export"','Engineering data · JSON','Elements, edges, citations, technical text, observations and port schedule')+
 entry('data-act="nodes"','Equipment and services · CSV','Location, evidence status, details and reference IDs')+
 entry('data-act="edges"','Connection register · CSV','Endpoints, signal type, evidence and source IDs')+
 entry('data-act="walkcsv"','Journey steps · CSV','Direction, stable link ID, phases and evidence for each step')+
 entry('data-act="refcsv"','Reference library · CSV',L.length+' unique linked resources')+
 entry('data-act="observedjson"','Routing and trace archive · JSON','Original paths, neighbour records, covering VRPs, per-hop replies, digests and query URLs')+
 entry('data-act="prefixcsv"','BGP and RPKI · CSV','All prefixes and observation times, including external comparisons')+
 entry('data-act="peercsv"','AS neighbours · CSV','All six routing identities in Orange CERT’s scope')+
 entry('data-act="tracecsv"','UDP traceroutes · CSV','Each hop and attempt, including errors and timeouts')+
 entry('data-act="bomcsv"','Purchase schedule · CSV','Proposed six-router design')+entry('data-act="wirecsv"','Patch schedule · CSV','Interfaces, media and physical endpoints')+
 entry('data-act="faultcsv"','Physical continuity · CSV','All 52 metro paths for the proposed failure tests')+
 entry('data-act="metrozip"','IPv6 and IPv4 labs · ZIP','Pinned packages, guest builder, configurations, transcripts and verifier')+
 entry('data-act="trialcsv"','Observed metro paths · CSV','Both directions, fault and recovery times, echo loss and application checks')+
 entry('data-act="trialjson"','Lab measurements · JSON','Structured replay data, input hashes and validation results')+
 entry('data-act="labzip"','Original IPv4 exercise · ZIP','Configuration, scripts, setup and test results')+entry('data-act="raw"','RIPE RIS snapshot · JSON','329 recorded routes to the Orange prefix')
}
function normal(zoneId){
 clearPath();closeView();
 if(zoneId==='all')fit();else zone(zoneId)
}
const actions={
 close:closeView,center:()=>normal('orange'),fit:()=>normal('all'),minus:()=>magnify(.8),plus:()=>magnify(1.25),scale:()=>magnify(1/z),
 find:()=>find(),jump,paths,kit:readKit,...evidenceActions,terms:termsView,save,bom,failure,faultcsv,library,help,topics,
 prev:()=>step(stop-1),next:()=>step(stop+1),whole:()=>step(-1),where:()=>stop<0?run(live):showNode(P[live].p[stop]),
 routeMenu:()=>{openView('route','Trace '+fmt(live+1),P[live].t);renderRoute();if(stop<0)pointFrame(P[live].p);else locate(P[live].p[stop])},
 end:()=>{clearPath();closeView()},
 svg:exportMap,print:()=>window.print(),
 export:()=>{let {lab,files,metroFiles,metroZip,...rest}=D;rest.citationIndex='Each r and basisRefs array is zero-based into lib. Add one for the displayed source number. The main claim uses e. basisEvidence qualifies a separate mechanism or observation.';download('Atlas-data.json',JSON.stringify(rest,null,2),'application/json')},
 nodes:()=>csv('Atlas-elements',[['ID','Region','Group','Title','Subtitle','Evidence','Text','Reference numbers','Scope','Basis','Basis evidence','Basis references','Guest transcript','Member IDs','Member details','Internal connections','Model or implementation'],...arr.map(n=>[n.id,G[n.g].title,n.region,n.t,n.u,quality[n.e][0],n.d,n.r.map(x=>x+1).join(' '),n.scope,n.basis,quality[n.basisEvidence]?.[0],(n.basisRefs||[]).map(x=>x+1).join(' '),n.capture,(n.members||[]).map(m=>m.id).join(' '),register(n.members),register(n.internal),n.model])]),
 edges:()=>csv('Atlas-links',[['From','To','Plane','Evidence','Label','Details','Reference numbers','ID','Direction','Scope','Basis','Envelope','At A','At B','Limit','Basis evidence','Basis references','Guest transcript','Specific endpoints','Connection details'],...E.map(e=>[e.a,e.b,e.k,quality[e.e][0],e.t,e.d,e.r.map(x=>x+1).join(' '),e.id,e.both?'both':'forward',e.scope||'',e.basis||'',...(e.headers||['','','','']),quality[e.basisEvidence]?.[0],(e.basisRefs||[]).map(x=>x+1).join(' '),e.capture,(e.ends||[]).join(' '),register(e.cases)])]),
 walkcsv:()=>csv('Atlas-journeys',[['Journey','Name','Step','From','To','Link ID','Layer','Evidence','Phase','Phase note','From detail','To detail'],...P.flatMap((p,i)=>p.links.map((k,j)=>[i+1,p.t,j+1,p.p[j],p.p[j+1],E[k].id,E[k].k,quality[E[k].e][0],...(phaseAt(p,j+1)||[0,'','']).slice(1),(p.steps||p.p)[j],(p.steps||p.p)[j+1]]))]),
 refcsv:()=>csv('Atlas-sources',[['Reference','Publisher','Title','URL','Scope','Retrieved','HTTP status','UTC','Final request URL','MIME','Bytes','Response SHA-256'],...L.map((v,i)=>[i+1,v.org,v.title,v.url,v.note,v.check?.ok?'Yes':'Unconfirmed',v.check?.status,v.check?.at,v.check?.final||v.url.split('#')[0],v.check?.mime,v.check?.size,v.check?.sha256])]),
 bomcsv:()=>csv('Atlas-parts',[D.bom.columns,...D.bom.rows]),
 wirecsv:()=>csv('Atlas-ports',[['Link','End A','End B','Medium','IPv6 A','IPv6 B'],...cables.map(c=>[c.number,c.a,c.b,c.medium,...c.ips])]),
 trialcsv,
 trialjson:()=>download('Atlas-metro-results.json',JSON.stringify(matrix,null,2),'application/json'),
 metrozip:()=>download('Internet-Atlas-Metro.zip',Uint8Array.from(atob(D.metroZip),c=>c.charCodeAt(0)),'application/zip'),
 labzip:()=>download('Internet-Atlas-Lab.zip',Uint8Array.from(atob(D.lab),c=>c.charCodeAt(0)),'application/zip'),
 raw:()=>download('AS5617-RIS-20261219-0800.json',JSON.stringify(D.ris,null,2),'application/json')
};
document.addEventListener('click',e=>{
 let target=e.target.closest('button');if(!target)return;
 const d=target.dataset;
 if(d.pane!==undefined){selectPane(d.pane);return}
 if(target.closest('header,#bar,footer')&&!['layers','resetLayers','expand'].includes(d.act)){
  historyView=[];
  if(d.act===sectionActive||(d.act==='regions'&&sectionActive==='jump')){closeView();return}
 }
 if(target.closest('#inside,#tracker')&&(d.go||d.edge!==undefined||d.path!==undefined||d.file||d.mfile||observationPanels.includes(d.act)||['jump','paths','kit','terms','bom','failure','ris','library','topics','help','where','routeMenu'].includes(d.act)))rememberView();
 if(d.obspath!==undefined){rememberView();obsRow=+d.obspath;archive();return}
 if(d.obsasn!==undefined){rememberView();obsASN=d.obsasn;peers();return}
 if(d.obstrace!==undefined){rememberView();traceFilter=d.obstrace;traces();return}
 if(d.act){actions[d.act]?.();return}
 if(d.region){normal(d.region);return}
 if(d.go){if(live>=0&&!P[live].p.includes(d.go))clearPath();showNode(d.go,true,d.member);return}
 if(d.edge!==undefined){if(live>=0&&!P[live].links.includes(+d.edge))clearPath();showEdge(+d.edge);return}
 if(d.path!==undefined){run(+d.path);return}
 if(d.step!==undefined){step(+d.step);return}
 if(d.file)kitFile(d.file);
 if(d.mfile)metroFile(d.mfile);
 if(d.kitdownload&&Object.hasOwn(D.metroFiles,d.kitdownload)){
  const name=d.kitdownload.split('/').at(-1);download(name,D.metroFiles[d.kitdownload],name.endsWith('.csv')?'text/csv;charset=utf-8':'text/plain;charset=utf-8')
 }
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
 if(pointers.size===1){down=e.target.closest('[data-node],[data-ew],[data-area],[data-label]');moved=false}else moved=true;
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
  let {node,ew,area,label}=down.dataset;ew??=label;
  if(area)normal(area);
  else if(node){rememberView();if(live>=0&&!P[live].p.includes(node))clearPath();showNode(node,true)}
  else if(ew!==undefined){rememberView();if(live>=0&&!P[live].links.includes(+ew))clearPath();showEdge(+ew,true)}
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
 if(k==='Escape'){hideTip();if(!panel.hidden)closeView();else clearPath();return}
 if(['INPUT','SELECT','TEXTAREA'].includes(e.target.tagName))return;
 if(k==='/'){e.preventDefault();historyView=[];find();return}
 if(k==='+'||k==='=')magnify(1.25);if(k==='-')magnify(.8);
 if(k==='0')normal('all');if(k.toLowerCase()==='o')normal('orange');
 if(!k.startsWith('Arrow'))return;e.preventDefault();
 const dx=Number(k==='ArrowRight')-Number(k==='ArrowLeft'),dy=Number(k==='ArrowDown')-Number(k==='ArrowUp');
 if(live>=0&&dx){step(stop+dx);return}
 viewKind='';cx+=145*dx/z;cy+=145*dy/z;request()
});
let saved,savedClasses;
window.addEventListener('beforeprint',()=>{saved=map.getAttribute('viewBox');map.setAttribute('viewBox','0 0 '+D.w+' '+D.h);savedClasses=world.getAttribute('class')||'';world.setAttribute('class','');document.body.classList.add('printing')});
window.addEventListener('afterprint',()=>{document.body.classList.remove('printing');if(saved){map.setAttribute('viewBox',saved);world.setAttribute('class',savedClasses)}if(live>=0)pathLight();refresh()});
new ResizeObserver(()=>{if(document.body.classList.contains('printing'))return;if(viewKind==='all')fit();else if(viewKind)zone(viewKind);else if(!panel.hidden&&sectionActive==='failure')pointFrame(['metro_hosta','metro_hostd']);else refresh()}).observe(box);
/* PLAYER */
/* INTERACTION */
zone('orange');document.fonts.ready.then(adjust);

