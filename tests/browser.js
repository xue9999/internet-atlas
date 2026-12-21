async page=>{
 await page.setViewportSize({width:1440,height:910});
 await page.reload();
 await page.context().setOffline(true);
 let errors=[];
 const caught=e=>errors.push(String(e));page.on('pageerror',caught)
 const stats=await page.evaluate(async()=>{
  const results={},fails=[],ensure=(ok,label)=>{if(!ok)fails.push(label)}
  await document.fonts.ready;
  results.total=[arr.length,E.length,D.stories.length,L.length];results.srcDupes=L.length-new Set(L.map(v=>v.url)).size;
  results.clipped=$$('[data-limit]').filter(a=>a.getComputedTextLength()>+a.dataset.limit+2).map(a=>a.textContent).slice(0,20);
  let linklabels=$$('.wire-label');results.labelCount=linklabels.length;ensure(results.labelCount===E.length,"wire label count");
  let iconclash=[];
  for(const node of $$('.node')){let i=node.querySelector('use'),a=i.getBoundingClientRect(),b=node.querySelector('.n-title').getBoundingClientRect();if(a.bottom>b.top+1)iconclash.push(node.dataset.node)}
  results.iconclash=iconclash;
  const btn=k=>document.querySelector('[data-act="'+k+'"]').click();
  const noRetiredTools=label=>{
   const retired='[data-path],[data-step],[data-file],[data-mfile],[data-obsasn],[data-obspath],[data-obstrace],[data-pt="journeys"],#tracker';
   ensure(!document.querySelector(retired),'Retired link in '+label);
   for(const el of $$('#panel [data-act]'))ensure(Object.hasOwn(actions,el.dataset.act),'Unknown action '+el.dataset.act);
  };
  const expected=['svg','print','export','nodes','edges'];
  for(const key of ['paths','kit','library','ris','topics','failure','bom','walkcsv','refcsv','raw','labzip','metrozip'])ensure(!(key in actions),'Retired action '+key);
  for(let id of ['find','networks','terms','stories','jump','help','save','legend']){
    btn(id);noRetiredTools(id);
    if(id==='save'){
     results.exports=$$('#inside [data-act]').map(el=>el.dataset.act);
     ensure(results.exports.join(' ')==expected.join(' '),'Export menu');
    }
    ensure(!panel.hidden&&sectionActive===id,'open '+id);btn('close');
  }
  for(const [id,n] of Object.entries(N)){
    showNode(id,false);noRetiredTools(id);ensure(inside.querySelectorAll('a.link').length===n.r.length&&topbar.innerText.includes(n.t.replace(/\s+/g,' ')),'node '+id)
  }
  for(let i=0;i<E.length;i++){
    showEdge(i,false);noRetiredTools(i);ensure(inside.querySelectorAll('a.link').length===E[i].r.length&&edgesIndex.get(i).classList.contains('pick'),'edge '+i)
  }
  results.networks=D.systems.length;
  results.fonts=document.fonts.check('600 14px '+getComputedStyle(document.body).fontFamily);
  ensure(results.fonts&&results.clipped.length===0&&results.iconclash.length===0,'type or icon sizing');
  normal('orange');return {results,errors:fails.slice(0,22),nErrors:fails.length}
 });
 for(const k of ['svg','nodes','edges','export']){
   if(!await page.locator('#inside [data-act="'+k+'"]').count())await page.locator('header [data-act="save"]').click()
   const event=page.waitForEvent('download',{timeout:5000});
   await page.locator('#inside [data-act="'+k+'"]').click();
   let dl=await event;await dl.saveAs('output/playwright/'+dl.suggestedFilename())
 }
 page.off('pageerror',caught)
 await page.context().setOffline(false)
 if(stats.nErrors||errors.length)throw Error(JSON.stringify({stats,errors}));
 return {stats,errors}
}
