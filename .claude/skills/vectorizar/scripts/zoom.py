"""Uso: python3 zoom.py <imagen> <x0> <y0> <x1> <y1> <salida.png> [ancho=700]
Recorte ampliado sobre blanco, para mirar detalles (tipografía, uniones)."""
import sys
from PIL import Image
im,x0,y0,x1,y1,out=sys.argv[1],*map(int,sys.argv[2:6]),sys.argv[6]; w=int(sys.argv[7]) if len(sys.argv)>7 else 700
i=Image.open(im).convert('RGBA'); bg=Image.new('RGBA',i.size,'white'); bg.alpha_composite(i)
c=bg.crop((x0,y0,x1,y1)); c.resize((w,round(w*(y1-y0)/(x1-x0))),Image.LANCZOS).save(out)
