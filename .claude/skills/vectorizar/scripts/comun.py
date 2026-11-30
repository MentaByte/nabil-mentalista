"""Utilidades compartidas de /vectorizar."""
import os, subprocess, json, io, re, urllib.request, numpy as np
from PIL import Image
AQUI=os.path.dirname(os.path.abspath(__file__))
CACHE=os.path.expanduser('~/.cache/vectorizar'); os.makedirs(CACHE,exist_ok=True)
fmt=lambda v: f"{v:.2f}".rstrip('0').rstrip('.')

def cargar(img):
    """RGBA float [0..1]; si no hay transparencia, el fondo (color de la esquina) pasa a alfa 0."""
    a=np.array(Image.open(img).convert('RGBA')).astype(float)/255
    if a[...,3].min()>0.99:
        bg=a[0,0,:3]; d=np.abs(a[...,:3]-bg).max(-1); a[...,3]=np.clip(d*4,0,1)
    return a

def render(svg, png, w, h, wait=600):
    subprocess.run(['node',os.path.join(AQUI,'render.js'),svg,png,str(w),str(h),str(wait)],check=True)
    return np.array(Image.open(png).convert('RGBA')).astype(float)/255

def componentes(mask):
    """Etiquetado 8-conexo sin scipy. Devuelve (labels, lista de dicts ordenada por área)."""
    H,W=mask.shape; lab=np.zeros((H,W),np.int32); n=0; out=[]
    ys,xs=np.nonzero(mask)
    for y0,x0 in zip(ys,xs):
        if lab[y0,x0]: continue
        n+=1; st=[(y0,x0)]; lab[y0,x0]=n; py=[];px=[]
        while st:
            y,x=st.pop(); py.append(y); px.append(x)
            for dy in(-1,0,1):
                for dx in(-1,0,1):
                    yy,xx=y+dy,x+dx
                    if 0<=yy<H and 0<=xx<W and mask[yy,xx] and not lab[yy,xx]: lab[yy,xx]=n; st.append((yy,xx))
        out.append(dict(id=n,area=len(px),bbox=[int(min(px)),int(min(py)),int(max(px))+1,int(max(py))+1]))
    return lab,sorted(out,key=lambda c:-c['area'])

UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36'
def fuente(familia, peso=400):
    """Descarga (con caché) el woff2 'latin' de Google Fonts. Familias variables: pide el rango completo."""
    nom=f"{familia.replace(' ','_')}-{peso}.woff2"; ruta=os.path.join(CACHE,nom)
    if os.path.exists(ruta): return ruta
    def css(q):
        req=urllib.request.Request(f"https://fonts.googleapis.com/css2?family={familia.replace(' ','+')}:wght@{q}",headers={'User-Agent':UA})
        return urllib.request.urlopen(req).read().decode()
    try: c=css(peso)
    except Exception: c=css(400)
    bloques=re.split(r'/\*\s*([\w-]+)\s*\*/',c); url=None
    for i in range(1,len(bloques),2):
        if bloques[i]=='latin': url=re.search(r'url\((https://[^)]+)\)',bloques[i+1]).group(1)
    url=url or re.search(r'url\((https://[^)]+)\)',c).group(1)
    urllib.request.urlretrieve(url,ruta); return ruta

def contar_nodos(d):
    return len(re.findall(r'[MLHVCSQTA]',d,flags=re.I))
