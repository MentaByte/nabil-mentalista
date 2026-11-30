"""Paso final para imprenta/edición: SVG 100% curvas con pocos nodos.
Uso: python3 a_curvas.py <entrada.svg> <salida.svg>
- <text> -> contornos con harfbuzz (kerning) + glifos TrueType cuadráticos pasados a cúbicas (qu2cu),
  descomponiendo compuestos (ñ, tildes). Respeta x, y, font-size, letter-spacing, font-weight, clip-path.
- Arcos 'A' en cualquier path -> Béziers cúbicas (<=100° por tramo).
- Quita <style> (fuentes incrustadas) porque ya no hacen falta."""
import re, sys, os, io, uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.qu2cuPen import Qu2CuPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from comun import fuente, fmt
from geometria import path_a_bezier
src,out=sys.argv[1],sys.argv[2]; cache={}
def cargar_fuente(fam,w):
    if (fam,w) not in cache:
        f=TTFont(fuente(fam,int(w))); f.flavor=None
        if 'fvar' in f:
            ax={a.axisTag:a for a in f['fvar'].axes}
            f=instancer.instantiateVariableFont(f,{'wght':max(ax['wght'].minValue,min(ax['wght'].maxValue,w))} if 'wght' in ax else {})
        b=io.BytesIO(); f.save(b); data=b.getvalue(); cache[(fam,w)]=(TTFont(io.BytesIO(data)),data)
    return cache[(fam,w)]
def conv(m):
    t=m.group(0); a=dict(re.findall(r'([\w-]+)="([^"]*)"',t.split('>')[0])); txt=re.search(r'>([^<]*)</text>',t).group(1)
    fam=a['font-family'].split(',')[0].strip().strip("'\""); size=float(a['font-size']); ls=float(a.get('letter-spacing',0)); w=float(a.get('font-weight',400))
    tt,data=cargar_fuente(fam,w); face=hb.Face(data); font=hb.Font(face); up=face.upem; font.scale=(up,up)
    buf=hb.Buffer(); buf.add_str(txt); buf.guess_segment_properties(); hb.shape(font,buf,{"kern":True,"liga":False})
    gs=tt.getGlyphSet(); order=tt.getGlyphOrder(); k=size/up; x=float(a['x']); y=float(a['y']); sp=SVGPathPen(gs,ntos=fmt)
    anchor=a.get('text-anchor','start')
    if anchor!='start':
        tw=sum(p.x_advance*k+ls for p in buf.glyph_positions)-ls; x-=tw if anchor=='end' else tw/2
    for info,pos in zip(buf.glyph_infos,buf.glyph_positions):
        rp=DecomposingRecordingPen(gs); gs[order[info.codepoint]].draw(rp)
        rp.replay(Qu2CuPen(TransformPen(sp,(k,0,0,-k,x+pos.x_offset*k,y-pos.y_offset*k)),max_err=1.0,all_cubic=True))
        x+=pos.x_advance*k+ls
    extra="".join(f' {n}="{a[n]}"' for n in ('clip-path','id','opacity','transform') if n in a)
    return f'<path{extra} fill="{a.get("fill","#000")}" d="{sp.getCommands()}"><title>{txt}</title></path>'
s=open(src).read()
s=re.sub(r'<text\b[^>]*>[^<]*</text>',conv,s)
s=re.sub(r'<style>.*?</style>\s*','',s,flags=re.S)
s=re.sub(r'(<path\b[^>]*?\sd=")([^"]*)"',lambda m:m.group(1)+path_a_bezier(m.group(2))+'"',s)
open(out,'w').write(s); print(out)
