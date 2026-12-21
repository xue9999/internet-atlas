// Packet stories use the same nodes, stencils and routed polylines as the Atlas.
// An event is the transmission of one packet across one link. Never construct
// a response by reversing a request. Each packet has its own explicit path.
const packetPlayer=(()=>{
 const stories=D.stories,dialog=$('#packetPlayer'),q=s=>dialog.querySelector(s);
 const glyph={
  play:'M7 4L20 12 7 20Z',pause:'M6 4H10V20H6ZM14 4H18V20H14Z',
  prev:'M5 5H7V19H5ZM19 5L8 12 19 19Z',next:'M17 5H19V19H17ZM5 5L16 12 5 19Z',
  replay:'M4 3V9H10V7H6.7A7 7 0 1 1 5 14H3A9 9 0 1 0 6 5V3Z'
 };
 const icon=k=>glyph[k]?'<svg aria-hidden="true" class="ico" viewBox="0 0 24 24"><path fill="currentColor" d="'+glyph[k]+'"/></svg>':ico(k);
 const button=(act,key,label,extra='')=>'<button type="button" data-pt="'+act+'" aria-label="'+label+'" title="'+label+'" '+extra+'>'+icon(key)+'</button>';
 const stencil=(shape)=>'<svg viewBox="0 0 96 72" aria-hidden="true"><use href="#nticon-'+shape+'"/></svg>';
 const role=(s,k)=>s.nodes[k][0],node=(s,k)=>N[s.nodes[k][1]];
 function actorIcon(s,k){
  const n=node(s,k),label=role(s,k);
  if(/^Plug in /i.test(label))return '<svg viewBox="0 0 96 72" aria-hidden="true"><rect x="22" y="3" width="52" height="66" rx="14" fill="#204766"/><rect x="25" y="6" width="46" height="58" rx="12" fill="#daeafa"/><circle cx="48" cy="31" r="18" fill="white" stroke="#3882b9" stroke-width="3"/><g fill="#204766"><circle cx="41" cy="31" r="3"/><circle cx="55" cy="31" r="3"/></g><circle cx="48" cy="57" r="3.5" fill="#008877"/></svg>';
  if(/^(LG |TV |IPTV set-top)/i.test(label))return '<svg viewBox="0 0 96 72" aria-hidden="true"><path d="M25 51L14 66M71 51L82 66" stroke="#204766" stroke-width="5"/><rect x="3" y="6" width="90" height="53" rx="4" fill="#204766"/><rect x="7" y="10" width="82" height="44" fill="#147ec5"/><path d="M41 19L62 32L41 45Z" fill="white"/></svg>';
  if(/phone/i.test(label))return stencil('mobile');
  if(/^Laptop |^Office PC$|^Your browser$/i.test(label))return stencil('client');
  return stencil(n?.stencil||(/phone|android|handset/i.test(label)?'mobile':/client|laptop|TV|screen/i.test(label)?'client':/router|gateway/i.test(label)?'router':'server'))
 }
 function shelf(match,region){
  const rows=stories.map((s,i)=>[s,i]).filter(([s])=>
   (!region||Object.values(s.nodes).some(([,id])=>N[id]?.g===region))&&
   match([s.title,s.category,s.intro,s.assumptions,...Object.values(s.asns||{}).map(networkName),...Object.values(s.nodes).flat(),...s.sources.map(r=>r[0]),...s.packets.flatMap(p=>[p.phase,p.name,p.story])].join(' ')));
  const summary=rows.length===stories.length?'':rows.length+' of '+stories.length+' stories';
  const info='<div class="ptMatch" role="status">'+esc(summary)+'</div>';
  if(!rows.length)return '<p class="intro" role="status">No packet stories match these filters.</p><button class="primary" data-act="resetStories">Show all stories</button>';
  return info+'<div class="ptShelf">'+rows.map(([s,i])=>{
   const k=s.packets[0].hops[0][0];
   return '<button class="ptTile" data-story="'+i+'"><span class="ptGlyph">'+actorIcon(s,k)+'</span><span class="ptTileBody"><small>'+esc(s.category)+' · '+s.packets.length+' packets</small><strong>'+esc(s.title)+'</strong><span>'+esc(s.intro)+'</span></span>'+ico('next')+'</button>'
  }).join('')+'</div>'
 }
 let story,events,index=0,first=[],list=[],clock=0,playing=false,done=false,frameId=0,time=0,speed=1;
 let route,atlas=true;
 /* ROUTE MAP */
 const reduce=matchMedia('(prefers-reduced-motion: reduce)');
 const layers=['Link','Network','Transport / tunnel','Payload','Trailer / integrity'];
 const short=n=>String(n).padStart(2,'0');
 // AS membership is scenario-specific. Only show networks along this
 // packet, in its actual direction. Access devices can precede the first AS.
 function packetNetworks(p){
  const route=[p.hops[0][0],...p.hops.map(h=>h[1])];
  return networkSteps(route,k=>story.asns?.[k],k=>story.fabric?.includes(k))
 }
 function networkBar({p,h}){
  const bar=q('.ptNetworks');
  if(!story.asns)return;
  const steps=packetNetworks(p),[a,b]=p.hops[h];
  const inNetwork=story.asns[a]||story.asns[b]||story.fabric?.includes(b);
  const current=inNetwork?steps.findLastIndex(t=>t.i<=h+1):-1;
  const crossing=steps[current]?.from&&steps[current].i===h+1;
  const active=current>=0&&steps[current];
  bar.classList.toggle('crossing',Boolean(crossing));
  bar.setAttribute('aria-label',crossing?'Illustrative handoff from '+networkName(active.from)+' to '+networkName(active.asn):'Illustrative network path');
  const label=crossing?'AS handoff':'AS path';
  const focus=bar.contains(document.activeElement)?document.activeElement.dataset.network:null;
  bar.innerHTML='<span class="ptNetworkTitle">'+label+'<small>Example</small></span>'+
   (steps.length?steps.map(({asn,i,from},j)=>{
    const net=systems.get(asn),arrival=Math.max(0,i-1),here=current===j;
    const arrow=from?'<span class="ptTransfer'+(crossing&&here?' ptHandoff':'')+'" aria-hidden="true">→</span>':'';
    return arrow+'<button data-network="'+asn+'" data-hop="'+arrival+'" aria-pressed="'+here+'" style="--network:'+net.ink+'" title="Hop '+(arrival+1)+' · '+esc(networkName(asn))+'">'+
      '<strong>'+esc(net.name)+'</strong><span>AS'+asn+'</span></button>'
   }).join(''):'<span class="ptAccess">Access link · no public AS shown</span>');
  if(steps.length===1&&story.id==='lg-hls')bar.insertAdjacentHTML('beforeend','<span class="ptAccess">On-net cache · no external handoff</span>');
  if(focus)bar.querySelector('[data-network="'+focus+'"]')?.focus({preventScroll:true});
  return Boolean(crossing)
 }
 function open(i,enter){
  pause();route?.dispose();story=stories[i];first=[];events=[];let phase='';
  const timeline=story.packets.map((p,j)=>{
   first.push(events.length);
   const start=phase!==p.phase?'<h3>'+esc(p.phase)+'</h3>':'';
   phase=p.phase;
   p.hops.forEach((hop,h)=>events.push({p,j,h,hop,wire:p.links[h],index:events.length}));
   return start+'<button data-packet="'+j+'"><span>'+short(j+1)+'</span><b>'+esc(p.name)+'</b></button>'
  }).join('');
  dialog.innerHTML='<div class="ptShell">'+
  '<div class="ptBar"><button data-pt="menu" aria-label="All stories">'+ico('arrowLeft')+'<span>All stories</span></button><h2 id="storyTitle">'+esc(story.title)+'</h2><button data-pt="about" aria-label="About this story">'+ico('info')+'<span>About this story</span></button>'+button('close','close','Return to map')+'</div>'+
  '<div class="ptBody"><section class="ptLesson">'+
  '<div class="ptStage"><div class="ptStageTop">'+
  '<button data-pt="packets" aria-controls="ptPackets" aria-expanded="false">'+ico('list')+'<span></span>'+ico('down')+'</button>'+
  '<div class="ptModes"><button data-pt="map" title="All routes on the Atlas">Atlas</button><button data-pt="flow" title="All routes in a simplified diagram">Flow</button></div>'+
  button('wide','full','Expand route')+'</div>'+
  '<nav class="ptNetworks"'+(story.asns?'':' hidden')+'></nav>'+
  '<div class="ptDrawing"><div class="ptTerrain" aria-hidden="true"></div><svg class="ptVector" role="group"></svg></div>'+
  '<div class="ptFoot"><div class="ptLegend"><span class="ptNow">Current hop</span><span class="ptPassed">Passed</span><span class="ptAhead">Ahead</span><span class="ptOther">Other packets</span><span class="ptDashed">Illustrative</span></div>'+
  '<div class="ptZoom">'+button('smaller','minus','Zoom out')+button('fit','fit','Fit entire route (0)')+button('bigger','plus','Zoom in')+'</div></div></div>'+
  '<section class="ptHop"><div class="ptStatus"><b></b><h3></h3><div class="ptCaption"></div></div>'+
  '<div class="ptExplain" aria-live="polite"></div><nav class="ptHops" aria-label="This packet’s route"></nav></section></section>'+
  '<section class="ptInspect" aria-label="Packet inspector"><div class="ptHero"><div class="ptPhase"></div><h2></h2><div class="ptContext"></div><p></p></div>'+
  '<div class="ptResult" hidden></div><div class="ptListHead"><span>Packet inspector</span><small>Example route and values</small></div><div class="ptFields"></div></section></div>'+
  '<nav class="ptTimeline" id="ptPackets" aria-label="Packets in order" hidden><div class="ptListHead">'+story.packets.length+' packets'+button('packets','close','Close packet list')+'</div>'+timeline+'</nav>'+
  '<div class="ptDock"><input type="range" min="0" max="'+(events.length-1)+'" step="1" value="0" aria-label="Position in story">'+
  '<div class="ptControls">'+button('replay','replay','Replay from the beginning')+button('prev','back','Previous hop')+button('toggle','play','Play','class="primary"')+button('next','next','Next hop')+
  '<span class="ptPosition"></span><select aria-label="Playback speed">'+[.5,1,1.5,2,4].map(v=>'<option '+(v===speed?'selected':'')+' value="'+v+'">'+v+'×</option>').join('')+'</select>'+
  '<span class="ptHelp">Space to play or pause · ← → to step</span></div></div>'+
  '<section class="ptAbout" hidden><div class="row"><h2>About this story</h2>'+button('dismiss','close','Back to packet')+'</div><p>'+esc(story.intro)+'</p><h3>Starting conditions</h3><p>'+esc(story.assumptions)+'</p><h3>How to read the route</h3><p>These are teaching examples with selected packets and expanded hops. Playback time is for reading. Atlas keeps the whole exchange in view. Flow arranges the same devices in a simplified diagram. Orange marks the active hop. Teal shows where this packet has been and blue shows where it will go. Grey links belong to other packets. Dashed lines mark illustrative spans and inferred AS handoffs. Select a network name to jump to its first hop in this packet. A service can use several networks. An exchange that only switches Ethernet frames adds no AS hop. Select a symbol or line to visit its step. Use 0 to fit the route. A connection’s badge covers its role on the map. A control arrow may point to a dependency. The moving packet follows the direction of this particular request or reply. Addresses, session values and routing choices are illustrative.</p><h3>Protocol and product references</h3>'+
  story.sources.map(([label,url])=>'<a class="link" href="'+esc(url)+'" target="_blank" rel="noopener noreferrer">'+esc(label)+' ↗</a>').join('')+
  '<h3>Atlas roles in this story</h3>'+Object.entries(story.nodes).map(([k,[name,id]])=>'<div class="ptRole"><b>'+esc(name)+'</b>'+(id?badge(N[id].e)+'<span>'+esc(N[id].t+' · '+G[N[id].g].title)+'</span>':'<span>Example endpoint</span>')+'</div>').join('')+'</section></div>';
  list=Array.from(dialog.querySelectorAll('[data-packet]'));
  atlas=true;dialog.classList.remove('ptWide');
  if(!dialog.open)dialog.showModal();
  route=routeMap(story,events);
  const start=enter&&packetNetworks(story.packets[0]).find(step=>step.asn===enter);
  seek(start?Math.max(0,start.i-1):0);q('[data-pt="toggle"]').focus({preventScroll:true})
 }
 function drawing(ev){
  const {hop:[a,b],wire,h,p,j}=ev,edge=E[wire];
  q('.ptStatus b').textContent='Hop '+(h+1)+' of '+p.hops.length;
  q('.ptStatus h3').textContent=role(story,a)+' → '+role(story,b);
  q('[data-pt="flow"]').setAttribute('aria-pressed',String(!atlas));
  q('[data-pt="map"]').setAttribute('aria-pressed',String(atlas));
  q('[data-pt="packets"] span').textContent='Packet '+(j+1)+' / '+story.packets.length+' · '+p.name;
  const handoff=networkBar(ev);
  q('.ptCaption').innerHTML=handoff?'Inferred AS handoff':edge?esc(edge.t)+' '+badge(edge.e):'Illustrative span';
  q('.ptCaption').classList.toggle('ptBoundary',!!handoff);
  const strip=q('.ptHops');
  strip.innerHTML=p.hops.length<2?'':'<span>'+esc(role(story,p.hops[0][0]))+'</span>'+p.hops.map(([x,y],i)=>
   '<span aria-hidden="true">→</span><button data-hop="'+i+'" title="'+esc(role(story,x)+' → '+role(story,y))+'" aria-label="Hop '+(i+1)+' to '+esc(role(story,y))+'" aria-pressed="'+(i===h)+'">'+esc(role(story,y))+'</button>').join('');
  const target=strip.querySelector('[aria-pressed=true]');
  if(target)strip.scrollLeft=target.offsetLeft+(target.offsetWidth-strip.clientWidth)/2;
  route.show(ev);move()
 }
 function move(){
  route.move(time);
  q('.ptStage').style.setProperty('--progress',(time*100)+'%')
 }
 function updateControls(){
  const toggle=q('[data-pt="toggle"]');
  const label=playing?'Pause':done?'Replay':'Play';
  toggle.setAttribute('aria-label',label);toggle.title=label;
  toggle.innerHTML=icon(playing?'pause':done?'replay':'play')+label;
  q('[data-pt="prev"]').disabled=!index;
  q('[data-pt="next"]').disabled=index===events.length-1;
  q('.ptPosition').textContent=done?'Complete':'Step '+(index+1)+' / '+events.length;
  dialog.classList.toggle('ptDone',done);
  q('.ptResult').hidden=index!==events.length-1;
 }
 function render(){
  const ev=events[index],{p,j,h,hop}=ev,prev=h?p.hops[h-1]:null;
  const body=q('.ptBody'),readingFields=body.scrollTop>0&&q('.ptInspect').getBoundingClientRect().top<=q('.ptStage').getBoundingClientRect().bottom+12;
  const intro=index===0?story.intro:'';
  q('.ptPhase').textContent='Packet '+(j+1)+' / '+story.packets.length+'   ·   '+p.phase;
  q('.ptHero h2').textContent=p.name;
  q('.ptHero p').textContent=p.story;
  q('.ptContext').hidden=!intro;
  q('.ptContext').textContent=intro;
  drawing(ev);
  q('.ptExplain').innerHTML='<p>'+esc(hop[7])+'</p>';
  q('.ptResult').innerHTML='<strong>Result</strong><p>'+esc(story.outcome)+'</p>';
  const changed=layers.map((_,i)=>prev&&prev[i+2]!==hop[i+2]);
  const diff=changed.filter(Boolean).length;
  q('.ptFields').innerHTML='<p class="ptDiff">'+(prev?(diff?diff+' '+(diff===1?'layer updated':'layers updated')+' at '+esc(role(story,hop[0])):'Same fields as the previous hop'):'New packet · '+esc(role(story,hop[0])))+'</p>'+
    layers.map((name,i)=>'<div class="ptLayer'+(changed[i]?' ptChanged':'')+'"><div><strong>'+name+'</strong>'+(changed[i]?'<span>Changed</span>':'')+'</div><p>'+esc(hop[i+2])+'</p>'+
    (changed[i]?'<details><summary>Before this hop</summary><p>'+esc(prev[i+2])+'</p></details>':'')+'</div>').join('');

  const range=q('input[type="range"]');range.value=index;range.setAttribute('aria-valuetext','Packet '+(j+1)+', hop '+(h+1));
  for(const el of list)el.removeAttribute('aria-current');
  const active=list[j];active.setAttribute('aria-current','step');
  q('.ptHop').scrollTop=0;q('.ptInspect').scrollTop=0;
  updateControls();
  body.scrollTop=readingFields?q('.ptHop').offsetHeight:0
 }
 function timeline(visible){
  const nav=q('.ptTimeline'),trigger=q('[data-pt="packets"]');
  nav.hidden=!visible;
  trigger.setAttribute('aria-expanded',String(visible));
  if(visible){
   pause();
   const active=list[events[index].j];
   nav.scrollTop=Math.max(0,active.offsetTop-nav.clientHeight*.35);
   active.focus({preventScroll:true})
  }else trigger.focus({preventScroll:true})
 }
 function seek(to){
  pause();index=clip(to,0,events.length-1);time=0;done=false;render()
 }
 function pause(){
  cancelAnimationFrame(frameId);playing=false;
  if(dialog.open)updateControls()
 }
 function tick(now){
  if(!playing||!dialog.open)return;
  // Playback is paced for reading, independent of packet transmission times.
  const ev=events[index],duration=clip(1850+(ev.hop[7].length+(ev.h?0:ev.p.story.length))*13,3000,6500);
  time=Math.min(1,time+Math.min(160,now-clock)*speed/duration);clock=now;move();
  if(time>=1){
   if(index===events.length-1){done=true;pause();return}
   time=0;index++;render()
  }
  frameId=requestAnimationFrame(tick)
 }
 function play(replay=false){
  if(replay||done)seek(0);
  if(playing)return;
  clock=performance.now();playing=true;updateControls();frameId=requestAnimationFrame(tick)
 }
 function toggle(){if(playing)pause();else play()}
 function dismiss(){q('.ptAbout').hidden=true;q('[data-pt="about"]').focus()}
 function exit(back){
  pause();route?.dispose();route=null;dialog.close();dialog.replaceChildren();
  if(!back)closeView();
  else if(sectionActive!=='stories')actions.stories()
 }
 function about(){
  pause();q('.ptAbout').hidden=false;q('.ptAbout').scrollTop=0;q('[data-pt="dismiss"]').focus()
 }
 function switchMode(value){atlas=value;route.place();drawing(events[index])}
 function wide(){
  const on=dialog.classList.toggle('ptWide'),btn=q('[data-pt="wide"]');
  btn.title=on?'Restore inspector':'Expand route';
  btn.setAttribute('aria-label',btn.title);btn.innerHTML=ico(on?'exit':'full');
  route.resize()
 }
 const controls={toggle,wide,packets:()=>timeline(q('.ptTimeline').hidden),
   bigger:()=>route.zoom(1.45),smaller:()=>route.zoom(1/1.45),fit:()=>route.zoom(0),
   replay:()=>play(true),prev:()=>seek(index-1),next:()=>seek(index+1),
   flow:()=>switchMode(false),map:()=>switchMode(true),menu:()=>exit(true),close:()=>exit(false),about,dismiss};
 dialog.addEventListener('click',e=>{
  const btn=e.target.closest('button');
  if(!q('.ptTimeline').hidden&&btn?.dataset.pt!=='packets')timeline(false);
  if(!btn)return;
  const d=btn.dataset;
  if(!q('.ptAbout').hidden&&d.pt!=='dismiss'){dismiss();return}
  if(d.pt)controls[d.pt]();
  if(d.hop!=null)seek(first[events[index].j]+Number(d.hop));
  if(d.packet!=null)seek(first[Number(d.packet)])
 });
 dialog.addEventListener('input',e=>{
  if(e.target.matches('input[type="range"]'))seek(Number(e.target.value));
  if(e.target.matches('.ptDock select'))speed=Number(e.target.value);
 });
 dialog.addEventListener('cancel',e=>{
  e.preventDefault();if(!q('.ptAbout').hidden)dismiss();else if(!q('.ptTimeline').hidden)timeline(false);else if(dialog.classList.contains('ptWide'))wide();else exit(true)
 });
 document.addEventListener('click',e=>{
  const target=e.target.closest('button');
  if(!target||!inside.contains(target))return;
  if(target.dataset.story!=null)open(+target.dataset.story,+target.dataset.enter);
 });
 dialog.addEventListener('keydown',e=>{
  e.stopPropagation();
  if(e.metaKey||e.ctrlKey||e.altKey||!q('.ptAbout').hidden||e.target.matches('select,input'))return;
  const k=e.key;
  if(!q('.ptTimeline').hidden)return;
  if(k==='0'||k==='+'||k==='='||k==='-'){
   e.preventDefault();route.zoom(k==='0'?0:k==='-'?1/1.45:1.45)
  }
  if(k===' '&&!e.target.closest('summary')){e.preventDefault();toggle()}
  if(k==='ArrowLeft'||k==='ArrowRight'){e.preventDefault();seek(index+(k==='ArrowRight'?1:-1))}
  if(k==='Home'||k==='End'){e.preventDefault();seek(k==='Home'?0:events.length-1)}
 });
 document.addEventListener('visibilitychange',()=>{if(document.hidden&&dialog.open)pause()});
 window.addEventListener('beforeprint',pause);
 return {shelf,open}
})();
