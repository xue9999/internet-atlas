async page=>{
 await page.setViewportSize({width:1440,height:910});
 await page.reload();await page.evaluate(()=>document.fonts.ready);
 const errors=[],catchError=e=>errors.push(String(e));page.on('pageerror',catchError);
 const check=(v,m)=>{if(!v)throw Error(m)};
 const click=q=>page.locator(q).first().click({timeout:4000});
 const screen=k=>page.screenshot({path:'output/playwright/atlas-trace-'+k+'.png',animations:'disabled'});
 await click('header [data-act="networks"]');
 check(await page.locator('.systemRow').count()===14,'Featured operators');
 await screen('networks');
 await click('rect.featuredAS[data-focus="net_chat"]');
 check(await page.locator('.pick').getAttribute('data-node')==='net_chat','Clickable network area');
 await click('#top [data-act="previous"]');
 await page.locator('#filter').fill('AS32934');
 check(await page.locator('.systemRow').count()===1,'ASN lookup');
 await click('.systemRow');
 check(await page.locator('.pick').getAttribute('data-node')==='net_chat','Locate WhatsApp in Meta');
 await click('.systemLinks [data-go="ix_meta"]');
 check(await page.locator('.pick').getAttribute('data-node')==='ix_meta','Separate TPIX interface');
 await click('header [data-act="networks"]');
 await click('[data-enter="32934"]');
 const networks=()=>page.locator('.ptNetworks [data-network]').evaluateAll(items=>items.map(el=>el.dataset.network).join(' '));
 check(await networks()==='5617 1299 32934','Phone → Meta AS sequence');
 check(await page.locator('.ptReceive').getAttribute('data-actor')==='meta','Handoff shortcut');
 check(await page.locator('.ptHandoff').count()===1&&await page.locator('.ptBoundary').isVisible(),'Inferred handoff');
 await screen('handoff');
 await click('[data-pt="flow"]');await screen('handoff-flow');
 await click('[data-pt="next"]');
 check(await page.locator('.ptReceive').getAttribute('data-actor')==='service'&&await page.locator('.ptHandoff').count()===0,'Same-AS delivery');
 await click('[data-pt="next"]');
 check(await networks()==='32934 1299 5617','Reply AS sequence');
 await click('[data-network="1299"]');
 check(await page.locator('.ptReceive').getAttribute('data-actor')==='transit'&&await page.locator('.ptHandoff').count()===1,'Network seek in reverse');
 await click('[data-pt="close"]');
 await click('header [data-act="stories"]');
 await screen('gallery');
 const count=await page.locator('#inside .ptShelf [data-story]').count();
 check(count>=20&&count===await page.evaluate(()=>D.stories.length),'Story count');
 check(await page.locator('#inside [data-path],.ptJourneys,[data-pt="journeys"],#tracker').count()===0,'Unexpected journey controls');
 check(!/map journeys/i.test(await page.locator('#panel').innerText()),'Journey listing in gallery');
 await page.locator('#filter').fill('zzzz-unmatched-story');
 check(await page.locator('#inside [data-story]').count()===0&&!!(await page.locator('#inside').innerText()).trim(),'No matching stories message');
 await click('#inside [data-act="resetStories"]');
 check(await page.locator('#inside [data-story]').count()===count&&await page.locator('#filter').inputValue()==='','Reset story filters');
 await page.locator('#filter').fill('WhatsApp');
 await click('[data-story="0"]');await screen('start');
 const point=()=>page.locator('.ptToken').getAttribute('transform');
 const start=await point();
 await click('[data-pt="toggle"]');
 await page.waitForFunction(t=>document.querySelector('.ptToken').getAttribute('transform')!==t,start,{timeout:3500});
 await click('[data-pt="toggle"]');
 const paused=await point();await page.waitForTimeout(170);check(paused===await point(),'Pause');
 const frame=()=>page.locator('.ptVector').getAttribute('viewBox');
 const startFrame=await frame();
 await click('[data-pt="next"]');await click('[data-actor="anchor"] .ptRim');await screen('change');
 check(await page.locator('.ptPosition').innerText()==='Step 3 / 78','Actor jump');
 await click('[data-hop="4"]');check(await page.locator('.ptPosition').innerText()==='Step 5 / 78','Route jump');
 check(startFrame===await frame(),'The map moved during a hop');
 await click('.ptStageTop [data-pt="packets"]');
 await click('[data-packet="1"]');
 check(startFrame===await frame()&&await page.locator('.ptReceive').getAttribute('data-actor')==='alt','Return route');
 await screen('reply');
 await click('[data-pt="bigger"]');
 check(startFrame!==await frame(),'Zoom into route');
 await click('[data-pt="fit"]');check(startFrame===await frame(),'Reset framing');
 await click('[data-pt="flow"]');check(await page.locator('.ptActor').count()===14,'Full flow');
 await click('[data-pt="wide"]');check(!await page.locator('.ptInspect').isVisible(),'Expand route');
 await page.keyboard.press('Escape');
 await click('[data-pt="map"]');check(startFrame===await frame(),'Restore Atlas');
 await click('[data-actor="peer"] .ptRim');
 check(await page.locator('.ptReceive').getAttribute('data-actor')==='peer','Jump to another packet');
 await click('[data-pt="prev"]');
 await click('[data-pt="about"]');await screen('references');
 await page.keyboard.press('Escape');
 await page.keyboard.press('ArrowRight');await page.keyboard.press('ArrowLeft');
 await click('[data-pt="replay"]');await click('[data-pt="toggle"]');
 check((await page.locator('.ptPosition').innerText()).startsWith('Step 1 '),'Restart');
 await click('[data-pt="menu"]');
 check((await page.locator('#filter').inputValue())==='WhatsApp','Back to search');
 await page.locator('#filter').fill('');
 // The background is a local snapshot of the same Atlas. Check it can
 // load offline, without depending on the user's layer selections.
 await page.context().setOffline(true);
 try{
  await page.evaluate(async()=>{
   packetPlayer.open(0);
   const img=new Image(),bg=getComputedStyle($('.ptTerrain')).backgroundImage;
   img.src=bg.slice(5,-2);await img.decode();
   if(img.naturalWidth!==D.w||img.naturalHeight!==D.h)throw Error('Atlas backdrop');
   $('[data-pt="menu"]').click()
  })
 }finally{await page.context().setOffline(false)}
 const geometry=await page.evaluate(()=>{
  let mapped=0,examples=0,reversed=0,updates=0,roles=0,spans=0;
  const player=$('#packetPlayer'),q=s=>player.querySelector(s),assert=(v,m)=>{if(!v)throw Error(m)};
  for(const [i,s]of D.stories.entries()){
   packetPlayer.open(i);
   assert(q('#storyTitle').textContent===s.title,s.id);
   assert(player.querySelectorAll('.ptAbout a').length===s.sources.length,'sources '+s.id);
   const svg=q('.ptVector'),frame=svg.getAttribute('viewBox'),bounds=svg.getBoundingClientRect();
   const span=(hop,w)=>w<0?hop.slice(0,2).sort().join('/'):'wire-'+w;
   const keys=new Set(s.packets.flatMap(p=>p.hops.map((hop,k)=>span(hop,p.links[k]))));
   const actors=Object.keys(s.nodes);
   roles+=actors.length;spans+=keys.size;
   const full=(el,desc)=>{
    assert(el,desc+' exists');
    const r=el.getBoundingClientRect();
    assert(r.left>=bounds.left-1&&r.right<=bounds.right+1&&r.top>=bounds.top-1&&r.bottom<=bounds.bottom+1,desc+' fit')
   };
   assert(svg.classList.contains('ptAtlas')&&q('.ptStageTop [data-pt="map"]').getAttribute('aria-pressed')==='true',s.id+' default map');
   assert(svg.querySelectorAll('.ptEdge').length===keys.size&&svg.querySelectorAll('.ptActor').length===actors.length,s.id+' complete story');
   for(const k of keys)full(q('[data-span="'+k+'"] .ptLine'),s.id+' '+k);
   for(const k of actors)full(q('[data-actor="'+k+'"]'),s.id+' '+k);
   const at=(path,f)=>path.getPointAtLength(f*path.getTotalLength()).matrixTransform(path.getScreenCTM());
   const origin=el=>new DOMPoint(0,0).matrixTransform(el.getScreenCTM());
   const near=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y)<.8;
   const pin=k=>origin(q('[data-actor="'+k+'"]'));
   const graph=Array.from(svg.querySelectorAll('.ptActor'),el=>el.getAttribute('transform'));
   for(const [j,p] of s.packets.entries()){
    q('[data-packet="'+j+'"]').click();
    for(const [h,hop]of p.hops.entries()){
     if(h)q('[data-pt="next"]').click();
     const key=s.id+' '+j+' '+h,edge=E[p.links[h]];
     assert(q('.ptHero h2').textContent===p.name&&q('.ptExplain p').textContent===hop[7],key+' narration');
     if(p.hops.length>1)assert(q('.ptHops [aria-pressed="true"]').textContent===s.nodes[hop[1]][0],key+' highlighted hop');
     const shown=Array.from(player.querySelectorAll('.ptLayer>p')).map(el=>el.textContent);
     assert(JSON.stringify(shown)===JSON.stringify(hop.slice(2,7)),key+' headers');
     assert(q('.ptVector').getAttribute('aria-label')===s.title+' · '+s.nodes[hop[0]][0]+' → '+s.nodes[hop[1]][0],key+' endpoint names');
     let changes=0;
     if(h)for(let f=0;f<5;f++)if(hop[f+2]!==p.hops[h-1][f+2]){
      changes++;const el=player.querySelectorAll('.ptLayer')[f].querySelector('details p');
      assert(el&&el.textContent===p.hops[h-1][f+2],key+' previous value')
     }
     assert(changes===player.querySelectorAll('.ptChanged').length,key+' changes');updates+=changes;
     assert(svg.getAttribute('viewBox')===frame&&svg.querySelectorAll('.ptActor').length===graph.length&&
       Array.from(svg.querySelectorAll('.ptActor')).every((n,k)=>n.getAttribute('transform')===graph[k]),key+' stable scene');
     const expected=new Map(p.hops.map((t,k)=>[span(t,p.links[k]),k===h?'now':k<h?'passed':'ahead']));
     for(const line of svg.querySelectorAll('.ptEdge')){
      assert((expected.get(line.dataset.span)||'other')===line.dataset.state,key+' branch status')
     }
     const path=q('.ptTravel'),g=path.parentNode;
     assert(svg.querySelectorAll('.ptTravel').length===1&&g.dataset.state==='now'&&
       g.dataset.span===span(hop,p.links[h])&&path.getTotalLength()>0,key+' active wire');
     assert(q('.ptReceive').dataset.actor===hop[1]&&q('.ptReceive').dataset.state==='now',key+' highlighted receiver');
     assert(q('[data-actor="'+hop[0]+'"]').dataset.state==='now',key+' highlighted sender');
     const reverse=!near(pin(hop[0]),at(path,0));
     assert(near(pin(hop[0]),at(path,reverse?1:0))&&near(pin(hop[1]),at(path,reverse?0:1)),key+' actor positions');
     assert(near(at(path,reverse?.72:.28),origin(q('.ptToken'))),key+' direction');
     if(edge){
      mapped++;
      const d=edgesIndex.get(p.links[h]).querySelector('.ink').getAttribute('d');
      assert(path.getAttribute('d').includes('L'+d.slice(1)+'L')&&!g.classList.contains('ptExample'),key+' original Atlas wire');
      assert(reverse===(s.nodes[hop[0]][1]===edge.b),key+' Atlas direction');
      if(reverse)reversed++
     }else{
      examples++;
      assert(svg.classList.contains('ptAtlas')&&g.classList.contains('ptExample')&&q('.ptCaption').textContent.includes('Illustrative'),key+' illustrative on map')
     }
    }
   }
   assert(!q('.ptResult').hidden&&q('.ptResult p').textContent===s.outcome,s.id+' final result');
   q('[data-pt="menu"]').click()
  }
  return {mapped,examples,reversed,updates,roles,spans}
 });
 // Exercise the real playback loop for every event. Supply virtual frame
 // timestamps here, keeping the visible play/pause test above on real time.
 const playback=await page.evaluate(()=>{
  const request=window.requestAnimationFrame,cancel=window.cancelAnimationFrame;
  const reports=[],q=s=>document.querySelector('#packetPlayer '+s);
  let frame=null,number=0;
  try{
   window.requestAnimationFrame=fn=>{frame=fn;return ++number};
   window.cancelAnimationFrame=()=>{frame=null};
   for(const [i,s] of D.stories.entries()){
    packetPlayer.open(i);
    const speed=q('.ptDock select');speed.value='4';speed.dispatchEvent(new Event('input',{bubbles:true}));
    q('[data-pt="toggle"]').click();
    let now=performance.now(),seen=new Set(),iter=0;
    const steps=s.packets.reduce((n,p)=>n+p.hops.length,0);
    const frameBox=q('.ptVector').getAttribute('viewBox');
    const hops=s.packets.flatMap(p=>p.hops);
    const loc=el=>new DOMPoint(0,0).matrixTransform(el.getScreenCTM());
    let last='';
    while(frame&&iter++<steps*20){
     const step=q('input[type="range"]').value;
     if(step!==last){
      if(frameBox!==q('.ptVector').getAttribute('viewBox'))throw Error('Playback camera '+s.id);
      if(last!==''&&hops[last][1]===hops[step][0]){
       const sender=loc(q('[data-actor="'+hops[step][0]+'"]')),start=loc(q('.ptToken'));
       if(Math.hypot(sender.x-start.x,sender.y-start.y)>1)throw Error('Disconnected animation '+s.id+' '+step)
      }
      last=step
     }
     seen.add(step);
     const callback=frame;frame=null;callback(now+=160)
    }
    if(frame||seen.size!==steps||q('.ptPosition').textContent!=='Complete'||q('[data-pt="toggle"]').title!=='Replay')throw Error('Playback '+s.id+' '+seen.size+' / '+steps);
    const end=loc(q('.ptToken')),receiver=loc(q('.ptReceive'));
    if(Math.hypot(end.x-receiver.x,end.y-receiver.y)>1)throw Error('Wrong destination '+s.id);
    reports.push([s.id,s.packets.length,steps]);q('[data-pt="menu"]').click()
   }
  }finally{window.requestAnimationFrame=request;window.cancelAnimationFrame=cancel}
  return reports
 });
 await click('[data-story="4"]');
 await click('.ptStageTop [data-pt="packets"]');await click('[data-packet="9"]');await click('[data-hop="9"]');await screen('fibre');
 check(await networks()==='5617 29535 13335','TPIX is a layer 2 fabric');
 await click('[data-network="13335"]');
 check(await page.locator('.ptReceive').getAttribute('data-actor')==='cdn'&&await page.locator('.ptHandoff').count()===1,'Across the exchange');
 await click('[data-hop="9"]');
 await click('[data-pt="flow"]');await screen('flow');await click('[data-pt="menu"]');
 const frames=[];
 for(const [w,h] of [[1440,910],[1280,720],[1080,768],[768,1024],[844,390],[320,640],[390,844]]){
  await page.setViewportSize({width:w,height:h});
  frames.push(await page.evaluate(()=>{
   let frames=0,steps=0;
   const player=$('#packetPlayer'),q=s=>player.querySelector(s);
   for(const [i,s]of D.stories.entries()){
    packetPlayer.open(i);
    for(const mode of ['map','flow']){
     if(mode==='flow')q('[data-pt="flow"]').click();
     const scene=s.id+' '+mode+' '+innerWidth+'×'+innerHeight;
     const r=q('.ptDrawing').getBoundingClientRect();
     const bar=q('.ptNetworks');
     if(bar.scrollWidth>bar.clientWidth+1)throw Error('AS toolbar overflow '+scene);
     if(r.height<110||r.width>innerWidth||r.left<0||r.right>innerWidth+1)throw Error('Map size '+scene);
     if(q('.ptBody').scrollWidth>innerWidth+1||q('.ptStageTop').scrollWidth>q('.ptStageTop').clientWidth+1)throw Error('Toolbar overflow '+scene);
     const svg=q('.ptVector');
     if(svg.querySelectorAll('.ptActor').length!==Object.keys(s.nodes).length)throw Error('Missing actor '+scene);
     for(const el of svg.querySelectorAll('.ptActor,.ptLine')){
      const b=el.getBoundingClientRect();
      if(b.left<r.left-1||b.right>r.right+1||b.top<r.top-1||b.bottom>r.bottom+1)throw Error('Clipped '+scene+' '+el.getAttribute('class'))
     }
     if(innerWidth>=1080&&svg.querySelector('.ptActor .ptLabel:empty'))throw Error('Missing labels '+scene);
     if(mode==='flow'&&innerWidth===1440){
      const view=svg.getAttribute('viewBox');
      for(const [j,hop]of s.packets.flatMap(p=>p.hops).entries()){
       if(j)q('[data-pt="next"]').click();
       if(view!==svg.getAttribute('viewBox')||q('.ptReceive').dataset.actor!==hop[1]||!q('.ptTravel'))throw Error('Flow step '+scene+' '+j);
       steps++
      }
     }
     frames++
    }
    q('[data-pt="menu"]').click()
   }
   return {w:innerWidth,h:innerHeight,frames,steps}
  }))
 }
 await page.setViewportSize({width:390,height:844});
 for(const [i] of playback.entries()){
  await click('[data-story="'+i+'"]');
  if(i===2)await screen('phone');
  await page.keyboard.press('End');
  for(const mode of ['map','flow']){
   if(mode==='flow')await click('[data-pt="flow"]');
   check(await page.evaluate(()=>{
    const r=$('.ptDrawing').getBoundingClientRect();
    return r.width<=innerWidth&&r.height>180&&$$('.ptLine,.ptActor').every(el=>{
     const b=el.getBoundingClientRect();
     return b.left>=r.left-1&&b.right<=r.right+1&&b.top>=r.top-1&&b.bottom<=r.bottom+1
    })
   }),'Incomplete phone route '+i+' '+mode)
  }
  check(await page.evaluate(()=>[document.documentElement,$('#packetPlayer'),$('.ptBody'),$('.ptLesson'),$('.ptInspect'),$('.ptControls')].every(e=>e.scrollWidth<=e.clientWidth+1)),'Phone overflow '+i);
  await click('[data-pt="menu"]')
 }
 await click('#top [data-act="close"]');
 await page.setViewportSize({width:1440,height:910});await page.evaluate(()=>normal('orange'));
 page.off('pageerror',catchError);
 check(!errors.length,JSON.stringify(errors));
 return {count,geometry,playback,frames,errors}
}
