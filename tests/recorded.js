async page=>{
 await page.setViewportSize({width:1550,height:940});
 await page.reload();await page.evaluate(()=>document.fonts.ready);
 const errors=[];page.on('pageerror',err=>errors.push(String(err)));
 const click=q=>page.locator(q).first().click({timeout:3000});
 const screen=k=>page.screenshot({path:'output/playwright/'+k+'.png'});
 await click('header [data-act="kit"]');await screen('atlas-lab');
 await click('#inside [data-act="failure"]');
 const tests=await page.evaluate(()=>{
  let selected=0,problems=[];
  const set=(selector,val)=>{const a=$(selector);a.value=val;a.onchange()};
  for(let f=0;f<faults.length;f++){
   set('#Fault',f);
   for(const a of 'ab')for(const b of 'cd'){
    $('#Client').value=a;set('#Service',b);
    for(const direction of ['out','back']){
     $('#top [data-result="'+direction+'"]').click();
     const k=f===0?'':f===11?'x':f===12?'y':f.toString(16);
     for(const scenario of k?['down-'+k,'up-'+k]:['normal']){
      if(restored!==scenario.startsWith('up-'))$('#recovery').click();
      const p=byCase[scenario].pairs[a+b],d=p[direction],wires=$$('.wire.active').map(el=>E[el.dataset.ew].t).sort();
      if(wires.join('/')!==d.wires.map(v=>byWire[v].label).sort().join('/')||!inside.innerText.includes('HTTP 200')||!inside.innerText.includes(d.sites.map(v=>v.toUpperCase()).join(' → ')))problems.push([a,b,scenario,direction]);
      if(!!$('#numbers circle')!==scenario.startsWith('down-'))problems.push(['fault mark',scenario]);
      selected++;
     }
    }
   }
  }
  return {selected,problems:problems.slice(0,5)}
 });
 await page.locator('#Fault').selectOption('11');await page.locator('#Client').selectOption('a');await page.locator('#Service').selectOption('c');
 await screen('atlas-failure-reverse');await click('#recovery');await screen('atlas-recovery');
 await page.setViewportSize({width:390,height:844});await screen('atlas-failure-390');
 if(!await page.evaluate(()=>[document.documentElement,topbar,inside].every(e=>e.scrollWidth<=e.clientWidth+1)))errors.push('mobile overflow');
 await page.setViewportSize({width:1550,height:940});
 await click('#top [data-result="plan"]');await click('#inside [data-act="kit"]');
 await click('#inside [data-mfile="README.md"]');
 if(!await page.locator('#inside pre').innerText().then(s=>s.includes('run_qemu.py')))errors.push('README');
 await click('header [data-act="save"]');
 for(const k of ['metrozip','trialcsv','trialjson']){
  const event=page.waitForEvent('download',{timeout:5000});
  await click('#inside [data-act="'+k+'"]');
  const dl=await event;await dl.saveAs('output/playwright/'+dl.suggestedFilename())
 }
 await page.evaluate(()=>normal('orange'));if(tests.problems.length||errors.length)throw Error(JSON.stringify({tests,errors}));return {tests,errors}
}
