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
# --- líneas de texto candidatas: componentes del mismo color, alineados y cercanos ---
def lineas(comps):
    cs=list(comps); usados=set(); out=[]
    for c in sorted(cs,key=lambda c:c['bbox'][0]):
        if c['id'] in usados: continue
        grupo=[c]; usados.add(c['id'])
        while True:
            x0,y0,x1,y1=[min(g['bbox'][0] for g in grupo),min(g['bbox'][1] for g in grupo),max(g['bbox'][2] for g in grupo),max(g['bbox'][3] for g in grupo)]
            h=max(g['bbox'][3]-g['bbox'][1] for g in grupo); nuevo=None
            for d in cs:
                if d['id'] in usados or d['color']!=c['color']: continue
                bx0,by0,bx1,by1=d['bbox']; dh=by1-by0
                gap=max(bx0-x1,x0-bx1)
                solape=min(y1,by1)-max(y0,by0)
                alineado=solape>0.5*min(h,dh) and 0.3<dh/h<3.5 and gap<0.9*h
                acento=bx0>=x0-2 and bx1<=x1+2 and by1<=y0+0.3*h and y0-by1<0.25*h and dh<0.3*h
                if alineado or acento: nuevo=d; break
            if not nuevo: break
            grupo.append(nuevo); usados.add(nuevo['id'])
        if len(grupo)>=2:
            ids=[g['id'] for g in grupo]
            out.append(dict(ids=sorted(ids),color=c['color'],bbox=[min(g['bbox'][0] for g in grupo),min(g['bbox'][1] for g in grupo),max(g['bbox'][2] for g in grupo),max(g['bbox'][3] for g in grupo)],piezas=len(grupo)))
    return out
lin=lineas(comps)
json.dump(dict(img=os.path.abspath(a.img),size=[W,H],paleta=['#%02X%02X%02X'%tuple(c) for c in pal],componentes=comps,lineas=lin),open(os.path.join(a.dir,'analisis.json'),'w'),indent=1)
# vista previa
S=max(1,min(4,1600//W)); bg=Image.new('RGBA',(W,H),(255,255,255,255)); bg.alpha_composite(Image.fromarray((A*255).astype(np.uint8)))
im=bg.resize((W*S,H*S),Image.NEAREST); dr=ImageDraw.Draw(im)
for c in comps:
    x0,y0,x1,y1=[v*S for v in c['bbox']]; dr.rectangle([x0,y0,x1,y1],outline=(255,0,0)); dr.text((x0+2,y0+1),str(c['id']),fill=(255,0,0))
for i,l in enumerate(lin):
    x0,y0,x1,y1=[v*S for v in l['bbox']]; dr.rectangle([x0-3,y0-3,x1+3,y1+3],outline=(0,160,0),width=2); dr.text((x0,y1+4),'L%d'%(i+1),fill=(0,160,0))
im.save(os.path.join(a.dir,'analisis.png'))
print(f"{W}x{H} paleta:",' '.join(['#%02X%02X%02X'%tuple(c) for c in pal]))
print('Líneas candidatas a TEXTO (verde en analisis.png). Lee cada palabra y prueba fuentes primero:')
for i,l in enumerate(lin): print(f"  L{i+1} {l['color']} bbox {','.join(map(str,l['bbox']))} piezas {l['piezas']} ids {l['ids']}")
en_lineas={i for l in lin for i in l['ids']}
print('Componentes sueltos (geometría o trazo):')
for c in comps:
    if c['id'] in en_lineas: continue
    print(' ',c['id'],c['color'],'area',c['area'],'bbox',c['bbox'],c.get('forma',''),('rms %.2f'%c['rms']) if 'rms' in c else '',('degradado' if 'degradado' in c else ''))
