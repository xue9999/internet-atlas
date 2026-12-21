// Only solid AS enclosures establish membership. A mention in a product
// description, a router's model or a route advertisement does not.
const systems=new Map(D.systems.map(net=>[net.asn,net]));
const systemOf=new Map();
for(const section of D.sections){
 for(const [x,y,w,h,title,type] of section.regions){
  if(type!=='as')continue;
  const asn=Number(title.match(/^AS(\d+)/)?.[1]);
  if(!systems.has(asn))continue;
  for(const n of arr)if(n.g===section.key&&n.x>=x&&n.x<x+w&&n.y>=y&&n.y<y+h)systemOf.set(n.id,asn)
 }
}
const networkName=asn=>systems.get(asn).name+' AS'+asn;
const chatStory=D.stories.findIndex(s=>s.id==='whatsapp-5g');
function networks(){
 openView('networks','Network map　/　Selected operators','Autonomous systems',field('Find a service, operator or ASN'));
 if(narrowPanel())locate('net_chat');else zone('transit');
 restrict('networks','',(match,g,k)=>{
  const rows=D.systems.filter(net=>match([networkName(net.asn),net.detail].join(' ')));
  const entry=net=>'<button class="item systemRow" data-go="'+net.focus+'" style="--network:'+net.ink+'">'+
   '<strong>'+esc(net.name)+'</strong><b>AS'+net.asn+'</b><span>'+esc(net.detail)+'</span>'+ico('next')+'</button>';
  const list=(name,group)=>group.length?'<h3>'+name+'</h3>'+group.map(entry).join(''):'';
  const carriers=[5617,1299,5511,29535,21395];
  inside.innerHTML=(!k?'<p class="intro">An autonomous system (AS) is a network with its own routing policy. Select an operator to locate its equipment and routes.</p>':'')+
   (rows.some(n=>n.asn===32934)?'<button class="systemStory" data-story="'+chatStory+'" data-enter="32934">'+ico('route')+
    '<span><strong>Watch the handoff to Meta</strong><small>WhatsApp · Orange → Arelion → Meta</small></span>'+ico('next')+'</button>':'')+
   list('Services and hosting',rows.filter(n=>!carriers.includes(n.asn)))+
   list('Carriers and content delivery',rows.filter(n=>carriers.includes(n.asn)))+
   (rows.length?'':'<p class="intro">No featured network matches. Search the full map for other operators.</p><div class="actions"><button data-act="find">Search the map</button></div>')
 })
}
function systemLinks(id){
 const asn=systemOf.get(id);
 if(!asn)return '';
 const participants=D.stories.some(s=>Object.values(s.asns||{}).includes(asn));
 const links=asn===32934?'<button class="primary" data-story="'+chatStory+'">'+ico('route')+'Trace WhatsApp</button>'+
  '<button data-go="'+(id==='ix_meta'?'net_chat':'ix_meta')+'">'+(id==='ix_meta'?'WhatsApp service':'Meta at TPIX')+'</button>':'';
 return '<div class="systemLinks" style="--network:'+systems.get(asn).ink+'"><b>'+esc(networkName(asn))+'</b>'+
  '<div class="actions">'+links+(participants&&asn!==32934?'<button data-act="stories" data-as-filter="'+asn+'">'+ico('route')+'Packet Stories</button>':'')+'<button data-act="networks">All networks</button></div></div>'
}
// Collapse repeated routers, retaining the arrival step of each network.
// Layer 2 fabrics bridge neighbouring ASes without becoming an AS hop.
function networkSteps(ids,owner,fabric){
 const steps=[];
 let prev=null;
 ids.forEach((id,i)=>{
  const asn=owner(id);
  if(!asn){if(!fabric(id))prev=null;return}
  if(asn!==prev)steps.push({asn,i,from:prev});
  prev=asn
 });
 return steps
}
