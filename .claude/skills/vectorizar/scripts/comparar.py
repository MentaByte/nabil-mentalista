"""Verificación. Uso: python3 comparar.py <imagen_original> <archivo.svg> [diff.png] [--zona x0,y0,x1,y1]
Renderiza el SVG a 4x, lo reduce al tamaño del original y compara la opacidad.
Imprime IoU (1.0 = idéntico) y nodos por <path>. diff.png: rojo = sobra en el SVG, azul = falta."""
import sys, os, re, numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from comun import cargar, render, contar_nodos
from PIL import Image
args=[a for a in sys.argv[1:] if not a.startswith('--zona')]; zona=next((a.split('=')[1] if '=' in a else None for a in sys.argv if a.startswith('--zona')),None)
img,svg=args[0],args[1]; diff=args[2] if len(args)>2 else None
O=cargar(img); H,W=O.shape[:2]
R=render(svg,'/tmp/_vect_cmp.png',W*4,H*4)
r=np.array(Image.fromarray((R*255).astype(np.uint8)).resize((W,H),Image.BOX)).astype(float)[...,3]/255; o=O[...,3]
if zona:
    x0,y0,x1,y1=map(int,zona.split(',')); r=r[y0:y1,x0:x1]; o=o[y0:y1,x0:x1]
print('IoU %.4f'%(np.minimum(r,o).sum()/np.maximum(r,o).sum()))
if diff:
    d=r-o; im=np.full(d.shape+(3,),255,np.uint8); im[d>0.3]=[255,0,0]; im[d<-0.3]=[0,0,255]
    Image.fromarray(im).resize((d.shape[1]*2,d.shape[0]*2),Image.NEAREST).save(diff)
s=open(svg).read(); tot=0
for m in re.finditer(r'<path\b[^>]*?\sd="([^"]*)"[^>]*>(?:<title>([^<]*)</title>)?',s):
    tag=m.group(0); n=contar_nodos(m.group(1)); tot+=n
    name=m.group(2) or (re.search(r'id="([^"]+)"',tag).group(1) if 'id="' in tag else m.group(1)[:14])
    print(f'  {name}: {n} nodos')
print('  total',tot,'nodos;',s.count('<text'),'<text>')
