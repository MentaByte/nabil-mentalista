"""Paso 2 (texto). Elige la fuente de Google más parecida SIN mirar imágenes: encaja cada candidata
(familia x peso) en la caja de tinta del original y la puntúa por IoU de forma.
Uso: python3 elegir_fuente.py <img> x0,y0,x1,y1 "<texto>" <#color> [--top 5] [--fuentes "Urbanist:400,500;Jost:400"]
Imprime el ranking y el <text> listo de las mejores. IoU >= ~0.80: fuente válida.
IoU < ~0.70 en todas: rotulación personalizada -> geometría o trazo."""
import sys, os, json, base64, argparse, subprocess, numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from comun import cargar, fuente, AQUI
CANDIDATAS={  # familia: pesos a probar
 'geom':'Urbanist;Questrial;Didact Gothic;Outfit;Jost;Lexend;Kumbh Sans;League Spartan;Josefin Sans;Sora;Red Hat Display;Plus Jakarta Sans;Manrope;DM Sans;Poppins;Montserrat;Raleway',
 'redonda':'Comfortaa;Quicksand;Varela Round;Nunito;Fredoka;Baloo 2;Rubik',
 'neutra':'Inter;Roboto;Open Sans;Lato;Work Sans;Mulish;Nunito Sans;Cabin;Ubuntu;Titillium Web;Barlow;Archivo;Exo 2',
 'estrecha':'Oswald;Bebas Neue;Anton;Teko;Abel;Barlow Condensed',
 'serif':'Playfair Display;Lora;Merriweather;Libre Baskerville;Cormorant Garamond;DM Serif Display;Roboto Slab',
 'script':'Pacifico;Dancing Script;Great Vibes;Lobster;Righteous;Orbitron'}
ap=argparse.ArgumentParser(); ap.add_argument('img'); ap.add_argument('caja'); ap.add_argument('texto'); ap.add_argument('color')
ap.add_argument('--top',type=int,default=5); ap.add_argument('--fuentes'); ap.add_argument('--pesos',default='300,400,500,700'); a=ap.parse_args()
if a.fuentes:
    pares=[(f.split(':')[0].strip(),int(w)) for f in a.fuentes.split(';') for w in (f.split(':')[1].split(',') if ':' in f else ['400'])]
else:
    pesos=[int(w) for w in a.pesos.split(',')]
    pares=[(f,w) for g in CANDIDATAS.values() for f in g.split(';') for w in pesos]
def baja(p):
    try: return (p[0],p[1],fuente(*p))
    except Exception: return None
with ThreadPoolExecutor(16) as ex: fs=[r for r in ex.map(baja,pares) if r]
# quita pesos inexistentes (Google devuelve el mismo archivo) -> dedup por contenido
vistos={}; uniq=[]
for fam,w,pth in fs:
    k=(fam,os.path.getsize(pth))
    if k in vistos: continue
    vistos[k]=1; uniq.append(dict(fam=fam,w=w,path=pth))
A=cargar(a.img); x0,y0,x1,y1=map(int,a.caja.split(',')); h=y1-y0; m=max(4,int(0.25*h)); K=max(0.25,min(4.0,160/h))  # alto de trabajo ~160 px
cx0,cy0,cx1,cy1=max(0,x0-m),max(0,y0-m),min(A.shape[1],x1+m),min(A.shape[0],y1+m)
crop=Image.fromarray((A[cy0:cy1,cx0:cx1,3]*255).astype(np.uint8)).resize((round((cx1-cx0)*K),round((cy1-cy0)*K)),Image.LANCZOS)
o=dict(texto=a.texto,K=K,W=crop.width,H=crop.height,alpha=base64.b64encode(crop.tobytes()).decode(),
       caja=[(x0-cx0)*K,(y0-cy0)*K,(x1-cx0)*K,(y1-cy0)*K],off=[cx0,cy0],fuentes=uniq)
tmp=os.path.join(os.path.dirname(uniq[0]['path']),'_elegir.json'); json.dump(o,open(tmp,'w'))
pr=subprocess.run(['node',os.path.join(AQUI,'elegir_fuente.js'),tmp],capture_output=True,text=True)
if pr.returncode: sys.exit(pr.stderr[-800:])
res=json.loads(pr.stdout)
res.sort(key=lambda r:-r['iou']); f2=lambda v: (f"{v:.2f}").rstrip('0').rstrip('.')
print(f"{len(res)} fuentes probadas. Ranking:")
for r in res[:max(a.top,10)]: print(f"  {r['iou']:.3f}  {r['fam']} {r['w']}")
print("Mejores (<text> listo):")
for r in res[:a.top]:
    print(f'<text x="{f2(r["x"])}" y="{f2(r["y"])}" font-family="{r["fam"]}, sans-serif" font-weight="{r["w"]}" font-size="{f2(r["size"])}" letter-spacing="{f2(r["ls"])}" fill="{a.color}">{a.texto}</text>')
