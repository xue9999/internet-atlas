// The SVG uses the same Fluent pictograms and semantic colours as the inspector.
const uiIcons=/* UI ICONS */;
const ico=(name,extra='')=>'<svg class="ico '+extra+'" aria-hidden="true" viewBox="0 0 24 24">'+(uiIcons[name]||uiIcons.info)+'</svg>';
$$('[data-ico]').forEach(b=>b.insertAdjacentHTML('afterbegin',ico(b.dataset.ico)));
const kinds={
 data:['IP / Ethernet','#196ec4',''],private:['Private WAN','#008272',''],local:['Local process','#007c83','3 5 10 5'],control:['Routing & control','#7453b9','12 8'],
 dns:['DNS','#b14688','3 7'],physical:['Physical','#486477',''],business:['Payments','#b44b12',''],admin:['Organisation','#65768b','1 9']
};
const quality={
 fact:['Documented','#107c54','#e6f4ec','●'],observed:['Measured','#0f6cbd','#e7f2fe','◆'],
 standard:['Standard','#6242a0','#f0ebfb','■'],example:['Design example','#b44b12','#fff1e5','▲']
};
const iconPalette=[
 ['#0967b5','#e7f2ff','core pe rr whpe ce bng border nni dia small lan tpnet ix'],
 ['#654ab3','#f0edff','resolver auth root tld iana holder noc gpu db storage compute app standards'],
 ['#00776b','#e2f5f2','vrf wan l3vpn wancloud private cloudgw gateway olt cache mobilepe sdwan fibre sat ground'],
 ['#ae480c','#fff0e3','soc rpki ca bill order gov uke build'],
 ['#465fa9','#edf0ff','pni rr rs ixpeer peer hosting cdn cloud region zone']
];
const tints=Object.fromEntries(iconPalette.flatMap(([c,b,keys])=>keys.split(' ').map(k=>[k,[c,b]])));
const tone=n=>tints[n.icon]||[G[n.g].ink,G[n.g].bg];
const sectionIcon={orange:'network',records:'network',probes:'route',subscriber:'building',web:'globe',access:'building',mob:'phone',dns:'globe',fiber:'link',transit:'route',cloud:'cloud',hosting:'server',sat:'satellite',ix:'apps',ops:'settings',econ:'money',build:'kit',lab:'code'};
const markIcon=(symbol,fg,bg)=>'<div aria-hidden="true" class="mark" style="background:'+bg+';color:'+fg+'">'+symbol+'</div>';
const deviceIcon=n=>markIcon('<svg class="ico" viewBox="0 0 24 24"><use href="#sym-'+n.icon+'"/></svg>',...tone(n));
const badge=e=>'<span class="tag" style="--e:'+quality[e][1]+';--pale:'+quality[e][2]+'">'+quality[e][3]+'&nbsp; '+quality[e][0]+'</span>';
const swatch=k=>'<svg aria-hidden="true" class="swatch" viewBox="0 0 26 10"><path d="M1 5H25" stroke="'+kinds[k][1]+'" stroke-width="2.4" stroke-linecap="round" stroke-dasharray="'+({control:'5 4',local:'2 3 6 3',dns:'1 4',admin:'1 5'}[k]||'none')+'"/></svg>';
$('#legend').innerHTML=Object.keys(kinds).map(k=>'<span data-kind="'+k+'">'+swatch(k)+kinds[k][0]+'</span>').join('');
$('#count').innerHTML=Object.values(quality).map(([v,c,p,q])=>'<span><b style="color:'+c+'">'+q+'</b>'+v+'</span>').join('')+'<span class="summary">'+ico('info')+'Evidence</span>';
$('#counts').textContent=arr.length+' elements　·　'+E.length+' connections';
const css=/* MAP CSS */;
$('#svgstyle').textContent=css;
const oneLine=s=>s.replace(/\s+/g,' ').replace(/  +/g,' ');
function symbol(e,x,y,size,c){
 const d={fact:'M-5 0A5 5 0 1 1 5 0A5 5 0 1 1 -5 0Z',observed:'M0 -6L6 0 0 6 -6 0Z',standard:'M-5 -5H5V5H-5Z',example:'M0 -6L6 5H-6Z'};
 return '<path class="signal" fill="'+c+'" transform="translate('+x+' '+y+') scale('+size+')" d="'+d[e]+'"/>'
}


