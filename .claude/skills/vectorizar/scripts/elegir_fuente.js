// Ayudante de elegir_fuente.py: encaja cada fuente en la caja (alto y ancho de tinta) y puntúa IoU con el original.
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const o=JSON.parse(fs.readFileSync(process.argv[2]));const b=await chromium.launch();const p=await b.newPage();
await p.setContent('<canvas id=c></canvas>');
const out=[];
for(const f of o.fuentes){ f.b64=fs.readFileSync(f.path).toString('base64'); }
const res=await p.evaluate(async(o)=>{
 const al=Uint8Array.from(atob(o.alpha),c=>c.charCodeAt(0)); const W=o.W,H=o.H,K=o.K;
 const cv=document.getElementById('c'); const ctx=cv.getContext('2d',{willReadFrequently:true});
 // desenfoque de caja separable (2 pasadas): puntúa la forma, tolera desajustes de ~1 px del original
 const R=Math.max(1,Math.round((o.caja[3]-o.caja[1])/40));
 const blur=(a)=>{let s=Float32Array.from(a),t=new Float32Array(W*H);
  for(let pass=0;pass<2;pass++){
   for(let y=0;y<H;y++){let acc=0;for(let x=-R;x<W+R;x++){if(x+R<W)acc+=s[y*W+x+R];if(x-R-1>=0)acc-=s[y*W+x-R-1];if(x>=0&&x<W)t[y*W+x]=acc;}}
   for(let x=0;x<W;x++){let acc=0;for(let y=-R;y<H+R;y++){if(y+R<H)acc+=t[(y+R)*W+x];if(y-R-1>=0)acc-=t[(y-R-1)*W+x];if(y>=0&&y<H)s[y*W+x]=acc;}}}
  return s;};
 const alB=blur(al);
 const [bx0,by0,bx1,by1]=o.caja, Ht=by1-by0, Wt=bx1-bx0, n=[...o.texto].length; const out=[];
 const ink=(fam,w,size,ls)=>{const CW=Math.ceil(Wt*1.8+size*2), CH=Math.ceil(size*3), P=size, B=size*2;
   cv.width=CW; cv.height=CH; ctx.font=`${w} ${size}px "${fam}"`; ctx.letterSpacing=ls+'px'; ctx.fillText(o.texto,P,B);
   const d=ctx.getImageData(0,0,CW,CH).data; let l=CW,r=-1,t=CH,bt=-1;
   for(let y=0;y<CH;y++)for(let x=0;x<CW;x++){if(d[(y*CW+x)*4+3]>127){if(x<l)l=x;if(x>r)r=x;if(y<t)t=y;if(y>bt)bt=y;}}
   return r<0?null:{l:l-P,r:r+1-P,t:t-B,b:bt+1-B};};
 for(const f of o.fuentes){ const fam='F'+out.length;
  try{ const ff=new FontFace(fam,Uint8Array.from(atob(f.b64),c=>c.charCodeAt(0)),{weight:String(f.w)}); await ff.load(); document.fonts.add(ff);}catch(e){continue;}
  let size=Ht, ls=0, k, ok=true;
  for(let i=0;i<4;i++){k=ink(fam,f.w,size,ls); if(!k){ok=false;break;} size*=Ht/(k.b-k.t); k=ink(fam,f.w,size,ls); ls+=(Wt-(k.r-k.l))/Math.max(1,n-1);}
  if(!ok) continue; k=ink(fam,f.w,size,ls); const x=bx0-k.l, y=by0-k.t;
  cv.width=W; cv.height=H; ctx.font=`${f.w} ${size}px "${fam}"`; ctx.letterSpacing=ls+'px'; ctx.fillText(o.texto,x,y);
  const d=ctx.getImageData(0,0,W,H).data; const mine=new Uint8Array(W*H); for(let i=0;i<W*H;i++)mine[i]=d[i*4+3];
  const mB=blur(mine); let I=0,U=0;
  for(let i=0;i<W*H;i++){const m=mB[i], g=alB[i]; I+=Math.min(m,g); U+=Math.max(m,g);}
  out.push({fam:f.fam,w:f.w,iou:I/U,size:size/K,ls:ls/K,x:x/K+o.off[0],y:y/K+o.off[1]}); }
 return out;},o);
console.log(JSON.stringify(res));await b.close();})();
