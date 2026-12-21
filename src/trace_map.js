// Layout belongs to the player. Never add transit assumptions to the Atlas graph.
// Coordinates use the same units as #world. Only story-only actors need pins.
const examplePins={
 'send-email':{dns:[6640,4290],shield:[7315,5560]},
 'office-vpn':{vpn:[4012,3370],clock:[2220,4630]},
 'lte-smart-plug':{plug:[130,1450],broker:[3304,1450]},
 'lg-iptv':{box:[594,2170],screen:[594,2900],control:[3860,1550],encoder:[3860,2770]},
 'wifi-printer':{printer:[1656,1690]},
 'webrtc-audio':{stun:[800,5030]}
};
const routeKey=([a,b],wire)=>wire<0?[a,b].sort().join('/'):'wire-'+wire;
const routeStyle=['other','ahead','passed','now'];
// Keep a single, self-contained vector background for the lifetime of the
// document. Cloning the entire live SVG tree per story is expensive, and a
// selection or a layer filter on the main map must not hide a story link.
let backdrop;
function atlasBackground(){
 if(!backdrop){
  const copy=map.cloneNode(true);
  copy.setAttribute('viewBox','0 0 '+D.w+' '+D.h);
  copy.setAttribute('preserveAspectRatio','none');
  copy.setAttribute('width',D.w);copy.setAttribute('height',D.h);
  copy.querySelector('#world').setAttribute('class','overview far');
  copy.querySelectorAll('.pick,.active,.filtered,.over').forEach(el=>el.classList.remove('pick','active','filtered','over'));
  copy.querySelectorAll('.labels,.touch,.base,.hit,.n-sub,.marker').forEach(el=>el.remove());
  const xml=new XMLSerializer().serializeToString(copy);
  backdrop=URL.createObjectURL(new Blob([xml],{type:'image/svg+xml;charset=utf-8'}))
 }
 return backdrop
}

// Build the union once, not the current packet alone. The SMTP and DNS stories
// consist of distinct one-hop packets. A reply can have wholly different links.
function routeMap(s,evs){
 const holder=q('.ptDrawing'),svg=q('.ptVector');
 const nodes=new Map(),edges=new Map();
 let width,height,scale,fitScale,ax=1,ay=1,level=1,center,extent,selected,position=0,flight,token,origin;
 let pointer=null,dragged=false,partialNames=false,entry=0;
 const canvas=document.createElement('canvas').getContext('2d');
 for(const ev of evs){
  const [a,b]=ev.hop,key=routeKey(ev.hop,ev.wire);
  for(const k of [a,b]){
   if(!nodes.has(k))nodes.set(k,{k,n:node(s,k),label:role(s,k),events:[]});
   nodes.get(k).events.push(ev)
  }
  if(!edges.has(key)){
   const e=E[ev.wire],reverse=e&&node(s,a).id===e.b;
   edges.set(key,{key,wire:ev.wire,e,from:reverse?b:a,to:reverse?a:b,events:[]})
  }
  edges.get(key).events.push(ev)
 }
 const coord=k=>nodes.get(k).pt;
 const operator=k=>domains.get(s.asns?.[k]);
 const visibleAS=new Set(Object.values(s.asns||{}));
 const crossings=new Set();
 if(visibleAS.size){
  for(const p of s.packets)for(const step of packetNetworks(p)){
   if(step.from)crossings.add(routeKey(p.hops[step.i-1],p.links[step.i-1]))
  }
 }
 for(const l of edges.values())l.inferred=!l.e||s.routing.kind!=='lab'&&crossings.has(l.key)||l.e.e==='example'&&!!s.asns;

 const svgGroup=cls=>'<g class="'+cls+'"></g>';
 const terrain=q('.ptTerrain');
 terrain.style.backgroundImage='url("'+atlasBackground()+'")';
 svg.innerHTML=svgGroup('ptAreas')+svgGroup('ptDomains')+svgGroup('ptLinks')+svgGroup('ptPins')+svgGroup('ptMoving');
 const links=q('.ptLinks'),pins=q('.ptPins');
 function place(){
  const portrait=width<height*1.14,flow=!atlas&&flowLayout(s,portrait);
  for(const item of nodes.values()){
   const {k,n}=item;
   if(atlas){
    const [x,y]=n?[n.x,n.y]:examplePins[s.id][k];
    item.pt=[x,y-18]
   }else item.pt=flow[k].slice()
  }
  const points=[...nodes.values()].map(item=>item.pt);
  if(atlas)for(const l of edges.values())if(l.e)points.push(...l.e.line);
  const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]),minX=Math.min(...xs),minY=Math.min(...ys);
  const dx=Math.max(...xs)-minX,dy=Math.max(...ys)-minY;
  const w=Math.max(20,width-2*Math.min(width*.11,75)),h=Math.max(16,height-2*Math.min(height*.16,61));
  ax=ay=1;
  if(atlas){
   fitScale=Math.min(w/(dx||1),h/(dy||1),.68);
   // All Atlas layers share this projection. Increase spacing on the spare
   // axis for tall or wide routes, while keeping actor icons and text square.
   if(dx)ax=Math.min(2.45,w/dx/fitScale);
   if(dy)ay=Math.min(1.85,h/dy/fitScale);
   origin=[(minX+dx/2)*ax,(minY+dy/2)*ay];
  }else{
   const sx=Math.min(w/(dx||1),235),sy=Math.min(h/(dy||1),176);
   for(const p of points){p[0]=(p[0]-minX-dx/2)*sx;p[1]=(p[1]-minY-dy/2)*sy}
   origin=[0,0];fitScale=1
  }
  center=origin.slice();level=1;
  links.setAttribute('transform','scale('+ax+' '+ay+')');
  terrain.hidden=!atlas;
  svg.classList.toggle('ptAtlas',atlas);
  for(const l of edges.values()){
   const a=coord(l.from),b=coord(l.to);
   if(atlas&&l.e){
    // Use the rendered curve, including its joins to the equipment stencils.
    // Extend it into the symbols so that the token arrives at the exact
    // point where the next hop departs, even at a switch or a right turn.
    const wire=edgesIndex.get(l.wire).querySelector('.ink').getAttribute('d');
    l.d='M'+a.join(' ')+'L'+wire.slice(1)+'L'+b.join(' ')
   }else{
    const bends=[];
    if(atlas&&s.id==='branch-mpls')bends.push([coord('krk')[0],coord('branchpe')[1]]);
    const parallel=[...edges.values()].filter(z=>
     (l.from===z.from&&l.to===z.to)||(l.to===z.from&&l.from===z.to));
    if(parallel.length>1&&(!atlas||!l.e)){
     const dx=b[0]-a[0],dy=b[1]-a[1],len=Math.hypot(dx,dy)||1;
     // Keep both lanes inside the narrowest landscape viewport.
     const offset=(atlas?130:Math.min(26,width*.08,height*.13))*(parallel[0].from===l.from?1:-1)*(parallel.indexOf(l)?1:-1);
     bends.push([(a[0]+b[0])/2-dy*offset/len,(a[1]+b[1])/2+dx*offset/len])
    }
    l.d=curve([a,...bends,b])
   }
  }
  links.innerHTML=Array.from(edges.values(),l=>'<g class="ptEdge'+(l.e?'':' ptExample')+(l.inferred?' ptInferred':'')+'" data-span="'+l.key+'">'+
   '<title></title><path class="ptHalo" d="'+l.d+'"/><path class="ptLine" d="'+l.d+'"/>'+
   '<path class="ptArrow" d="M-4 -5L5 0L-4 5L-2 0Z"/><path class="ptHit" d="'+l.d+'"/></g>').join('');
  for(const l of edges.values()){
   l.g=links.querySelector('[data-span="'+l.key+'"]');
   l.line=l.g.querySelector('.ptLine');
   l.arrow=l.g.querySelector('.ptArrow');
   l.len=l.line.getTotalLength();
   l.samples=[];
   const steps=Math.max(3,Math.ceil(l.len*fitScale*Math.max(ax,ay)/6));
   for(let j=0;j<=steps;j++)l.samples.push(l.line.getPointAtLength(l.len*j/steps))
  }
  pins.innerHTML=Array.from(nodes.values(),item=>'<g class="ptActor'+(item.n?'':' ptExample')+'" data-actor="'+item.k+'" role="button" tabindex="0">'+
    '<title></title><circle class="ptRim"/><g class="ptPicture">'+actorIcon(s,item.k).replace('<svg ','<svg x="-48" y="-36" width="96" height="72" ')+'</g><g class="ptLabel"></g></g>').join('');
  for(const item of nodes.values()){
   item.g=pins.querySelector('[data-actor="'+item.k+'"]');
   const net=operator(item.k);
   if(net){
    item.g.dataset.asn=net.asn;
    item.g.style.setProperty('--network',net.ink)
   }
  }
  q('.ptMoving').innerHTML='<g class="ptToken"><circle class="ptGlow" r="17"/><circle class="ptCore" r="10.5"/><path d="M-4 -5L6 0L-4 5L-2 0Z" fill="white"/></g>';
  token=q('.ptToken');
  layout();
  if(selected)show(selected)
 }
 function view(){
  extent=[center[0]-width/(2*scale),center[1]-height/(2*scale),width/scale,height/scale];
  svg.setAttribute('viewBox',extent.join(' '));
  if(atlas)Object.assign(terrain.style,{
   backgroundPosition:(-extent[0]*scale)+'px '+(-extent[1]*scale)+'px',
   backgroundSize:(D.w*scale*ax)+'px '+(D.h*scale*ay)+'px'
  });
  q('[data-pt="smaller"]').disabled=level<=1;
  q('[data-pt="bigger"]').disabled=level>=8;
  svg.classList.toggle('ptZoomed',level>1)
 }
 function screen(x,y){return [(x*ax-extent[0])*scale,(y*ay-extent[1])*scale]}
 function layout(){
  scale=fitScale*level;view();
  const items=Array.from(nodes.values());

  for(const a of items){
   const [x,y]=a.pt;
   [a.x,a.y]=screen(x,y);
   const distances=items.filter(b=>b!==a).map(b=>Math.hypot((x-b.pt[0])*ax,(y-b.pt[1])*ay)*scale);
   a.radius=clip(Math.min(...distances)*.265,3,Math.max(4,Math.min(width<500?16:22,height*.084)));
  }

  for(const item of items){
   const {g,pt,radius:rad}=item;
   g.setAttribute('transform','translate('+pt[0]*ax+' '+pt[1]*ay+') scale('+1/scale+')');
   g.querySelector('.ptRim').setAttribute('r',rad);
   g.querySelector('.ptPicture').setAttribute('transform','scale('+rad/54+')');
   g.classList.toggle('ptDot',rad<9);
  }
  for(const l of edges.values()){
   const a=nodes.get(l.from),b=nodes.get(l.to);
   l.long=Math.hypot(a.x-b.x,a.y-b.y)>a.radius+b.radius+26
  }
  // Join only same-AS spans. A hull around a non-contiguous set of
  // routers would also enclose other networks and unrelated endpoints.
  q('.ptDomains').innerHTML=Array.from(visibleAS,asn=>{
   const net=domains.get(asn),owns=k=>operator(k)===net;
   const strokes=Array.from(edges.values()).filter(l=>owns(l.from)&&owns(l.to)).map(l=>
    '<path transform="scale('+ax+' '+ay+')" d="'+l.d+'" fill="none" stroke="'+net.ink+'" vector-effect="non-scaling-stroke" stroke-linecap="round" stroke-width="24"/>');
   const pins=items.filter(item=>owns(item.k)).map(({pt,radius})=>
    '<circle cx="'+pt[0]*ax+'" cy="'+pt[1]*ay+'" r="'+(radius+8)/scale+'" fill="'+net.ink+'"/>');
   return '<g data-domain="'+asn+'">'+strokes.join('')+pins.join('')+'</g>'
  }).join('');
  labelLayout();
  if(selected)paint()
 }
 // Place labels in screen space, independent of the number of Atlas regions
 // in the frame. Only dense overviews need to defer a name to its tooltip.
 function labelLayout(){
  const items=Array.from(nodes.values()),current=selected?.hop.slice(0,2)||[];
  // Give the active pair first choice of space on small screens. No
  // actor or line changes position when the labels are reprioritised.
  if(current.length)items.sort((a,b)=>Number(current.includes(b.k))-Number(current.includes(a.k)));
  partialNames=false;
  const small=width<550||items.length>18,size=small?11:12;
  canvas.font='600 '+size+'px '+getComputedStyle(svg).fontFamily;
  const measure=t=>Math.ceil(canvas.measureText(t).width);
  const boxes=items.map(({x,y,radius:r})=>[x-r-3,y-r-3,x+r+3,y+r+3]);
  const tracks=Array.from(edges.values()).flatMap(l=>l.samples.map(pt=>screen(pt.x,pt.y)));
  const intersects=([a,b,c,d],[x,y,r,t])=>a<r&&c>x&&b<t&&d>y;
  const inside=([x,y],[a,b,c,d])=>x>a&&x<c&&y>b&&y<d;
  for(const item of items){
   const {x,y,g,label,radius:rad}=item,el=g.querySelector('.ptLabel');
   el.replaceChildren();
   const words=label.split(' '),sets=[[label]];
   if(words.length>1){
    const split=words.slice(1).map((_,i)=>[words.slice(0,i+1).join(' '),words.slice(i+1).join(' ')]);
    const score=lines=>Math.max(...lines.map(measure));
    sets.push(split.sort((a,b)=>score(a)-score(b))[0])
   }
   let best=null;
   for(const lines of sets){
    const w=Math.max(...lines.map(measure))+12,h=lines.length*(size+2)+5;
    const rx=rad+5+w/2,ry=rad+5+h/2;
    const candidates=[[0,ry],[0,-ry],[rx,0],[-rx,0],[.5*w,ry],[-.5*w,ry],[.5*w,-ry],[-.5*w,-ry],
      [0,ry+32],[0,-ry-32],[rx,ry],[-rx,ry],[rx,-ry],[-rx,-ry]];
    // When several routers share one row, try a short leader above
    // or below the neighbours before leaving the name to the tooltip.
    for(const delta of [24,48,70]){
     for(const side of [-1,1]){
      candidates.push([side*delta,ry+delta],[side*delta,-ry-delta],
                      [side*(rx+delta),delta],[side*(rx+delta),-delta])
     }
    }
    for(let i=0;i<candidates.length;i++){
     let [dx,dy]=candidates[i];
     if(level===1){
      dx=clip(x+dx,w/2+3,width-w/2-3)-x;
      dy=clip(y+dy,h/2+3,height-h/2-3)-y
     }
     const box=[x+dx-w/2-1,y+dy-h/2-1,x+dx+w/2+1,y+dy+h/2+1];
     if(boxes.some(b=>intersects(box,b)))continue;
     if(i>=12&&Math.hypot(dx,dy)>Math.min(126,width*.22))continue;
     // Keep a leader from running through another label or equipment.
     const crossed=i>=8&&[.4,.65,.82].some(t=>boxes.some(b=>inside([x+dx*t,y+dy*t],b)));
     const cost=i*2+(lines.length-1)*3+(crossed?70:0)+tracks.reduce((v,p)=>v+(inside(p,box)?28:0),0);
     if(!best||cost<best.cost)best={dx,dy,w,h,box,lines,cost,lead:i>=8}
    }
   }
   if(!best){partialNames=true;continue}
   const {dx,dy,w,h,box,lines,lead}=best;
   boxes.push(box);
   el.innerHTML=(lead?'<line x1="0" y1="0" x2="'+dx+'" y2="'+dy+'"/>':'')+
    '<g transform="translate('+dx+' '+dy+')"><rect x="'+(-w/2)+'" y="'+(-h/2)+'" width="'+w+'" height="'+h+'" rx="4"/>'+
    lines.map((t,i)=>'<text text-anchor="middle" font-size="'+size+'" y="'+((i-(lines.length-1)/2)*(size+2)+size*.34)+'">'+esc(t)+'</text>').join('')+'</g>';
   if(lead)g.insertBefore(el,g.querySelector('.ptRim'))
  }
  const regions=q('.ptAreas');
  regions.replaceChildren();
  if(!atlas||width<570||height<250)return;
  // Only identify regions involved in this story. Place a caption on the
  // visible part of its actual Atlas rectangle, clear of the route.
  const labels=[];
  canvas.font='600 11px '+getComputedStyle(svg).fontFamily;
  for(const key of new Set(items.map(item=>item.n?.g).filter(Boolean))){
   const {rect:[x,y,w,h],num,title,ink}=G[key],name=num+'   '+title;
   const [x1,y1]=screen(x,y),[x2,y2]=screen(x+w,y+h);
   const left=Math.max(x1,0)+9,top=Math.max(y1,0)+9;
   const right=Math.min(x2,width)-9,bottom=Math.min(y2,height)-9;
   const length=measure(name)+26;
   if(right-left<length||bottom-top<60)continue;
   for(const [a,b] of [[left,top],[right-length,top],[left,bottom-22],[right-length,bottom-22]]){
    const box=[a-3,b-3,a+length+3,b+25];
    if(boxes.some(z=>intersects(box,z))||tracks.some(p=>inside(p,box)))continue;
    const tx=extent[0]+a/scale,ty=extent[1]+b/scale;
    labels.push('<g transform="translate('+tx+' '+ty+') scale('+1/scale+')">'+
     '<rect width="'+length+'" height="22" rx="3" fill="white" opacity=".92"/><rect width="3" height="22" rx="1" fill="'+ink+'"/>'+
     '<text x="10" y="15" font-size="11" font-weight="600" fill="#546b81">'+esc(name)+'</text></g>');
    boxes.push(box);break
   }
  }
  regions.innerHTML=labels.join('')
 }
 function at(l,f,back=false){
  const distance=clip(f,0,l.len),a=l.line.getPointAtLength(distance);
  const left=l.line.getPointAtLength(Math.max(0,distance-.4/scale)),right=l.line.getPointAtLength(Math.min(l.len,distance+.4/scale));
  const angle=Math.atan2((right.y-left.y)*ay,(right.x-left.x)*ax)*180/Math.PI+(back?180:0);
  return 'translate('+a.x*ax+' '+a.y*ay+') rotate('+angle+') scale('+1/scale+')'
 }
 function move(t){
  if(!flight)return;
  position=t;
  const {l,reverse}=flight;
  const f=reduce.matches?(t<.6?.18:.82):clip(t/.8,0,1);
  const projected=Math.hypot(nodes.get(l.from).x-nodes.get(l.to).x,nodes.get(l.from).y-nodes.get(l.to).y);
  const along=(entry+(1-entry)*f)*l.len;
  const size=clip(projected/47,.64,1);
  token.setAttribute('transform',at(l,reverse?l.len-along:along,reverse)+' scale('+size+')')
 }
 function paint(){
  for(const l of edges.values()){
   l.arrow.style.display=l.rank&&l.rank!==3&&l.long?'':'none';
   if(l.rank&&l.rank!==3&&l.long)l.arrow.setAttribute('transform','scale('+1/ax+' '+1/ay+') '+at(l,l.len/2,l.reverse))
  }
  move(position)
 }
 function show(ev){
  // Preview a paused selection on its wire, leaving the sender identifiable.
  // During continuous playback each transfer starts at the preceding arrival.
  if(selected!==ev||(!playing&&!time))entry=playing?0:.28;
  selected=ev;
  const {p,hop,h}=ev,[a,b]=hop;
  const states=new Map();
  const stage=(k,state)=>states.set(k,Math.max(states.get(k)||0,state));
  for(const l of edges.values()){
   l.rank=0;l.line.classList.remove('ptTravel')
  }
  p.hops.forEach((tuple,j)=>{
   const l=edges.get(routeKey(tuple,p.links[j]));
   l.rank=j===h?3:j<h?2:1;
   l.reverse=tuple[0]!==l.from;
   stage(tuple[0],l.rank);stage(tuple[1],l.rank);
   if(j===h){flight={l,reverse:l.reverse};l.line.classList.add('ptTravel')}
  });
  const locate=entry=>entry.events.find(t=>t.p===p&&t.hop[1]===entry.k)||
    entry.events.find(t=>t.p===p)||entry.events.find(t=>t.j>ev.j)||entry.events[0];
  const cue=(entry,title)=>{
   const dest=locate(entry);
   entry.g.dataset.event=dest.index;
   const text=title+' · Packet '+(dest.j+1)+' · Hop '+(dest.h+1);
   entry.g.querySelector('title').textContent=text;
   entry.g.setAttribute('aria-label',text)
  };
  for(const l of [...edges.values()].sort((x,y)=>x.rank-y.rank)){
   l.g.dataset.state=routeStyle[l.rank];links.appendChild(l.g);
   cue(l,l.e?l.e.t:'Illustrative span')
  }
  for(const item of nodes.values()){
   item.g.dataset.state=routeStyle[states.get(item.k)||0];
   item.g.classList.toggle('ptReceive',item.k===b);
   cue(item,item.label+(operator(item.k)?' · '+domainName(operator(item.k).asn):'')+(item.n?' · '+item.n.t:' · Example endpoint'))
  }
  if(partialNames&&[a,b].some(k=>!nodes.get(k).g.querySelector('.ptLabel text')))labelLayout();
  svg.setAttribute('aria-label',s.title+' · '+role(s,a)+' → '+role(s,b));
  q('.ptLegend .ptDashed').hidden=![...edges.values()].some(l=>l.inferred);
  paint()
 }
 function resize(){
  const w=holder.clientWidth,h=holder.clientHeight;
  if(((!w||!h)&&width)||(w===width&&h===height))return;
  width=w||1;height=h||1;place()
 }
 function zoom(mult,px,py){
  const next=clip(level*mult,1,8);
  if(px===undefined){
   // The zoom buttons keep the packet in view, even on a peripheral link.
   const r=holder.getBoundingClientRect(),t=token.getBoundingClientRect();
   px=clip(t.left+t.width/2-r.left,0,width);py=clip(t.top+t.height/2-r.top,0,height)
  }
  const dx=(px-width/2)/scale,dy=(py-height/2)/scale;
  center=next===1?origin.slice():[center[0]+dx*(1-level/next),center[1]+dy*(1-level/next)];
  level=next;layout()
 }
 svg.addEventListener('wheel',e=>{
  if(Math.abs(e.deltaY)<.5)return;
  e.preventDefault();
  const r=svg.getBoundingClientRect();
  zoom(Math.exp(clip(-e.deltaY*.003,-.42,.42)),e.clientX-r.left,e.clientY-r.top)
 },{passive:false});
 svg.addEventListener('pointerdown',e=>{
  dragged=false;
  if(level>1)pointer={x:e.clientX,y:e.clientY,center:center.slice(),id:e.pointerId}
 });
 svg.addEventListener('pointermove',e=>{
  if(!pointer||pointer.id!==e.pointerId)return;
  const dx=e.clientX-pointer.x,dy=e.clientY-pointer.y;
  if(!dragged&&Math.hypot(dx,dy)<4)return;
  if(!dragged)svg.setPointerCapture(e.pointerId);
  dragged=true;
  center=[clip(pointer.center[0]-dx/scale,origin[0]-width/fitScale/2,origin[0]+width/fitScale/2),
          clip(pointer.center[1]-dy/scale,origin[1]-height/fitScale/2,origin[1]+height/fitScale/2)];
  view()
 });
 for(const evt of ['pointerup','pointercancel','lostpointercapture'])svg.addEventListener(evt,()=>{pointer=null});
 function visit(e){
  const target=e.target.closest('[data-event]');
  if(target)seek(+target.dataset.event)
 }
 svg.addEventListener('click',e=>{if(!dragged)visit(e)});
 svg.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();e.stopPropagation();visit(e)}});
 const observer=new ResizeObserver(resize);observer.observe(holder);resize();
 return {show,move,zoom,place,resize,dispose:()=>observer.disconnect()}
}
