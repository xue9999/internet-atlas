import AppKit
import WebKit
import Foundation

let app=NSApplication.shared
app.setActivationPolicy(.prohibited)
let configuration=WKWebViewConfiguration()
configuration.websiteDataStore=WKWebsiteDataStore.nonPersistent()
let view=WKWebView(frame:NSRect(x:0,y:0,width:1440,height:940),configuration:configuration)
final class Check: NSObject, WKNavigationDelegate {
 func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
  webView.evaluateJavaScript("""
    (function(){
      const counts=[document.querySelectorAll('.node').length,document.querySelectorAll('.wire').length,document.querySelectorAll('.wire-label').length];
      const data=JSON.parse(document.getElementById('data').textContent);
      const n=document.querySelector('[data-node="o_waw"]');
      const home=document.getElementById('map').getAttribute('viewBox');
      const tools=Array.from(document.querySelectorAll('#rail button'),b=>b.dataset.act);
      document.querySelector('header [data-act="stories"]').click();
      const cards=Array.from(document.querySelectorAll('#inside [data-story]'));
      const gallery=cards.length===data.stories.length&&cards.every((card,i)=>card.textContent.includes(data.stories[i].title))&&
        !document.querySelector('#tracker,[data-path],.ptJourneys,[data-pt="journeys"]');
      const player=document.getElementById('packetPlayer'),q=s=>player.querySelector(s);
      const all=s=>Array.from(player.querySelectorAll(s));
      const point=(element,p=new DOMPoint())=>p.matrixTransform(element.getScreenCTM());
      const near=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y)<1;
      let completed=0,atlasHops=0,flowStories=0;
      for(const [i,card] of cards.entries()){
        card.click();
        const story=data.stories[i], first=story.packets[0];
        const start=player.open&&q('#storyTitle').textContent===story.title&&q('.ptExplain p').textContent===first.hops[0][7];
        const view=q('.ptVector'),slider=q('input[type="range"]');
        const hops=story.packets.flatMap(p=>p.hops);
        const require=(ok,label)=>{if(!ok)throw Error(story.id+' step '+slider.value+' '+label)};
        const box=view.getAttribute('viewBox');
        require(view.classList.contains('ptAtlas')&&q('[data-pt="map"][aria-pressed=true]'),'default Atlas');
        function checkRoute(){
          const frame=view.getBoundingClientRect();
          const pins=new Map(all('.ptActor').map(el=>[el.dataset.actor,point(el)]));
          require(pins.size===Object.keys(story.nodes).length,'whole conversation');
          for(const [key,p] of pins){
            require(p.x>=frame.left&&p.x<=frame.right&&p.y>=frame.top&&p.y<=frame.bottom,'off map '+key);
          }
          return pins
        }
        function checkHop([a,b],pins){
          const path=q('.ptEdge[data-state="now"] .ptTravel');
          require(path&&all('.ptTravel').length===1,'one active link');
          require(all('.ptReceive').length===1&&q('.ptReceive').dataset.actor===b,'receiver');
          // A response may use an existing connection in the opposite direction.
          const u=point(path,path.getPointAtLength(0)),v=point(path,path.getPointAtLength(path.getTotalLength()));
          const from=pins.get(a),to=pins.get(b);
          require((near(u,from)&&near(v,to))||(near(v,from)&&near(u,to)),'disconnected link '+a+' → '+b)
        }
        const pins=checkRoute();
        let advanced=false;
        require(+slider.max===hops.length-1,'range length');
        for(const [j,hop] of hops.entries()){
          if(j===1){
            q('[data-pt="next"]').click();
            advanced=slider.value==='1';
          }else if(j){
            slider.value=j;
            slider.dispatchEvent(new Event('input',{bubbles:true}));
          }
          require(view.getAttribute('viewBox')===box&&all('.ptActor').length===pins.size,'frame changed');
          checkHop(hop,pins);
          atlasHops++;
        }
        if(start&&advanced&&!q('.ptResult').hidden&&q('.ptResult p').textContent===story.outcome&&
           q('.ptExplain p').textContent===story.packets.at(-1).hops.at(-1)[7]&&player.querySelectorAll('.ptLayer').length===5)completed++;
        q('[data-pt="flow"]').click();
        require(!view.classList.contains('ptAtlas')&&q('[data-pt="flow"][aria-pressed=true]'),'Flow mode');
        checkHop(hops.at(-1),checkRoute());
        flowStories++;
        q('[data-pt="menu"]').click()
      }
      return JSON.stringify({counts,home,tools,gallery,completed,atlasHops,flowStories,
        pass:!!n&&!!home&&tools.join(' ')==='home jump networks stories terms'&&gallery&&
          completed===data.stories.length&&completed>=20&&flowStories===completed&&
          counts[0]===Object.keys(data.nodes).length&&counts[1]===data.edges.length&&counts[2]===counts[1]});
    })()
    """) { value,error in
      if let error=error { print(error); exit(2) }
      let report=value as? String ?? ""
      print(report)
      exit(report.contains("\"pass\":true") ? 0:1)
    }
 }
}
let check=Check()
view.navigationDelegate=check
let html=try String(contentsOfFile:"Internet-Atlas.html",encoding:.utf8)
view.loadHTMLString(html,baseURL:nil)
// Allow for a WebKit layout pass at each hop across all stories.
DispatchQueue.main.asyncAfter(deadline:.now()+120){print("WebKit verification timeout"); exit(3)}
app.run()
