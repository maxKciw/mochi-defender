const {chromium}=require('playwright'); const http=require('http'),fs=require('fs'),path=require('path');
const srv=http.createServer((q,s)=>{const f=path.join(__dirname,decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){s.writeHead(404);return s.end()}s.writeHead(200,{'Content-Type':f.endsWith('.js')?'text/javascript':f.endsWith('.html')?'text/html':'application/octet-stream'});s.end(d)})}).listen(8765);
(async()=>{const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist']});const p=await b.newPage({viewport:{width:900,height:600}});
p.on('console',m=>console.log('console',m.text()));
await p.goto('http://localhost:8765/index.html');await p.waitForFunction('window.ready===true',{timeout:180000});
const views=[['vorne-links',35,22,420],['hinten-rechts',215,22,420],['seite',90,5,480],['oben',60,70,420],['unten',40,-55,380]];
for(const [n,a,e,d] of views){await p.evaluate(([a,e,d])=>window.shot(a,e,d),[a,e,d]);await p.screenshot({path:`../defender/vorschau_${n}.png`});}
await b.close();srv.close();})();
