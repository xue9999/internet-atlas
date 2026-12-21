async page=>{
 await page.setViewportSize({width:1550,height:920})
 await page.reload()
 const click=selector=>page.locator(selector).first().click({timeout:3000})
 await click('header [data-act="kit"]')
 await click('#inside [data-act="failure"]')
 await page.locator('#Fault').selectOption('11')
 await page.screenshot({path:'output/playwright/fail.png'})
 const focus=await page.evaluate(()=>$$('.wire.active').map(el=>E[el.dataset.ew].t))
 await click('#inside [data-edge]')
 await click('#inside [data-act="bom"]')
 await click('#inside [data-edge]')
 const detail=await page.evaluate(()=>({selEdge,title:topbar.innerText}))
 await click('.zoom [data-act="center"]')
 return {focus,detail}
}
