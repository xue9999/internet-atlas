// Archival views. Never infer traffic, contract or physical proximity from a path.
const obs=D.observations;
const observationPanels=['ris','prefixes','peers','traces'];
let obsRow=0,obsASN='5617',traceFilter='';
const asns=['5617','29535','12743','21395','33900','43447'];
const byTime=t=>t.replace('T',' ').replace(/Z$/,'')+' UTC';
const asTitle=a=>obs.lookup.names[a]||'Name unavailable in the extract';
const optionsFor=(values,selected)=>values.map(([id,label])=>'<option value="'+esc(id)+'" '+(String(id)===String(selected)?'selected':'')+'>'+esc(label)+'</option>').join('');
const srcJump=k=>{const i=D.observationRefs[k];return '<a class="sourceJump" target="_blank" rel="noopener noreferrer" href="'+esc(L[i].url)+'">Source '+fmt(i+1)+' ↗</a>'};
const obsChoice=(label,items,current)=>'<select class="atlas-select" id="observation" aria-label="'+esc(label)+'">'+optionsFor(items,current)+'</select>';
function obsTabs(k){
 return '<div class="actions obsTabs">'+['AS paths','Prefixes','Neighbours','Traceroutes'].map((t,i)=>'<button data-act="'+observationPanels[i]+'" aria-pressed="'+(k===observationPanels[i])+'">'+t+'</button>').join('')+'</div>'
}
function memberCommands(m){
 const probe={probes_de:'6332',probes_fra:'7724',probes_us:'7516',probes_zg:'7698',transit_anchor:'7698 K-root'}[m.id];
 if(probe)return '<div class="actions"><button data-obstrace="'+probe+'">Traceroutes</button></div>';
 if(m.g!=='records')return '';
 const ix=obs.routes.findIndex(row=>m.r.some(i=>L[i].url===obs.queries[row.key].url));
 return ix<0?'':'<div class="actions"><button data-obspath="'+ix+'">BGP paths · '+esc(obs.routes[ix].prefix)+'</button></div>'
}
function evidenceCommands(id){
 const n=N[id], source=n.r.map(i=>L[i].url);
 const ix=obs.routes.findIndex(row=>source.includes(obs.queries[row.key].url));
 const peer=asns.find(a=>source.includes(obs.queries[obs.networks[a].key].url));
 const tr=obs.traces.find(v=>source.includes(obs.queries[v.key].url));
 let menu='';
 if(ix>=0||['o_ris','records_tp','records_rov'].includes(id)||id.startsWith('transit_'))menu+='<button data-obspath="'+Math.max(ix,0)+'">BGP records</button>';
 if(n.g==='records'||peer||['o_mgmt','o_rov','o_ris'].includes(id))menu+='<button data-obsasn="'+(peer||'5617')+'">AS neighbours</button><button data-act="prefixes">Prefixes &amp; VRPs</button>';
 if(n.g==='probes'||id==='o_ris')menu+='<button data-obstrace="'+(['probes_all','probes_de'].includes(id)?'':id==='probes_zg'?'7698':id==='probes_v6'?'IPv6':tr?'7698 '+tr.root+'-root':'7698')+'">Traceroutes</button>';
 return menu
}
const sourcePanel=(k,keys=[])=>'<details><summary>Inputs and provenance</summary>'+refs([D.observationRefs[k],...keys])+'<p class="smallcode">Raw SHA-256<br>'+esc(obs.queries[k].sha256)+'</p></details>';
function statsFor(row,match=()=>true,collector=''){
 const values=row.records.map(i=>obs.records[i]).filter(([id,path,comm])=>(!collector||id.startsWith(collector+'-'))&&match('RRC'+id+' '+path.join(' ')+' AS'+path.join(' AS')+' '+comm.join(' ')));
 const counts=new Map();
 for(const [,path] of values){
  const first=path.slice().reverse().find(x=>x!==path.at(-1)),a=first?'AS'+first:'Origin only';
  counts.set(a,(counts.get(a)||0)+1)
 }
 return {values,counts:[...counts].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0])),paths:new Set(values.map(x=>x[1].join(' '))).size,collectors:new Set(values.map(x=>x[0].split('-')[0])).size}
}
function validity(row){
 if(!row.validation)return '<p class="intro">No RPKI comparison is attached to this comparison time.</p>';
 const covers=obs.covering[row.prefix]||[];
 return '<div class="note"><strong>'+Object.entries(row.validation).map(([a,v])=>'AS'+a+' · '+esc(v)).join(' / ')+'</strong><p>Valid means a covering authorisation allows the origin and prefix length. Invalid means none of the covering entries allows that combination. NotFound means no entry covers the prefix.</p></div><details><summary>Covering VRPs ('+covers.length+')</summary>'+covers.map(v=>'<div class="item"><small>'+esc(v.ta)+'</small><b>'+esc(v.prefix)+'</b><span>AS'+v.asn+' · maximum /'+v.maxLength+'</span></div>').join('')+'<button class="item" data-go="records_vrps"><b>How Routinator produces VRPs</b></button></details>'
}
function archive(){
 const row=obs.routes[obsRow],data=row.records.map(i=>obs.records[i]),c=[...new Set(data.map(v=>v[0].split('-')[0]))].sort();
 const list=obs.routes.map((v,i)=>[i,v.prefix+' · '+(v.at===obs.time?v.origins.map(a=>'AS'+a).join(', '):byTime(v.at))]);
 openView('ris','RIPE RIS   /   '+byTime(row.at),row.prefix+' · '+row.origins.map(a=>'AS'+a).join(', '),obsTabs('ris')+obsChoice('Prefix and observation time',list,obsRow)+field('Peer, collector, AS path or community',optionsFor([['','All '+c.length+' collectors'],...c.map(a=>[a,'RRC'+a])],'')));
 $('#observation').onchange=e=>{obsRow=+e.target.value;archive()};
 restrict('ris','',(match,g)=>{
  const {values,counts,paths,collectors}=statsFor(row,match,g);
  const max=values.length||1;
  const compare=row.prefix==='83.0.0.0/11'?'<details><summary>Compare four times · all peers</summary>'+obs.routes.map((v,i)=>[v,i]).filter(([v])=>v.prefix===row.prefix).sort(([a],[b])=>a.at.localeCompare(b.at)).map(([v,i])=>{const a=statsFor(v);return entry('data-obspath="'+i+'"',byTime(v.at),a.counts.map(([asn,n])=>asn+' × '+n).join(' · '),a.values.length+' peer rows · '+a.paths+' paths')}).join('')+'</details>':'';
  inside.innerHTML=count(values.length+' peer records · '+paths+' distinct paths · '+collectors,'collectors')+'<p class="intro">The bars group paths by the network next to the origin. Repeated AS numbers count once here and appear in full below. '+srcJump(row.key)+'</p><div class="scale">'+counts.map(([a,num])=>'<i style="width:'+100*num/max+'%"></i>').join('')+'</div><b>'+counts.map(([a,num])=>a+' · '+num).join('　')+'</b>'+
   (counts.some(([k])=>k==='AS49544')&&row.origins.includes(5617)?'<p class="note">RIPE flags AS49544 as uncertain in the AS5617 neighbour view. A direct collector feed can bias the observation.</p>':'')+
   '<div class="actions"><button data-act="routecsv">This snapshot ↓</button><button data-act="observedjson">Full archive ↓</button>'+(obsRow===0?'<button data-act="raw">RIS data ↓</button><button data-go="records_tp" data-member="o_prefix">Prefix details</button>':'')+'</div>'+compare+validity(row)+sourcePanel(row.key,[D.methodRefs.bgp])+
   values.map(([id,path,community])=>'<div class="item peerRow"><small>RRC'+esc(id.replace('-','  /  '))+'</small><b>'+esc(path.join(' → '))+'</b><span>'+esc(community.join('  '))+'</span></div>').join('')
 })
}
function prefixes(){
 const base=obs.routes.map((v,i)=>[v,i]).filter(([v])=>v.at===obs.time);
 const belongs=(v,a)=>obs.networks[a].announced.some(p=>p.prefix===v.prefix);
 const choices=[['','All '+base.length+' prefixes'],['orange','Six Orange ASNs'],...asns.map(a=>[a,'AS'+a+' · '+obs.networks[a].announced.length]),['other','External comparisons']];
 openView('prefixes','RIPE RIS + RPKI  /  19 Dec 2026','Prefixes and origins',obsTabs('prefixes')+field('Prefix, origin, family or validity',optionsFor(choices,'')));
 restrict('prefixes','',(match,g)=>{
  const selected=base.filter(([v])=>!g||(g==='orange'?asns.some(a=>belongs(v,a)):g==='other'?!asns.some(a=>belongs(v,a)):belongs(v,g)));
  const matches=selected.filter(([v])=>match([v.prefix,v.prefix.includes(':')?'IPv6':'IPv4',...v.origins.map(a=>'AS'+a),...Object.values(v.validation)].join(' ')));
  const extra=asns.includes(g)?sourcePanel(obs.networks[g].prefix_key,[D.methodRefs.announced]):'';
  inside.innerHTML=count(matches.length+' of '+selected.length,'prefixes')+'<p class="intro">Select a prefix to see which AS originated it, which neighbours propagated it and whether the origin was authorised. The Orange group contains 98 prefixes visible to at least ten peers.</p>'+extra+'<div class="actions"><button data-go="records_rov">Origin checks</button><button data-act="prefixcsv">All prefixes ↓</button></div>'+
  matches.map(([v,i])=>entry('data-obspath="'+i+'"',v.prefix,v.records.length+' peer records · '+(obs.covering[v.prefix]||[]).length+' covering VRPs',Object.entries(v.validation).map(([a,q])=>'AS'+a+' · '+q).join(' / '))).join('')
 })
}
function peers(){
 const net=obs.networks[obsASN];
 openView('peers','AS paths  /  '+byTime(obs.time),'AS'+obsASN+' neighbours',obsTabs('peers')+obsChoice('Orange network',asns.map(a=>[a,'AS'+a+' · '+obs.networks[a].counts.unique+' distinct']),obsASN)+field('AS number or name',optionsFor([['','All positions'],['left','Left'],['right','Right'],['uncertain','Uncertain']]))); 
 $('#observation').onchange=e=>{obsASN=e.target.value;peers()};
 restrict('peers','',(match,g)=>{
  const rows=net.neighbours.filter(v=>(!g||v.type===g)&&match('AS'+v.asn+' '+v.type+' '+asTitle(v.asn)));
  inside.innerHTML=count(new Set(rows.map(v=>v.asn)).size+' distinct ASNs · '+rows.length,'position records')+'<p class="intro">Read a path from the collector to the origin. Left is the network before AS'+obsASN+', right is the network after it. A neighbour can appear on both sides for different destinations. '+srcJump(net.key)+'</p><div class="actions"><button data-act="peercsv">Six networks ↓</button><button data-act="prefixes">Origin prefixes</button></div>'+sourcePanel(net.key,[D.methodRefs.peers,D.methodRefs.names])+
   (net.neighbours.length?'':'<p class="note">No neighbours returned in this slice. RIPE visibility and internal reachability have different scopes.</p>')+
   rows.map(v=>'<div class="item peerRow"><small>'+esc(v.type.toUpperCase())+' · '+v.power+' paths</small><b>AS'+v.asn+'</b><span>'+esc(asTitle(v.asn))+'</span><span class="smallcode">v4_peers '+v.v4_peers+' · v6_peers '+v.v6_peers+'</span></div>').join('')
 })
}
function hopText(v){
 if(v.x!==undefined)return '∗  timeout';
 const stack=(v.icmpext?.obj||[]).flatMap(o=>o.mpls||[]).map(m=>m.label+' (TC '+m.exp+', S '+m.s+', TTL '+m.ttl+')');
 return [v.from||'No address',v.rtt!=null?v.rtt+' ms':'',v.err!=null?'ICMP error '+v.err:'',stack.length?'MPLS '+stack.join(' › '):''].filter(Boolean).join(' · ')
}
function traces(){
 const options=[['','All recorded traces'],['4','IPv4'],['6','IPv6'],['hit','Destination replied'],['miss','No destination reply'],...Object.entries(obs.anchors).map(([a,n])=>[a,a+' · '+n.city])];
 openView('traces','RIPE Atlas   /   19 Dec 2026 UTC','Root service traces',obsTabs('traces')+field('Probe, root, address, label or error',optionsFor(options,'')));
 restrict('traces',traceFilter,(match,g)=>{
  const rows=obs.traces.filter(v=>(!g||g===String(v.af)||g===String(v.probe)||g===(v.rtt==null?'miss':'hit'))&&match([v.root+'-root',v.probe,'IPv'+v.af,v.dst,v.utc,v.measurement,obs.anchors[v.probe].city,...v.hops.flatMap(h=>h.result.map(hopText))].join(' '))).sort((a,b)=>(b.probe===7698)-(a.probe===7698)||a.utc.localeCompare(b.utc));
  inside.innerHTML=count(rows.filter(v=>v.rtt!=null).length+' of '+rows.length,rows.length===1?'trace reached the target':'traces reached their target')+'<p class="intro">Expand a trace to follow UDP probes hop by hop. Compare round-trip times, timeouts and MPLS labels. Probe 7698 starts in AS5617 and uses IPv4. The other locations also test IPv6.</p><div class="actions"><button data-go="probes_all">Map context</button><button data-act="tracecsv">All replies ↓</button><button data-act="observedjson">JSON ↓</button></div>'+
  rows.map(v=>{
   const a=obs.anchors[v.probe];
   return '<details class="probeRow" '+(rows.length===1?'open':'')+'><summary>'+esc(v.root+'-root · IPv'+v.af+' · '+v.probe+' · '+v.utc.slice(11,19))+'<span>'+esc(a.city)+' · '+(v.rtt==null?'No destination reply':'median '+v.rtt+' ms')+'</span></summary><p class="intro">AS'+(v.af===4?a.as_v4:a.as_v6)+' · '+v.protocol+' · '+v.measurement+' · Paris ID '+(v.paris_id??'—')+'<br>'+esc(v.dst)+' · '+srcJump(v.key)+'<br>Anchor '+a.id+' · '+srcJump(a.key)+'</p>'+v.hops.map(h=>'<div class="item"><small>HOP LIMIT '+h.hop+'</small>'+h.result.map(reply=>'<span>'+esc(hopText(reply))+'</span>').join('')+'</div>').join('')+'</details>'
  }).join('')
 })
}
function allTraceRows(){
 return obs.traces.flatMap(v=>v.hops.flatMap(h=>h.result.map((r,j)=>[v.probe,v.measurement,v.utc,v.af,v.root,v.dst,v.rtt,h.hop,j+1,r.x!==undefined?'timeout':(r.err!=null?'error':r.from===v.dst?'target':'hop'),r.from,r.rtt,r.err,r.ttl,r.size,JSON.stringify(r.icmpext||{})])))
}
const evidenceActions={
 ris:archive,peers,prefixes,traces:()=>{traceFilter='';traces()},
 observedjson:()=>download('Atlas-observations.json',JSON.stringify(obs,null,2),'application/json'),
 peercsv:()=>csv('Atlas-AS-neighbours',[['UTC','Queried AS','Neighbour','Position','Path count','v4_peers','v6_peers','Display name','Source'],...asns.flatMap(a=>obs.networks[a].neighbours.map(v=>[obs.time,a,v.asn,v.type,v.power,v.v4_peers,v.v6_peers,asTitle(v.asn),obs.queries[obs.networks[a].key].url]))]),
 tracecsv:()=>csv('Atlas-UDP-traces',[['Probe','Measurement','UTC','Family','Root','Target','Target median ms','Hop','Attempt','Result','From','RTT ms','ICMP error','Reply TTL','Reply bytes','ICMP extensions'],...allTraceRows()]),
 prefixcsv:()=>csv('Atlas-prefixes',[['UTC','Prefix','Origin','Peer rows','Distinct paths','Collectors','Preceding ASN counts','RPKI','Covering VRPs','Source'],...obs.routes.flatMap(v=>{const s=statsFor(v);return v.origins.map(a=>[v.at,v.prefix,a,s.values.length,s.paths,s.collectors,JSON.stringify(s.counts),v.validation?.[a]||'Not checked',v.validation?JSON.stringify(obs.covering[v.prefix]||[]):'',obs.queries[v.key].url])})]),
 routecsv:()=>{const v=obs.routes[obsRow];csv('Atlas-BGP-'+v.prefix.replace(/[:/]/g,'-')+'-'+v.at.replace(/:/g,''),[['UTC','Prefix','Source ID','AS path','Community','Source'],...v.records.map(i=>{const [id,path,c]=obs.records[i];return [v.at,v.prefix,id,path.join(' '),c.join(' '),obs.queries[v.key].url]})])}
};
