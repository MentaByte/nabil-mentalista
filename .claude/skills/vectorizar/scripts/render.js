// Uso: node render.js <in.svg|in.html> <out.png> <ancho> <alto> [esperaMs]
// Renderiza con fondo transparente. Si la entrada es SVG fuerza width/height.
const {chromium}=require('playwright');const path=require('path');
(async()=>{const [,,inp,out,w,h,wait]=process.argv;const W=+w,H=+h;
const b=await chromium.launch();const p=await b.newPage({viewport:{width:W,height:H}});
await p.goto('file://'+path.resolve(inp));
await p.evaluate(([W,H])=>{const s=document.querySelector('svg');if(s&&document.documentElement===s){s.setAttribute('width',W);s.setAttribute('height',H);}},[W,H]);
await p.waitForTimeout(+(wait||600));await p.screenshot({path:out,omitBackground:true,fullPage:!inp.endsWith('.svg')});await b.close();})();
