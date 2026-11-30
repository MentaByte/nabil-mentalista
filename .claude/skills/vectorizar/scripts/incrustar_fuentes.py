"""Versión editable: incrusta en el SVG (como @font-face base64) las fuentes de sus <text>.
Uso: python3 incrustar_fuentes.py <entrada.svg> <salida.svg>
Se ve igual en cualquier navegador; en Affinity/Illustrator/Figma hay que tener las fuentes instaladas."""
import re, sys, os, base64
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from comun import fuente
s=open(sys.argv[1]).read(); usadas=set()
for t in re.findall(r'<text\b[^>]*>',s):
    fam=re.search(r'font-family="([^"]+)"',t).group(1).split(',')[0].strip().strip("'\""); w=int(float((re.search(r'font-weight="([^"]+)"',t) or [0,'400'])[1])); usadas.add((fam,w))
css="".join(f"@font-face{{font-family:'{f}';font-weight:{w};src:url(data:font/woff2;base64,{base64.b64encode(open(fuente(f,w),'rb').read()).decode()}) format('woff2');}}" for f,w in sorted(usadas))
s=re.sub(r'<style>.*?</style>\s*','',s,flags=re.S)
s=s.replace('<defs>',f'<defs><style>{css}</style>',1) if '<defs>' in s else re.sub(r'(<svg\b[^>]*>)',lambda m:m.group(1)+f'<defs><style>{css}</style></defs>',s,count=1)
open(sys.argv[2],'w').write(s); print(sys.argv[2],sorted(usadas))
