// Flow uses story-local roles. Keep all endpoints and alternate branches
// fixed across packets, including replies, setup messages and failures.
// Each string is a row, with dots reserving space around branches.
function flowLayout(story, portrait) {
 const grid = (...rows) => {
  const points = {};
  rows.forEach((row, y) => row.split(' ').forEach((key, x) => {
   if (key !== '.') points[key] = [x, y];
  }));
  return points;
 };
 // Swap the axes for forks and diamonds so sources remain at the start.
 const across = (...rows) => {
  const points = grid(...rows);
  if (portrait) for (const xy of Object.values(points)) xy.reverse();
  return points;
 };
 // Fold a chain without splitting its links at a row boundary.
 const chain = (line, columns, narrow) => {
  const width = portrait ? narrow : columns;
  const points = {};
  line.split(' ').forEach((key, i) => {
   const y = Math.floor(i / width), x = i % width;
   points[key] = [y % 2 ? width - 1 - x : x, y];
  });
  return points;
 };
 switch (story.id) {
  case 'whatsapp-5g':
   // The two access networks join at Orange’s border. Two different Meta
   // routers connect WhatsApp to Arelion on the outgoing and return paths.
   return portrait
    ? grid('ue du up', 'edge n6 anchor', 'isp border transit', 'home meta alt', 'peer service .')
    : grid('ue du up anchor n6', 'service meta transit border edge', '. alt isp home peer');
  case 'office-vpn':
   return portrait
    ? grid('pc ap sw', 'ce fw gw', 'pe vpn .', 'dns . clock')
    : grid('. pc ap sw gw', '. vpn pe ce fw', 'dns . clock . .');
  case 'lte-smart-plug':
   return chain('phone cell serving packet cgn edge broker bng olt home plug', 4, 3);
  case 'lg-iptv':
   return portrait
    ? grid('screen box ont', 'feed split drop', 'olt switch .', 'control router encoder')
    : grid('screen box ont drop', 'switch olt feed split', 'control router encoder .');
  case 'fibre-https':
   // TCP and TLS are logical views of the laptop at the edge session.
   // The expanded request takes the long path from pc to edge.
   return portrait
    ? grid('pc home drop split', 'bng switch olt feeder', 'metro waw krk ktw',
           'ix mix border peer', 'lan port cdn ingress', 'pni tier edge tcp', 'fra origin . tls')
    : grid('pc home drop split feeder olt', 'ktw krk waw metro bng switch',
           'peer border mix ix lan port', '. . tcp edge ingress cdn', 'origin fra pni tier tls .');
  case 'office-dhcp':
   return chain('pc sw gw kea', 4, 2);
  case 'send-email':
   return portrait
    ? grid('pc send dns', '. mta .', 'shield mx store', 'reader imap .')
    : grid('pc send mta dns', '. shield mx store', 'reader . imap .');
  case 'udp-traceroute':
   return across('. . waw . .', 'edge lodz . krk ktw', '. . poz . .');
  case '5g-registration':
   return across('ue du up anchor test', '. cp amf smf .', '. ausf udm . .');
  case 'branch-mpls':
   return portrait
    ? grid('pc ap sw', 'ce fw gw', 'pe lodz .', 'waw . poz', 'branchpe krk .', 'branch blan sensor')
    : grid('pc ap sw gw fw', 'waw lodz pe ce .', 'krk poz . . .', 'branchpe branch blan sensor .');
  case 'wifi-printer':
   return chain('phone ap switch printer', 4, 2);
  case 'lg-hls':
   return chain('tv home bng metro edge cdn', 3, 2);
  case 'quic-cache':
   return across('quic . . .', '. peer border edge', 'h3 . . .');
  case 'fibre-prefix':
   return chain('pc home bng kea', 4, 2);
  case 'private-upload':
   return chain('pc sw ce pe core hub gw partner vlan vpc lb pod disk', 5, 3);
  case 'peering-failover':
   return portrait
    ? grid('pc reg west', '. ix east', '. . up', 'srv host .')
    : grid('. . . ix . .', 'pc reg west . host srv', '. . east up . .');
  case 'dns-referrals':
   return across('. . root', 'stub rec tld', '. . auth');
  case 'ds-lite-game':
   return across('. dhcp . .', 'pc b4 aftr game', '. dns . .');
  case 'webrtc-audio':
   return across('. . stun .', 'a gw . b', '. . signal .');
  case 'ipv6-path-mtu':
   return chain('client a x c server', 5, 2);
  default:
   return chain(Object.keys(story.nodes).join(' '), 4, 3);
 }
}
