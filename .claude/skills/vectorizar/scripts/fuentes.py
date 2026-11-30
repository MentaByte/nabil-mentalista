"""Paso 3a. Hoja comparativa: recorte del original arriba y el mismo texto en cada fuente candidata.
Uso: python3 fuentes.py <imagen> x0,y0,x1,y1 "<texto>" <salida.png> "Urbanist:500" "Questrial:400" ...
Mira la hoja y elige por: forma de a/g (1 o 2 pisos), remates de t/l, alto de x vs ascendentes, ancho."""
import sys, os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from comun import render
from PIL import Image
img,caja,texto,out,*fs=sys.argv[1:]
x0,y0,x1,y1=map(int,caja.split(',')); d=os.path.dirname(os.path.abspath(out))
i=Image.open(img).convert('RGBA'); bg=Image.new('RGBA',i.size,'white'); bg.alpha_composite(i)
crop=os.path.join(d,'_orig_crop.png'); h=110; w=round(h*(x1-x0)/(y1-y0)); bg.crop((x0,y0,x1,y1)).resize((w,h),Image.LANCZOS).save(crop)
links="".join(f"<link href='https://fonts.googleapis.com/css2?family={f.split(':')[0].replace(' ','+')}:wght@{f.split(':')[1] if ':' in f else 400}&display=block' rel=stylesheet>" for f in fs)
rows="".join(f"<div><small>{f}</small><span style=\"font-family:'{f.split(':')[0]}';font-weight:{f.split(':')[1] if ':' in f else 400}\">{texto}</span></div>" for f in fs)
html=f"""<html><head>{links}<style>body{{margin:10px;background:#fff;color:#000}}div{{display:flex;align-items:center;gap:16px;height:{h+10}px}}small{{font:13px sans-serif;width:150px}}span{{font-size:{h*0.9:.0f}px;line-height:1}}</style></head>
<body><div><small>ORIGINAL</small><img src='{os.path.basename(crop)}'></div>{rows}</body></html>"""
hp=os.path.join(d,'_fuentes.html'); open(hp,'w').write(html)
render(hp,out,max(900,w+200),(h+10)*(len(fs)+1)+20,2500); print(out)
