// Ajusta un texto real a la caja de tinta del original midiendo PÍXELES dibujados (no measureText).
// Uso: node ajustar_texto.js '<json>' con {"texto","fuente":"ruta.woff2","familia","peso","caja":[x0,y0,x1,y1],"color"}
// Devuelve un <text> con font-size (alto de tinta) y letter-spacing (ancho de tinta) ajustados.
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const o=JSON.parse(process.argv[2]);const b=await chromium.launch();const p=await b.newPage();
const f=fs.readFileSync(o.fuente).toString('base64');
await p.setContent(`<style>@font-face{font-family:F;src:url(data:font/woff2;base64,${f});font-weight:1 1000}</style><canvas id=c></canvas>`);
const r=await p.evaluate(async(o)=>{await document.fonts.load(`${o.peso} 100px F`);
 const K=8, cv=document.getElementById('c'), ctx=cv.getContext('2d',{willReadFrequently:true});
 const [x0,y0,x1,y1]=o.caja, Ht=y1-y0, Wt=x1-x0, n=[...o.texto].length;
 const ink=(size,ls)=>{const W=Math.ceil((Wt*1.6+size*2)*K), H=Math.ceil(size*3*K), P=size*K, B=size*2*K;
   cv.width=W; cv.height=H; ctx.font=`${o.peso} ${size*K}px F`; ctx.letterSpacing=(ls*K)+'px'; ctx.fillStyle='#000'; ctx.fillText(o.texto,P,B);
   const d=ctx.getImageData(0,0,W,H).data; let l=W,r=-1,t=H,bt=-1;
   for(let y=0;y<H;y++)for(let x=0;x<W;x++){const a=d[(y*W+x)*4+3]; if(a>127){if(x<l)l=x;if(x>r)r=x;if(y<t)t=y;if(y>bt)bt=y;}}
   return {l:(l-P)/K,r:(r+1-P)/K,t:(t-B)/K,b:(bt+1-B)/K};};
 let size=Ht, ls=0, k;
 for(let i=0;i<5;i++){k=ink(size,ls); size*=Ht/(k.b-k.t); k=ink(size,ls); ls+=(Wt-(k.r-k.l))/Math.max(1,n-1);}
 k=ink(size,ls); return {size,ls,x:x0-k.l,y:y0-k.t,w:k.r-k.l,h:k.b-k.t};},o);
const f2=v=>(+v.toFixed(2)).toString();
console.log(`<text x="${f2(r.x)}" y="${f2(r.y)}" font-family="${o.familia}, sans-serif" font-weight="${o.peso}" font-size="${f2(r.size)}" letter-spacing="${f2(r.ls)}" fill="${o.color}">${o.texto}</text>`);
await b.close();})();
