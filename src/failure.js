// Join each part number and pair of sockets to the drawn line, including parallel links.
const cables=D.bom.wires.map(([number,a,b,medium])=>{
 const host=b.startsWith('Linux'),label=host?'DAC '+a:a+'–'+b;
 const i=E.findIndex(v=>v.a.startsWith('metro_')&&v.k==='physical'&&v.t===label);
 if(i===-1)throw Error('Missing cable '+label);
 const v=E[i],ips=v.d.match(/2001:db8:[a-f0-9:]+\/\d+/gi)||[];
 if(ips.length!==2)throw Error('Address pair '+label);
 return {number,a,b,medium,host,label,i,from:v.a,to:v.b,ips}
});
function cableList(){
 return cables.map(({number,a,b,medium,ips,i})=>entry('data-edge="'+i+'"',number+'　'+a+' ↔ '+b,ips.join('  ↔  '),medium)).join('')
}
const faults=[{name:'All links available'},...cables.filter(c=>!c.host).map(c=>({name:'Cut '+c.number+'   ·   '+c.label,omit:c.i})),{name:'Carrier X unavailable',site:'metro_x'},{name:'Carrier Y unavailable',site:'metro_y'}];
let failIndex=0,client='a',service='c';
function possible(f,src,dst){
 const origin='metro_host'+src,target='metro_host'+dst;
 const order=id=>/[ab]$/.test(id)?0:/[cd]$/.test(id)?2:1;
 // No provider can use the access or hosting network as a transit shortcut.
 let todo=[{p:[origin],links:[]}],seen=new Set([origin]);
 for(let path of todo){
  const n=path.p.at(-1);
  if(n===target)return path;
  for(const c of cables){
   if(c.i===f.omit||![c.from,c.to].includes(n))continue;
   const other=c.from===n?c.to:c.from;
   if(other===f.site||seen.has(other)||order(n)>order(other))continue;
   seen.add(other);todo.push({p:[...path.p,other],links:[...path.links,c.i]})
  }
 }
 return null
}
const matrix=D.experiment, byCase=Object.fromEntries(matrix.states.map(s=>[s.name,s]));
const byWire=Object.fromEntries(cables.map(c=>[c.host?'host-'+c.a[0].toLowerCase():c.number,c]));
let resultMode='plan',restored=false;
const elapsedTime=n=>n<1000?n.toFixed(1)+' ms':(n/1000).toFixed(3)+' s';
const batchMax=Math.max(...matrix.states.map(s=>s.verified_ms));
function observedRoute(v,reverse){
 const dir=v[reverse?'back':'out'],[a,b]=v.pair;
 return {p:['metro_host'+(reverse?b:a),...dir.sites.map(s=>'metro_'+s),'metro_host'+(reverse?a:b)],links:dir.wires.map(k=>byWire[k].i)}
}
function timingTable(data){
 return '<dl class="timings">'+data.map(([label,value])=>'<dt>'+esc(label)+'</dt><dd>'+esc(value)+'</dd>').join('')+'</dl>'
}
function guestMetrics(batch,v,mode){
 const dir=mode==='back'?'back':'out',d=v[dir],p=v.ping;
 const udp=matrix.udp.find(q=>q.name===batch.name);
 const flows=[['out','Client SYN'],['back','Server SYN-ACK']];
 const lines=flows.map(([key,label])=>'<div class="item"><small>'+label+' · '+v[key].asn.join(' → ')+' in AS_PATH</small><b>'+v[key].sites.map(n=>n.toUpperCase()).join(' → ')+'</b><span>'+v[key].wires.map(k=>byWire[k].label).join(' / ')+'</span></div>').join('');
 const traces=d.trace.map(([addr,t],i)=>(i+1)+'   '+addr+'   '+t+' ms').join('\n');
 return '<div class="note"><strong>Authenticated DNS · TLS 1.3 · HTTP '+v.status+'</strong><p>Both endpoints returned the expected body. The second probe to this server completed in '+elapsedTime(v.https_ms)+'.</p></div>'+
 timingTable([['Change applied',elapsedTime(batch.applied_ms)],['Routing checks',elapsedTime(batch.adjacencies_ms)],['All four requests',elapsedTime(batch.verified_ms)],['Echo replies',p.received+' / '+p.sent],['Missing replies',(p.sent-p.received)+' · '+(100*(p.sent-p.received)/p.sent).toFixed(1)+'%'],['Largest reply gap',elapsedTime(p.gap_ms)],['IPv6 check',v.mtu_bytes+' bytes both ways']])+
 '<p class="intro">Times start at the beginning of this state. Routing and application times are sampled batch results. Echo loss is per client and server pair, using round trips at 50 ms intervals. Adjacent reply gaps omit any loss outside the first and last replies.</p>'+
 '<details><summary>Forward and reverse paths</summary>'+lines+'<p class="intro">TCP '+d.flags+' · client port '+d.client_port+' · service port 443. Only handshake headers are used to order the observed virtual wires by IPv6 hop limit. Parallel links may hash differently.</p></details>'+
 '<details><summary>Trace, lookup and capture</summary><p class="intro">ICMPv6 trace from '+esc(d.sites[0].toUpperCase())+' with individual round trips</p><pre>'+esc(traces)+'</pre><p>Kernel lookup</p><p class="smallcode">'+esc(d.lookup.join(' → '))+'</p><p>Observed TCP '+d.flags+'</p><p class="smallcode">'+esc(d.wires.map((w,j)=>w+' ('+d.hop_limits[j]+')').join(' → '))+'</p><p>HTTPS body SHA-256</p><p class="smallcode">'+v.body_sha256+'</p></details>'+
 (udp?'<details><summary>Separate UDP sample · A to C</summary><p>10 Mb/s offered for two seconds. Receiver reported '+(udp.bps/1e6).toFixed(3)+' Mb/s and '+udp.lost+' missing datagrams out of '+udp.packets+'. This software check cannot establish 60 Gb/s hardware performance.</p></details>':'')
}
function projected(batch){
 const rows=D.metroFiles['operations/projected-load.csv'].split('\n').filter(l=>l.startsWith(batch.name+',')).map(l=>l.split(','));
 const peak=Math.max(...rows.map(r=>+r[4])),hottest=rows.filter(r=>+r[4]===peak);
 return '<details><summary>Proposed load · '+peak+' Gb/s peak</summary><p>Each of four client and server pairs offers 15 Gb/s per direction. The estimate uses the observed TCP wires in this state. A 100G port at the peak would carry '+peak+'% of its nominal rate. No 60 Gb/s hardware trial has run.</p><p><strong>Busiest directions</strong><br>'+hottest.map(r=>esc(r[1]+' · '+r[2].toUpperCase()+' → '+r[3].toUpperCase())).join('<br>')+'</p><div class="actions"><button data-kitdownload="operations/projected-load.csv">700 estimates ↓</button><button data-mfile="operations/acceptance.md">Field plan</button></div></details>'
}
function failure(){
 clearPath();openView('failure','Six-site metro  /  13 conditions','Test a link failure');
 const select=(name,opts,value)=>'<select aria-label="'+name+'" id="'+name+'">'+optionsFor(opts,value)+'</select>';
 topbar.insertAdjacentHTML('beforeend',select('Fault',faults.map((v,i)=>[i,v.name]),failIndex)+'<div class="row">'+select('Client',[['a','Client A'],['b','Client B']],client)+select('Service',[['c','Server C'],['d','Server D']],service)+'</div><div class="actions obsTabs testModes">'+[['plan','Cable model'],['out','Client SYN'],['back','Server SYN-ACK']].map(([m,t])=>'<button data-result="'+m+'">'+t+'</button>').join('')+'</div>');
 function update(){
  failIndex=+$('#Fault').value;client=$('#Client').value;service=$('#Service').value;
  const f=faults[failIndex],measured=resultMode!=='plan',reverse=resultMode==='back';
  if(!failIndex||!measured)restored=false;
  const k=f.site?f.site.at(-1):cables.find(c=>c.i===f.omit)?.number;
  const batch=byCase[k?(restored?'up-':'down-')+k:'normal'],v=batch.pairs[client+service];
  const p=measured?observedRoute(v,reverse):possible(f,client,service),ways=['a','b'].flatMap(a=>['c','d'].map(b=>possible(f,a,b)));
  for(const button of $$('#top [data-result]'))button.setAttribute('aria-pressed',String(resultMode===button.dataset.result));
  light(p?.p||[],p?.links||[]);
  const failed=f.site?N[f.site]:null,line=f.omit==null?null:E[f.omit].line;
  if(!restored&&(failed||line)){
   const [x,y]=failed?[failed.x,failed.y]:[(line[0][0]+line[1][0])/2,(line[0][1]+line[1][1])/2];
   $('#numbers').innerHTML=group('transform="translate('+x+' '+y+')"','<circle r="16" fill="#b01c28"/><path stroke="white" stroke-width="4" d="M-6 -6L6 6M-6 6L6 -6"/>')
  }
  const route=p?p.p.slice(1,-1).map(id=>id.at(-1).toUpperCase()).join(' → '):'No path';
  const note=measured?'The highlighted ports correspond to the observed TCP '+v[reverse?'back':'out'].flags+' in the IPv6 guest. The physical devices are proposals. '+(failIndex?(restored?'This is the subsequent restoration check.':'The guest applied 100% frame loss in both directions. The red × marks the fault.'):'All links were up.'):'One feasible cable path from client to server. A red × marks the fault. Each fibre pair is independent in this model. Select either TCP direction to compare the recorded guest traffic.';
  const actions='<div class="actions">'+(measured&&failIndex?'<button class="primary" id="recovery">'+(restored?'View outage':'View recovery')+'</button>':'')+'<button data-act="kit">Build kit</button><button data-act="bom">Parts &amp; ports</button><button data-act="'+(measured?'trialcsv':'faultcsv')+'">'+(measured?'100 results':'52 cases')+' ↓</button></div>';
  const patches=p?p.links.map((idx,j)=>{
    const c=cables.find(c=>c.i===idx),fwd=c.from===p.p[j];
    return entry('data-edge="'+idx+'"',fwd?c.a+' → '+c.b:c.b+' → '+c.a,(fwd?c.ips:[...c.ips].reverse()).join(' → '),'0'+(j+1)+'   /   '+(measured?'Guest wire '+v[reverse?'back':'out'].wires[j]+' · planned ports':c.medium))
   }).join(''):'';
  inside.innerHTML='<div class="row">'+badge(measured?'observed':'example')+'<span class="meta">'+(measured?esc(restored?'Recovered · all services passed':batch.name+' · all services passed'):ways.filter(Boolean).length+' / 4 pairs connected')+'</span></div><h3>'+esc(route)+'</h3><p class="intro">'+esc(note)+'</p>'+actions+
   (measured?guestMetrics(batch,v,resultMode)+projected(batch)+'<h3>Mapping to proposed ports</h3>':'')+patches+
   (measured?'<h3>Test conditions</h3><p>Guest run at '+esc(byTime(matrix.start.utc))+'. A carrier outage isolates its four data ports while its processes and management stay available. DNS uses a validating cache. Each HTTPS check opens a new connection. Single-homed access, site power and physical load are separate commissioning cases.</p>':'<h3>What this checks</h3><p>The search uses the fewest cables and breaks ties by patch order. Access and hosting never carry transit. The 13 states include normal service, loss of a single inter-router span and loss of either carrier router.</p><p>BGP may select another path. This calculation omits signal quality, shared ducts, timing, load, loss of a host connection and site power.</p>');
  if($('#recovery'))$('#recovery').onclick=()=>{restored=!restored;update()};
  inside.scrollTop=0;pointFrame(['metro_hosta','metro_hostd']);
 }
 for(const s of $$('#top select'))s.onchange=()=>{if(s.id==='Fault')restored=false;update()};
 for(const b of $$('#top [data-result]'))b.onclick=()=>{resultMode=b.dataset.result;update()};
 update()
}
function trialcsv(){
 const fields=['State','Client','Service','Change ms','Routing checks ms','Batch checks ms','Sent','Received','Largest reply gap ms','DNSSEC AD','TLS','HTTP','Body SHA-256','Request ms','IPv6 bytes','Client TCP port'];
 for(const side of ['Client SYN','Server SYN-ACK'])for(const label of ['Sites','Wires','Hop limits','Kernel lookup','AS path','Trace and RTT ms'])fields.push(side+' '+label);
 const rows=matrix.states.flatMap(t=>Object.values(t.pairs).map(v=>[t.name,v.pair[0],v.pair[1],t.applied_ms,t.adjacencies_ms,t.verified_ms,v.ping.sent,v.ping.received,v.ping.gap_ms,v.dnssec,v.tls,v.status,v.body_sha256,v.https_ms,v.mtu_bytes,v.out.client_port,...[v.out,v.back].flatMap(d=>[d.sites.join(' '),d.wires.join(' '),d.hop_limits.join(' '),d.lookup.join(' '),d.asn.join(' '),JSON.stringify(d.trace)])]));
 csv('Atlas-metro-results',[fields,...rows])
}
function faultcsv(){
 const rows=[['Outage','Client','Service','Connected','One possible physical path','Patch labels in traversal order']];
 for(const f of faults)for(const a of 'ab')for(const b of 'cd'){
  const p=possible(f,a,b);
  rows.push([f.name,a.toUpperCase(),b.toUpperCase(),p?'Yes':'No',p?p.p.map(id=>N[id].t).join(' → '):'',p?p.links.map(i=>E[i].t).join(' / '):''])
 }
 csv('Atlas-physical-continuity',rows)
}
