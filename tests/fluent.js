async page=>{
 await page.setViewportSize({width:1440,height:900});
 await page.reload();await page.evaluate(()=>document.fonts.ready);
 const press=k=>page.keyboard.press(k), click=selector=>page.locator(selector).first().click({timeout:3000});
 const take=name=>page.screenshot({path:'output/playwright/'+name+'.png',animations:'disabled'});
 const check=(v,msg)=>{if(!v)throw Error(msg)};
 const report={};
 await take('Atlas-home');
 report.navigation=await page.locator('#rail button').evaluateAll(els=>els.map(el=>el.dataset.act));
 check(report.navigation.join(' ')==='home jump networks stories terms','Unexpected tools in the rail');
 check(await page.locator('#rail').getByRole('button',{name:/^Packet stories$/i}).count()===1,'Packet Stories label');
 await click('[data-act="find"]');
 await page.locator('#filter').fill('Vogla');
 await click('#inside [data-go="mob_vogla"]');
 await click('[data-pane="1"]');
 await click('.adjacent button[data-edge]');
 await click('#top [data-act="previous"]');
 check(await page.locator('[data-section="1"]').isVisible(),'Back failed on connections');
 await click('[data-pane="0"]');
 await click('details.references > summary');
 check(await page.locator('details.references a.link:visible').count()===4,'References hidden');
 await take('Atlas-evidence');
 await click('#top [data-act="previous"]');
 check((await page.locator('#filter').inputValue())==='Vogla','Lost search');
 await click('#top [data-act="close"]');
 await click('[data-act="home"]');
 await click('[data-node="o_waw"]');
 await take('Atlas-detail');
 await click('#top [data-act="close"]');
 await click('header [data-act="jump"]');
 await take('Atlas-regions');
 await click('#inside [data-region="orange"]');
 await click('#layers');
 await page.locator('#layerMenu [value="control"]').uncheck();
 await page.locator('#layerMenu [value="labels"]').uncheck();
 await page.locator('#layerMenu [value="badges"]').uncheck();
 await take('Atlas-layers');
 check(!await page.locator('.wire[data-plane="control"]').first().isVisible(),'Filter failed');
 await press('Escape');
 await click('header [data-act="save"]');
 const event=page.waitForEvent('download',{timeout:5000});
 await click('#inside [data-act="svg"]');
 await (await event).saveAs('output/playwright/all-layers.svg');
 await page.pdf({path:'output/playwright/check-print.pdf',printBackground:true,preferCSSPageSize:true});
 await click('#top [data-act="close"]');
 await click('#layers');
 await click('[data-act="resetLayers"]');
 await press('Escape');
 await click('[data-act="home"]');
 await click('header [data-act="stories"]');
 await page.locator('#filter').fill('AS32934');
 check(await page.locator('#inside [data-story="0"]').count()===1,'Story search by AS number');
 await page.locator('#filter').press('Enter');
 check(await page.locator('#packetPlayer[open] #storyTitle').innerText().then(s=>s.includes('WhatsApp')),'Open filtered story');
 await click('[data-pt="close"]');
 check(await page.locator('#panel').isHidden()&&await page.locator('#packetPlayer').isHidden(),'Close story to map');
 await click('header [data-act="home"]');
 await click('#expand');
 await click('#expand');
 await click('header [data-act="home"]');
 report.layout=[];
 for(const [w,h] of [[1920,1080],[1600,980],[1366,768],[1280,800],[1024,768],[820,1180],[390,844],[320,640]]){
  await page.setViewportSize({width:w,height:h});
  await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
  let m=await page.evaluate(()=>{
   const rect=e=>e.getBoundingClientRect();
   const a=rect($('#overview')),b=rect($('.zoom')),v=rect($('#map'));
   const overlaps=$$('.node').filter(el=>N[el.dataset.node].g==='orange').filter(el=>{
    const c=rect(el);return [a,b].some(p=>Math.max(c.left,p.left,v.left)<Math.min(c.right,p.right,v.right)&&Math.max(c.top,p.top,v.top)<Math.min(c.bottom,p.bottom,v.bottom))
   }).map(el=>el.dataset.node);
   return {w:innerWidth,overlaps,clipped:['.suite','#bar','#rail','footer'].filter(q=>$(q).scrollWidth>$(q).clientWidth+1),text:$$('[data-limit]').filter(a=>a.getComputedTextLength()>+a.dataset.limit+2).map(a=>a.textContent).slice(0,5)}
  });
  report.layout.push(m);
  check(!(m.overlaps.length||m.clipped.length||m.text.length),JSON.stringify(m));
  if([1366,1024,390,820].includes(w))await take('atlas-'+w)
 }
 await page.setViewportSize({width:1440,height:900});
 await click('[data-act="home"]');
 return report;
}
