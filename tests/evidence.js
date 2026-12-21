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
 // Exercise the citation markup used in inspectors without a separate library.
 results.references=await page.evaluate(()=>{
  const holder=document.createElement('div'),wrong=[];
  holder.innerHTML=refs(L.map((_,i)=>i));
  const links=holder.querySelectorAll('a.link');
  for(const [i,ref] of L.entries()){
   const link=links[i],status=link?.querySelector('.httpCheck');
   if(link?.getAttribute('href')!==ref.url||!status||
      status.classList.contains('uncertain')===ref.check.ok||
      ref.check.status&&!status.textContent.includes('HTTP '+ref.check.status))wrong.push(i)
  }
  return {total:links.length,unconfirmed:holder.querySelectorAll('.httpCheck.uncertain').length,wrong}
 });
 ensure(results.references.total===await page.evaluate(()=>L.length)&&!results.references.wrong.length,'reference URLs and HTTP receipts');
 await page.evaluate(()=>showNode('o_waw'));
 ensure(await page.locator('#top [data-pane]').count()===2,'Only Overview and Connections tabs');
 ensure(await page.locator('#inside details.references:not([open])').count()===1,'References collapsed in overview');
 ensure((await page.locator('#inside .equipment').textContent()).includes('PTX10001-36MR'),'equipment on click');
 await click('details.references > summary');
 ensure((await page.locator('details.references > summary').innerText()).includes('References'),'contextual references');
 ensure((await page.locator('details.references').innerText()).includes('Platform specification'),'scoped equipment');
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
 await page.evaluate(()=>showNode('net_meta'));
 await click('details.references > summary');
 const references=await page.locator('details.references a.link:visible').evaluateAll(els=>els.map(el=>el.href));
 ensure(references.some(url=>url.includes('peeringdb.com/asn/32934')),'Meta identity citation');
 ensure(references.some(url=>url.includes('stat.ripe.net/data/bgp-state/')),'RIPE route citation');
 await screen('meta-references');
 await page.evaluate(()=>normal('orange'));
 if(errors.length)throw Error(JSON.stringify({errors,results}));
 return results
}
