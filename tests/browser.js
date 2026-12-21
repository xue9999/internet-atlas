async page=>{
 await page.context().setOffline(true);
 let errors=[];
 const caught=e=>errors.push(String(e));page.on('pageerror',caught)
 const stats=await page.evaluate(async()=>{
  const results={},fails=[],ensure=(ok,label)=>{if(!ok)fails.push(label)}
  await document.fonts.ready;
  results.total=[arr.length,E.length,P.length,L.length];results.srcDupes=L.length-new Set(L.map(v=>v.url)).size;
  results.clipped=$$('[data-limit]').filter(a=>a.getComputedTextLength()>+a.dataset.limit+2).map(a=>a.textContent).slice(0,20);
  let linklabels=$$('.wire-label');results.labelCount=linklabels.length;ensure(results.labelCount===E.length,"wire label count");
  let iconclash=[];
  for(const node of $$('.node')){let i=node.querySelector('use'),a=i.getBoundingClientRect(),b=node.querySelector('.n-title').getBoundingClientRect();if(a.bottom>b.top+1)iconclash.push(node.dataset.node)}
  results.iconclash=iconclash;
  const btn=k=>document.querySelector('[data-act="'+k+'"]').click();
  for(let id of ['kit','ris','find','library','paths','jump','help','save']){
    btn(id); ensure(!panel.hidden&&sectionActive===id,'open '+id);btn('close');
  }
  for(const [id,n] of Object.entries(N)){
    showNode(id,false);ensure(inside.querySelectorAll('a.link').length===n.r.length&&topbar.innerText.includes(n.t.replace(/\s+/g,' ')),'node '+id)
  }
  for(let i=0;i<E.length;i++){
    showEdge(i,false);ensure(inside.querySelectorAll('a.link').length===E[i].r.length&&edgesIndex.get(i).classList.contains('pick'),'edge '+i)
  }
  let steps=0;
  for(let i=0;i<P.length;i++){
    run(i);let p=P[i];
    ensure($$('[data-step]').length===p.p.length&&$$('.node.active').length===new Set(p.p).size,'trace '+i)
    for(let id=0;id<p.p.length;id++){
      step(id);steps++;ensure(sel===p.p[id]&&$('.node.pick').dataset.node===p.p[id]&&!track.hidden,'step '+i+' '+id)
    }clearPath();
  }
  results.steps=steps;
  results.physicalLabels=cables.filter(c=>$('[data-label="'+c.i+'"]')).length;
  ensure(results.physicalLabels===14,'missing patch labels');results.continuity=0;
  failure();
  for(let f=0;f<faults.length;f++){
   $('#Fault').value=f;
   for(let a of 'ab')for(let b of 'cd'){
    $('#Client').value=a;$('#Service').value=b;$('#Fault').onchange();
    const p=possible(faults[f],a,b);
    ensure(p&&!p.p.includes(faults[f].site)&&!p.links.includes(faults[f].omit)&&$$('.wire.active').length===p.links.length,'continuity '+f+a+b);
    results.continuity++;
   }
  }
  clearPath();
  termsView();topics();bom();kitFile('README.md');
  results.lab=Object.keys(D.files).length;results.bom=D.bom.rows.length;results.patches=D.bom.wires.length;
  results.ris=D.ris.bgp_state.length;results.fonts=document.fonts.check('600 14px '+getComputedStyle(document.body).fontFamily);
  ensure(results.fonts&&results.clipped.length===0&&results.iconclash.length===0,'type or icon sizing');
  normal('orange');return {results,errors:fails.slice(0,22),nErrors:fails.length}
 });
 for(const k of ['svg','nodes','edges','export','refcsv','labzip','bomcsv','wirecsv','faultcsv','raw']){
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
