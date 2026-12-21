async page=>{
 await page.setViewportSize({width:1550,height:940});
 await page.reload();await page.evaluate(()=>document.fonts.ready);
 const errors=[],results={};
 page.on('pageerror',err=>errors.push(String(err)));
 const ensure=(ok,key)=>{if(!ok)errors.push(key)};
 const screen=name=>page.screenshot({path:'output/playwright/atlas-'+name+'.png'});
 const click=q=>page.locator(q).first().click({timeout:4000});
 results.labels=await page.evaluate(()=>{
  normal('orange');
  const gaps=[],duplicates=[],overlap=[],outside=[],ids=new Set(),boxes=[];
  const touches=([x,y,w,h],[a,b,c,d])=>x<a+c-.05&&x+w>a+.05&&y<b+d-.05&&y+h>b+.05;
  for(const el of $$('.wire-label')){
   const i=+el.dataset.label;
   if(ids.has(i))duplicates.push(i);
   ids.add(i);
   const rect=el.querySelector('rect');
   const b=['x','y','width','height'].map(k=>+rect.getAttribute(k));
   for(const [j,other] of boxes)if(touches(b,other))overlap.push([j,i]);
   if(b[0]<0||b[1]<0||b[0]+b[2]>D.w||b[1]+b[3]>D.h)outside.push(i);
   boxes.push([i,b]);
   if(el.querySelector('text').textContent!==E[i].t)gaps.push(i);
  }
  E.forEach((v,i)=>{if(!ids.has(i))gaps.push(i)});
  return {count:ids.size,gaps,duplicates,overlap,outside}
 });
 for(const key of ['gaps','duplicates','overlap','outside'])ensure(!results.labels[key].length,'labels '+key);
 await click('header [data-act="library"]');
 await page.locator('#choose').selectOption('review');
 results.unconfirmed=await page.locator('#inside a.link').count();
 ensure(results.unconfirmed===await page.evaluate(()=>L.filter(v=>!v.check.ok).length),'unconfirmed count');
 await page.locator('#filter').fill('404');
 ensure(await page.locator('#inside .httpCheck.uncertain').first().textContent().then(s=>s.includes('404')),'missing Orange source');
 await screen('sources-review');
 await page.locator('#filter').fill('');
 await page.locator('#choose').selectOption('ok');
 results.ok=await page.locator('#inside a.link').count();
 ensure(results.ok+results.unconfirmed===await page.evaluate(()=>L.length),'receipt count');
 await page.evaluate(()=>showNode('o_waw'));
 ensure(!(await page.locator('#inside [data-section="0"]').textContent()).includes('Platform specification'),'scope in overview');
 ensure((await page.locator('#inside .equipment').textContent()).includes('PTX10001-36MR'),'equipment on click');
 await click('[data-pane="2"]');
 ensure((await page.locator('#inside [data-section="2"]').innerText()).includes('Platform specification'),'scoped equipment');
 await page.evaluate(()=>showEdge(E.findIndex(e=>e.id==='hq.vpn')));
 ensure((await page.locator('#inside .handoff').textContent()).includes('210'),'VRF details');
 await screen('link-proof');
 results.handoffs=await page.evaluate(()=>{
  const wrong=[];let total=0;
  for(const e of E.flatMap(e=>e.cases||[e]).filter(e=>e.headers)){
   for(const reverse of e.both?[false,true]:[false]){
    const el=document.createElement('div');el.innerHTML=linkStack(e,reverse);
    const [wire,a,b,note]=e.headers;
    if(el.querySelector('b').textContent!==wire||el.querySelector('span').textContent!==(reverse?b+' → '+a:a+' → '+b)||el.querySelector('p')?.textContent!==note)wrong.push(e.id);
    total++;
   }
  }
  return {total,wrong}
 });
 ensure(!results.handoffs.wrong.length,'reversed handoff');
 await page.evaluate(()=>{normal('orange');failure();$('#top [data-result="out"]').click()});
 const projection=page.locator('#inside details').filter({hasText:'Proposed load'}).first();
 ensure((await projection.textContent()).includes('Gb/s peak'),'load projection');
 await projection.locator('summary').click();
 const save=async key=>{
  const event=page.waitForEvent('download',{timeout:5000});
  await click('#inside [data-kitdownload="'+key+'"]');
  const dl=await event;await dl.saveAs('output/playwright/'+dl.suggestedFilename())
 };
 await save('operations/projected-load.csv');
 await click('#inside [data-mfile="operations/acceptance.md"]');
 ensure((await page.locator('#inside pre').textContent()).includes('Physical plant'),'acceptance plan');
 await save('operations/acceptance.md');
 await page.evaluate(()=>normal('orange'));
 if(errors.length)throw Error(JSON.stringify({errors,results}));
 return results
}
