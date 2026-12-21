// Toolbar and layer controls act on the same SVG used for pan, print and export.
let showMini=true,currentRegion='',lastCrumb='';
const layerMenu=$('#layerMenu'),layerToggle=$('#layers');
function updateRegion(){
 let key=viewKind;
 if(!key){
  const hit=D.sections.find(({rect:[x,y,w,h]})=>x<=cx&&cx<x+w&&y<=cy&&cy<y+h);
  key=z<.2?'all':sel?N[sel].g:hit?.key||'';
 }
 currentRegion=key;
 const name=G[key]?.title||(key==='all'?'All regions':'Between regions');
 if(lastCrumb!==name){$('#current strong').textContent=name;lastCrumb=name}
}
function selectTool(){
 const k=({route:'paths',peers:'ris',prefixes:'ris',traces:'ris',failure:'kit',file:'kit',mfile:'kit',bom:'kit',topics:'library'})[sectionActive]||sectionActive;
 const rail=$$('#rail button');
 const active=rail.find(b=>b.dataset.act===k)||rail[0];
 for(const b of rail){const pressed=b===active;if(b.getAttribute('aria-pressed')!==String(pressed))b.setAttribute('aria-pressed',String(pressed))}
 for(const b of $$('.suite button, .viewtools button'))b.classList.toggle('active',b.dataset.act===k)
}
function setMenu(visible){
 layerToggle.setAttribute('aria-expanded',String(visible));layerMenu.hidden=!visible;
 if(visible){hideTip();layerMenu.querySelector('input').focus()}
}
const toggleItem=(k,label,leading='',count='')=>'<label><input type="checkbox" checked value="'+k+'">'+leading+esc(label)+(count?'<small>'+count+'</small>':'')+'</label>';
layerMenu.innerHTML='<div class="row"><b>Connections</b><button data-act="resetLayers">Reset</button></div>'+
 Object.keys(kinds).map(k=>toggleItem(k,kinds[k][0],swatch(k),E.filter(e=>e.k===k).length)).join('')+
 '<div class="rule"></div><div class="row"><b>Display</b></div>'+toggleItem('labels','Link labels')+toggleItem('badges','Evidence markers')+toggleItem('mini','Minimap');
function applyLayers(){
 let hidden=0;
 for(const el of $$('#layerMenu input')){
  const k=el.value,on=el.checked;
  if(!on)hidden++;
  if(k==='mini')showMini=on;
  else if(k==='labels')world.classList.toggle('hideLabels',!on);
  else if(k==='badges')world.classList.toggle('hideBadges',!on);
  else{
   for(const line of $$('[data-plane="'+k+'"]'))line.classList.toggle('filtered',!on);
   $('#legend [data-kind="'+k+'"]').classList.toggle('off',!on)
  }
 }
 layerToggle.classList.toggle('changed',!!hidden);
 layerToggle.title=hidden?'Map layers · '+hidden+' hidden':'Map layers';
 if(G[viewKind])zone(viewKind);else refresh()
}
layerMenu.addEventListener('change',applyLayers);
document.addEventListener('pointerdown',e=>{if(!layerMenu.hidden&&!e.target.closest('#layerMenu,#layers'))setMenu(false)},true);
document.addEventListener('focusin',e=>{if(!layerMenu.hidden&&!e.target.closest('#layerMenu,#layers'))setMenu(false)});
function updateExpand(){
 const full=!!document.fullscreenElement||document.body.classList.contains('expanded');
 const button=$('#expand');
 button.innerHTML=ico(full?'exit':'full');button.title=full?'Exit full screen':'Enter full screen';
 button.setAttribute('aria-label',button.title);
}
document.addEventListener('fullscreenchange',updateExpand);
async function toggleExpand(){
 if(document.fullscreenElement)await document.exitFullscreen();
 else if(document.body.classList.contains('expanded'))document.body.classList.remove('expanded');
 else{
  try{await document.documentElement.requestFullscreen()}
  catch{document.body.classList.add('expanded')}
 }
 updateExpand()
}
function legendView(){
 openView('legend','Network map','Map legend');
 const text=['Public routing or an Ethernet service','Isolated tenant traffic or a dedicated handoff','An API or a process boundary on one host','BGP, policy and other control messages','Resolver questions and answers','Equipment, cables and transmission spans','The payer points to the supplier','Ownership, affiliation or a dependency'];
 inside.innerHTML='<h3>Connections</h3>'+Object.entries(kinds).map(([k,[name]],i)=>'<div class="legendrow">'+swatch(k)+'<b>'+name+'</b></div><p class="intro">'+text[i]+'</p>').join('')+
 '<div class="note">Long dashes indicate proposed physical, IP or private links. Lines join at devices. A crossing with a white gap keeps the paths separate.</div><h3>Evidence</h3>'+
 Object.keys(quality).map((k,i)=>'<div class="legendrow">'+badge(k)+'</div><p class="intro">'+['Supported by a published record.','Observed at a specific point and time.','Specified by a protocol or architecture.','An engineering proposal or an unverified path.'][i]+'</p>').join('')+
 '<h3>Boundaries</h3><div class="legendrow"><i class="asSample"></i>Autonomous system</div><div class="legendrow"><i class="groupSample"></i>Functional group</div><div class="actions"><button data-act="help">Reading the map</button><button data-act="terms">Glossary</button></div>'
}
Object.assign(actions,{
 home:()=>normal('orange'),all:()=>normal('all'),regions:jump,legend:legendView,expand:toggleExpand,
 layers:()=>setMenu(layerMenu.hidden),resetLayers:()=>{$$('#layerMenu input').forEach(el=>el.checked=true);applyLayers()},
 previous:()=>goBack()
});
selectTool();

