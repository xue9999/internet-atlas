async page=>{
 await page.setViewportSize({width:1440,height:940});
 await page.reload();await page.evaluate(()=>document.fonts.ready);
 const errors=[],results={};page.on('pageerror',err=>errors.push(String(err)));
 const ensure=(ok,k)=>{if(!ok)errors.push(k)};
 const click=async q=>await page.locator(q).first().click({timeout:4000});
 const screen=async name=>await page.screenshot({path:'output/playwright/'+name+'.png'});
 const act=async k=>await click('#top [data-act="'+k+'"]');
 const fits=async name=>ensure(await page.evaluate(()=>[document.documentElement,topbar,inside].every(e=>e.scrollWidth<=e.clientWidth+1)),name);
 await click('header [data-act="ris"]');
 ensure(await page.locator('.peerRow').count()===329,'initial rows');
 await act('peers');
 ensure(await page.locator('.peerRow').count()===314,'unique and position records');
 await page.locator('#filter').fill('49544');
 ensure((await page.locator('.peerRow').first().textContent()).includes('UNCERTAIN'),'direct peer uncertainty');
 await screen('atlas-neighbours');await fits('peers');
 await page.locator('#observation').selectOption('33900');
 ensure(await page.locator('.peerRow').count()===0,'no peer rows');
 await act('prefixes');await page.locator('#choose').selectOption('orange');
 ensure(await page.locator('button[data-obspath]').count()===98,'all Orange prefixes');
 await page.locator('#filter').fill('194.9.223.0');await click('button[data-obspath]');
 ensure(await page.locator('.peerRow').count()===329,'AS12743 rows');
 await fits('single prefix');await screen('atlas-prefix');
 await act('previous');
 ensure(await page.locator('#choose').inputValue()==='orange'&&await page.locator('#filter').inputValue()==='194.9.223.0','back to prefix');
 await act('traces');
 ensure(await page.locator('.probeRow').count()===75,'traces');
 await page.locator('#filter').fill('6001 6332');
 ensure(await page.locator('.probeRow').count()===1&&await page.locator('.probeRow').first().innerText().then(s=>s.includes('ICMP error H')),'IPv6 ICMP error retained');
 await fits('trace error');
 await page.locator('#filter').fill('7698 K-root');
 ensure((await page.locator('.probeRow').first().innerText()).includes('8.385 ms'),'K root trace');
 await screen('atlas-trace');
 await page.setViewportSize({width:390,height:844});await fits('trace mobile');await screen('atlas-trace-390');
 await act('ris');await fits('BGP mobile');await screen('atlas-ris-390');await act('close');
 await page.setViewportSize({width:1440,height:940});
 await click('header [data-act="paths"]');await click('#inside .primary[data-path]');
 results.phases=await page.locator('#phase option').count()-1;
 ensure(results.phases>=22,'phase count');
 await page.locator('#phase').selectOption({index:11});
 await screen('atlas-journey');
 await fits('phase reader');
 results.audit=await page.evaluate(()=>{
  const errs=[];
  for(const [i,p] of P.entries()){
   for(const [j,l] of p.links.entries()){const e=E[l];if(!(p.linkIds[j]===e.id&&(e.a===p.p[j]&&e.b===p.p[j+1]||e.both&&e.b===p.p[j]&&e.a===p.p[j+1])))errs.push(i+' leg '+j)}
  }
  for(const [k,item]of Object.entries(obs.queries))if(L[D.observationRefs[k]]?.url!==item.url)errs.push(k);
  return {errs,queries:Object.keys(obs.queries).length,paths:obs.routes.reduce((a,v)=>a+v.records.length,0),traces:obs.traces.length,replies:allTraceRows().length}
 });
 ensure(!results.audit.errs.length,'leg or query IDs');
 await click('#inside [data-act="end"]');
 await click('header [data-act="save"]');
 for(const k of ['walkcsv','observedjson','peercsv','tracecsv','prefixcsv']){
  const event=page.waitForEvent('download',{timeout:5000});
  await click('#inside [data-act="'+k+'"]');
  const dl=await event;await dl.saveAs('output/playwright/'+dl.suggestedFilename())
 }
 await act('close');await page.evaluate(()=>normal('orange'));if(errors.length)throw Error(JSON.stringify(errors));return {results,errors}
}
