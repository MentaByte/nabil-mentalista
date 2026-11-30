"""Paso 2 (respaldo). Traza con potrace los componentes indicados, agrupados por color.
Uso: python3 trazar.py <dir> <salida_fragmento.svg> [--solo 1,2] [--excluir 3,4] [--escala 4] [--tol 0.6]
Escribe SOLO un fragmento (<g>...</g>) para pegar en el SVG final; imprime nodos por grupo.
Ajustes pensados para pocos nodos: escala moderada + opttolerance alta."""
import sys, os, json, argparse, numpy as np, potrace
from PIL import Image
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from comun import cargar, fmt
ap=argparse.ArgumentParser(); ap.add_argument('dir'); ap.add_argument('out')
ap.add_argument('--solo',default=''); ap.add_argument('--excluir',default='')
ap.add_argument('--escala',type=int,default=4); ap.add_argument('--tol',type=float,default=0.6); ap.add_argument('--alphamax',type=float,default=1.0)
a=ap.parse_args()
js=json.load(open(os.path.join(a.dir,'analisis.json'))); lab=np.load(os.path.join(a.dir,'lab.npy'))
A=cargar(js['img']); H,W=lab.shape; S=a.escala
solo={int(x) for x in a.solo.split(',') if x}; exc={int(x) for x in a.excluir.split(',') if x}
sel=[c for c in js['componentes'] if (not solo or c['id'] in solo) and c['id'] not in exc]
def trazar(mask_alpha):
    big=np.array(Image.fromarray((mask_alpha*255).astype(np.uint8)).resize((W*S,H*S),Image.LANCZOS))>127
    # potracer trata True como fondo -> invertir
    p=potrace.Bitmap(~big).trace(turdsize=2*S*S,alphamax=a.alphamax,opticurve=True,opttolerance=a.tol)
    d=[]
    for c in p:
        s=c.start_point; d.append(f"M{fmt(s.x/S)},{fmt(s.y/S)}")
        for g in c.segments:
            if g.is_corner: d.append(f"L{fmt(g.c.x/S)},{fmt(g.c.y/S)}L{fmt(g.end_point.x/S)},{fmt(g.end_point.y/S)}")
            else: d.append(f"C{fmt(g.c1.x/S)},{fmt(g.c1.y/S)} {fmt(g.c2.x/S)},{fmt(g.c2.y/S)} {fmt(g.end_point.x/S)},{fmt(g.end_point.y/S)}")
        d.append("Z")
    return "".join(d)
out=[]
for col in dict.fromkeys(c['color'] for c in sel):
    ids=[c['id'] for c in sel if c['color']==col]
    m=np.isin(lab,ids)
    # incluir el borde antialias (1 px) del propio componente
    from PIL import ImageFilter
    md=np.array(Image.fromarray(m.astype(np.uint8)*255).filter(ImageFilter.MaxFilter(3)))>0
    al=A[...,3]*md*(np.isin(lab,ids)|(lab==0))
    d=trazar(al); n=d.count('C')+d.count('L')
    out.append(f'<g id="potrace-{col[1:]}"><path fill="{col}" fill-rule="evenodd" d="{d}"/></g>')
    print(col,'ids',ids,'nodos',n)
open(a.out,'w').write("\n".join(out))
