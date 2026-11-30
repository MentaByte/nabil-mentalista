"""Paso 3b. Coloca texto real encajado en la caja de tinta del original.
Uso: python3 ajustar_texto.py "<texto>" "<Familia Google>" <peso> x0,y0,x1,y1 <#color>
La caja es la tinta del texto en píxeles del original (bbox del componente o unión de varios).
Imprime el <text> listo para pegar (con font-size, letter-spacing, x, y)."""
import sys, os, json, subprocess
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from comun import fuente, AQUI
t,fam,peso,caja,col=sys.argv[1:6]
o=dict(texto=t,familia=fam,peso=int(peso),caja=[float(v) for v in caja.split(',')],color=col,fuente=fuente(fam,int(peso)))
subprocess.run(['node',os.path.join(AQUI,'ajustar_texto.js'),json.dumps(o)],check=True)
