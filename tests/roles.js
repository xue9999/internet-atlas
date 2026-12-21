async page=>{
 await page.setViewportSize({width:1440,height:910});
 await page.reload();await page.evaluate(()=>document.fonts.ready);
 const ensure=(ok,msg)=>{if(!ok)throw Error(msg)};
 const click=selector=>page.locator(selector).first().click({timeout:4000});
 const screen=k=>page.screenshot({path:'output/playwright/atlas-'+k+'.png',animations:'disabled'});
 await click('header [data-act="jump"]');
 const keys=await page.locator('#inside [data-region]').evaluateAll(items=>items.map(i=>i.dataset.region));
 ensure(keys.length===18&&new Set(keys).size===18,'Each region must appear once');
 ensure(await page.locator('#inside .zone em').evaluateAll(nums=>nums.every(n=>n.getBoundingClientRect().height<30)),'Region number wrapped');
 await click('#inside [data-region="records"]');
 await screen('bgp-region');
 await click('header [data-act="home"]');
 const node=page.locator('[data-node="records_fleet"]');
 const titles=await node.textContent();
 ensure(titles.includes('IP/MPLS core routers')&&!titles.includes('MX2020'),'Role at map scale');
 await node.hover({timeout:4000});
 await page.locator('#tip .equipment').waitFor({state:'visible',timeout:3000});
 const models=['MX2020','MX2010','MX10003','MX960'];
 const hover=await page.locator('#tip').innerText();
 ensure(models.every(k=>hover.includes(k))&&hover.includes('line-card slots'),'Models on hover');
 await screen('mx-hover');
 await node.click({timeout:3000});
 await page.mouse.move(10,10);
 const detail=await page.locator('.detailsCopy').innerText();
 ensure(models.every(k=>detail.includes(k))&&detail.includes('2019'),'Models and scope in overview');
 await screen('mx-routers');
 await click('[data-pane="2"]');
 ensure(await page.locator('#inside a.link:visible').count()===5,'Five references on grouped card');
 await click('header [data-act="find"]');
 for(const k of models){
  await page.locator('#filter').fill(k);
  ensure(await page.locator('#inside [data-go="records_fleet"]').count()===1,'Missing '+k);
 }
 await page.locator('#filter').fill('FunBox 10');
 await click('#inside [data-go="access_ont"]');
 ensure((await page.locator('#panelTitle').innerText())==='Home fibre gateway','Model search result');
 await page.evaluate(()=>normal('ix'));
 const router=page.locator('[data-node="ix_hardware"]');
 await router.hover({timeout:3000});
 await page.locator('#tip .equipment').waitFor({state:'visible',timeout:3000});
 const summary=await page.locator('#tip').innerText();
 ensure(['MX10008','MX10K-LC9600','QDD-400G-FR4'].every(model=>summary.includes(model)),'Router components in preview');
 await screen('exchange-hover');
 await router.click();await page.mouse.move(10,10);
 await screen('exchange-routers');
 await click('[data-member-id="ix_lc"] summary');
 ensure((await page.locator('[data-member-id="ix_lc"]').innerText()).includes('9.6 Tb/s'),'Line card capacity');
 await click('[data-pane="1"]');
 ensure(await page.locator('[data-case-id]').count()===3,'Internal router connections');
 await click('header [data-act="find"]');
 for(const [text,owner,detail] of [
  ['EPYC 9654','cloud_gh','cloud_cpu'],['QDD-400G-FR4','ix_hardware','ix_optic'],
  ['Lublin microwave','mob_fiber','mob_microwave'],['europe-central2-b','cloud_zonea','cloud_zoneb'],
  ['RS2','ix_rs1','ix_rs2'],['2a00:f46::/36','records_cdn','records_cdn6'],
  ['IG-541','fiber_wdh','ops_wdh'],['cloud_wa1','hosting_wa1','cloud_wa1']
 ]){
  await page.locator('#filter').fill(text);
  await click('#inside [data-go="'+owner+'"]');
  ensure(await page.locator('[data-member-id="'+detail+'"][open]').count(),text+' did not open '+detail);
  await click('header [data-act="find"]')
 }
 await page.evaluate(()=>normal('orange'));
 await page.setViewportSize({width:390,height:844});
 await click('header [data-act="find"]');
 await page.locator('#filter').fill('MX2010');
 await click('#inside [data-go="records_fleet"]');
 ensure(await page.evaluate(()=>[document.documentElement,topbar,inside].every(e=>e.scrollWidth<=e.clientWidth+1)),'Phone overflow');
 await screen('mx-phone');
 await click('header [data-act="find"]');
 await page.locator('#filter').fill('EPYC 9654');
 await click('#inside [data-go="cloud_gh"]');
 await screen('compute-phone');
 const grouped=await page.evaluate(()=>{
  let groups=0,members=0,cases=0,stops=0;
  for(const n of arr.filter(v=>v.members)){
   groups++;showNode(n.id,false);
   for(const m of n.members){
    const row=$('[data-member-id="'+m.id+'"]');
    if(!row||!nodeText(n).includes(m.id))throw Error(m.id);
    row.open=true;
    if(m.model&&!row.textContent.includes(m.model))throw Error('Missing specifications '+m.id);
    if([document.documentElement,topbar,inside].some(el=>el.scrollWidth>el.clientWidth+1))throw Error('Overflow '+m.id);
    row.open=false;members++
   }
  }
  for(const [i,e]of E.entries())if(e.cases){
   showEdge(i,false);
   for(const c of e.cases){
    const row=$('[data-case-id="'+c.id+'"]');
    if(!row||c.headers&&!row.querySelector('.handoff'))throw Error(c.id);
    cases++
   }
  }
  for(const [i,p]of P.entries())if(p.steps){
   run(i);
   for(const [j,id]of p.p.entries()){
    if(!N[id].members)continue;
    step(j);stops++;
    const m=originalItems[p.steps[j]];
    if(!$('[data-step="'+j+'"]').textContent.includes(routeNode(p,j).u))throw Error(m.id);
    if(j&&routeWire(p,j-1).id!==p.linkIds[j-1])throw Error('Wrong link '+i);
    if(id==='records_tp'&&j>0)continue;
    showNode(id,false);
    if(!$('[data-member-id="'+m.id+'"][open]'))throw Error('Wrong implementation '+m.id);
    actions.routeMenu()
   }
   clearPath()
  }
  for(const [i,j,expected] of [[12,3,'Poznań'],[29,1,'RS1'],[46,0,'IPv4'],[47,0,'IPv6'],[80,2,'GPU']]){
   if(!routeNode(P[i],j).u.includes(expected))throw Error('Stop '+expected)
  }
  normal('orange');return {groups,members,cases,stops}
 });
 const details=await page.evaluate(()=>{
  let models=0;
  for(const n of arr){
   if(!n.model)continue;
   showNode(n.id,false);
   const detail=$('.detailsCopy .equipment');
   if(!detail||!n.model.split('\n').every(line=>detail.textContent.includes(line)))throw Error(n.id);
   models++
  }
  normal('orange');return models
 });
 await page.setViewportSize({width:1440,height:910});
 return {regions:keys.length,details,grouped,modelSearch:models}
}
