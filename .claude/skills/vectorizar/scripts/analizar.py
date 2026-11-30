"""Paso 1. Uso: python3 analizar.py <imagen> <dir_trabajo> [--colores N]
Detecta paleta, separa capas por color, etiqueta componentes y clasifica cada uno
(arco/anillo/disco/otro, degradado). Escribe analisis.json, lab.npy, capas.npy y
analisis.png (imagen ampliada con el id de cada componente). Imprime un resumen corto."""
import sys, os, json, argparse, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from comun import cargar, componentes
from geometria import ajustar_anillo
ap=argparse.ArgumentParser(); ap.add_argument('img'); ap.add_argument('dir'); ap.add_argument('--colores',type=int,default=6)
ap.add_argument('--min-area',type=int,default=12); a=ap.parse_args()
os.makedirs(a.dir,exist_ok=True)
A=cargar(a.img); H,W=A.shape[:2]; op=A[...,3]>0.5
px=(A[op][:,:3]*255).astype(np.uint8)
q=Image.fromarray(px[None]).quantize(a.colores,method=Image.Quantize.MEDIANCUT)
pal=np.array(q.getpalette()[:a.colores*3]).reshape(-1,3)
cnt=np.bincount(np.array(q).ravel(),minlength=a.colores)
# fusiona colores casi iguales y descarta los muy minoritarios
keep=[]
for i in np.argsort(-cnt):
    if cnt[i]<0.01*cnt.sum(): continue
    if any(np.abs(pal[i]-pal[j]).max()<24 for j in keep): continue
    keep.append(i)
pal=pal[keep]
d=((A[...,None,:3]*255-pal[None,None])**2).sum(-1); capa=d.argmin(-1); capa[A[...,3]<0.1]=-1
np.save(os.path.join(a.dir,'capas.npy'),capa)
lab=np.zeros((H,W),np.int32); comps=[]; nid=0
for ci,col in enumerate(pal):
    l,cs=componentes(capa==ci)
    for c in cs:
        if c['area']<a.min_area: continue
        nid+=1; m=l==c['id']; lab[m]=nid
        rgb=A[m][:,:3]*255; var=float(rgb.std(0).max())
        info=dict(id=nid,color='#%02X%02X%02X'%tuple(col),area=c['area'],bbox=c['bbox'])
        if var>18: info['degradado']=round(var,1)
        if c['area']>150:
            g=ajustar_anillo(A[...,3]*m)
            if g: info['forma']=g['tipo']; info['rms']=g['rms']
        comps.append(info)
np.save(os.path.join(a.dir,'lab.npy'),lab)
json.dump(dict(img=os.path.abspath(a.img),size=[W,H],paleta=['#%02X%02X%02X'%tuple(c) for c in pal],componentes=comps),open(os.path.join(a.dir,'analisis.json'),'w'),indent=1)
# vista previa
S=max(1,min(4,1600//W)); bg=Image.new('RGBA',(W,H),(255,255,255,255)); bg.alpha_composite(Image.fromarray((A*255).astype(np.uint8)))
im=bg.resize((W*S,H*S),Image.NEAREST); dr=ImageDraw.Draw(im)
for c in comps:
    x0,y0,x1,y1=[v*S for v in c['bbox']]; dr.rectangle([x0,y0,x1,y1],outline=(255,0,0)); dr.text((x0+2,y0+1),str(c['id']),fill=(255,0,0))
im.save(os.path.join(a.dir,'analisis.png'))
print(f"{W}x{H} paleta:",' '.join(['#%02X%02X%02X'%tuple(c) for c in pal]))
for c in comps: print(' ',c['id'],c['color'],'area',c['area'],'bbox',c['bbox'],c.get('forma',''),('rms %.2f'%c['rms']) if 'rms' in c else '',('degradado' if 'degradado' in c else ''))
