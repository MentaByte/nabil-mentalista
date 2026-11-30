"""Reconstrucción geométrica (pocos nodos) de formas curvas.
  python3 geometria.py auto <dir> <id> [--color #hex]   -> intenta disco/anillo/arco; imprime <path>/<ellipse>
  python3 geometria.py cuadrantes <dir> <id> --centro cx,cy --ang a0,a1
        -> ajusta los bordes exterior e interior entre los ángulos a0..a1 (grados, y hacia abajo)
           con hasta 4 cuartos de elipse ejes-alineados (siempre enlazan con tangente suave).
           Úsalo para curvas tipo "panza de un 3/5/S" y compón el path a mano con rectas.
Funciones importables: ajustar_anillo, elipse_pt, arco_a_bezier, path_a_bezier."""
import sys, os, json, math, re, argparse, numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from comun import fmt

def _bilin(al,x,y):
    H,W=al.shape; x=np.clip(x-0.5,0,W-1.001); y=np.clip(y-0.5,0,H-1.001)
    x0=np.floor(x).astype(int); y0=np.floor(y).astype(int); fx=x-x0; fy=y-y0
    return al[y0,x0]*(1-fx)*(1-fy)+al[y0,x0+1]*fx*(1-fy)+al[y0+1,x0]*(1-fx)*fy+al[y0+1,x0+1]*fx*fy

def _rayos(al,cx,cy,angs,rmax):
    rr=np.arange(0,rmax,0.05); I=[];O=[];ok=[]
    for a in angs:
        c,s=math.cos(math.radians(a)),math.sin(math.radians(a)); v=_bilin(al,cx+rr*c,cy+rr*s)>0.5
        idx=np.nonzero(v)[0]
        if len(idx):
            i0=idx[0]; fin=np.nonzero(~v[i0:])[0]; i1=i0+(fin[0]-1 if len(fin) else len(v)-1-i0)  # primer tramo continuo
            r0,r1=rr[i0],rr[i1]
            I.append((cx+r0*c,cy+r0*s,r0)); O.append((cx+r1*c,cy+r1*s,r1)); ok.append(True)
        else: I.append(None);O.append(None);ok.append(False)
    return I,O,np.array(ok)

def ajustar_elipse(P):
    """Elipse ejes-alineados por mínimos cuadrados -> (cx,cy,rx,ry,rms_px)."""
    P=np.asarray(P,float); mx,my=P.mean(0); x,y=P[:,0]-mx,P[:,1]-my; M=np.c_[x*x,y*y,x,y]
    A,C,D,E=np.linalg.lstsq(M,np.ones(len(x)),rcond=None)[0]
    if A<=0 or C<=0: return None
    cx,cy=-D/(2*A),-E/(2*C); k=1+A*cx*cx+C*cy*cy
    if k<=0: return None
    rx,ry=math.sqrt(k/A),math.sqrt(k/C); x,y=x-cx,y-cy; cx+=mx; cy+=my
    res=(np.sqrt((x/rx)**2+(y/ry)**2)-1)*(rx+ry)/2
    return cx,cy,rx,ry,float(np.sqrt((res**2).mean()))

def elipse_pt(c,rx,ry,deg):
    """Punto de la elipse en la dirección polar 'deg' desde su centro (corte radial)."""
    a=math.radians(deg); co,si=math.cos(a),math.sin(a); r=1/math.sqrt((co/rx)**2+(si/ry)**2)
    return c[0]+r*co,c[1]+r*si

def ajustar_anillo(al, tol=0.6):
    ys,xs=np.nonzero(al>0.5)
    if len(xs)<50: return None
    m=al>0.5; borde=m&~(np.roll(m,1,0)&np.roll(m,-1,0)&np.roll(m,1,1)&np.roll(m,-1,1))
    by,bx=np.nonzero(borde); bx=bx+0.5; by=by+0.5
    M=np.c_[2*bx,2*by,np.ones(len(bx))]; cx,cy=np.linalg.lstsq(M,bx**2+by**2,rcond=None)[0][:2]
    angs=np.arange(0,360,0.5); rmax=float(np.hypot(xs.max()-xs.min(),ys.max()-ys.min()))+5
    I,O,ok=_rayos(al,cx,cy,angs,rmax)
    if ok.mean()<0.15: return None
    okc=ok.copy()
    for sh in range(1,7): okc&=np.roll(ok,sh)&np.roll(ok,-sh)   # fuera 3° junto a los cortes
    Oi=[o for o,k in zip(O,okc) if k]; Ii=[i for i,k in zip(I,okc) if k]
    if len(Oi)<20: return None
    eo=ajustar_elipse([(p[0],p[1]) for p in Oi])
    if not eo: return None
    rin=np.array([i[2] for i in Ii]); rout=np.array([o[2] for o in Oi])
    if np.median(rin)<0.25*np.median(rout):
        if ok.mean()>0.99 and eo[4]<tol: return dict(tipo='disco',cx=eo[0],cy=eo[1],rx=eo[2],ry=eo[3],rms=eo[4])
        return None
    ei=ajustar_elipse([(p[0],p[1]) for p in Ii])
    if not ei or max(eo[4],ei[4])>tol: return None
    c=((eo[0]+ei[0])/2,(eo[1]+ei[1])/2); g=dict(c=c,ro=(eo[2],eo[3]),ri=(ei[2],ei[3]),rms=max(eo[4],ei[4]),grosor=float(np.median(rout-rin)))
    if ok.mean()>0.995: g['tipo']='anillo'; return g
    # extremos: hueco angular más largo, medido en el radio medio con 0.1°
    fine=np.arange(0,360,0.1); rm=(np.mean(g['ro'])+np.mean(g['ri']))/2
    v=np.array([_bilin(al,np.array([c[0]+rm*math.cos(math.radians(t))]),np.array([c[1]+rm*math.sin(math.radians(t))]))[0]>0.5 for t in fine])
    k=int(np.argmax(v)); v=np.roll(v,-k); f=np.roll(fine,-k)
    gaps=[];i=0
    while i<len(v):
        if not v[i]:
            j=i
            while j<len(v) and not v[j]: j+=1
            gaps.append((j-i,i,j)); i=j
        else: i+=1
    if not gaps: g['tipo']='anillo'; return g
    _,i,j=max(gaps); g['tipo']='arco'; g['a_ini']=float(f[j%len(f)]); g['a_fin']=float(f[i-1]); return g

def path_geom(g):
    if g['tipo']=='disco': return f'<ellipse cx="{fmt(g["cx"])}" cy="{fmt(g["cy"])}" rx="{fmt(g["rx"])}" ry="{fmt(g["ry"])}"/>'
    c=g['c'];(ox,oy),(ix,iy)=g['ro'],g['ri']
    if g['tipo']=='anillo':
        d=(f"M{fmt(c[0]+ox)},{fmt(c[1])}A{fmt(ox)},{fmt(oy)} 0 1 1 {fmt(c[0]-ox)},{fmt(c[1])}A{fmt(ox)},{fmt(oy)} 0 1 1 {fmt(c[0]+ox)},{fmt(c[1])}Z"
           f"M{fmt(c[0]+ix)},{fmt(c[1])}A{fmt(ix)},{fmt(iy)} 0 1 0 {fmt(c[0]-ix)},{fmt(c[1])}A{fmt(ix)},{fmt(iy)} 0 1 0 {fmt(c[0]+ix)},{fmt(c[1])}Z")
    else:
        a1,a2=g['a_ini'],g['a_fin']; span=(a2-a1)%360; la=1 if span>180 else 0
        P=lambda p:f"{fmt(p[0])},{fmt(p[1])}"
        d=(f"M{P(elipse_pt(c,ox,oy,a1))}A{fmt(ox)},{fmt(oy)} 0 {la} 1 {P(elipse_pt(c,ox,oy,a2))}"
           f"L{P(elipse_pt(c,ix,iy,a2))}A{fmt(ix)},{fmt(iy)} 0 {la} 0 {P(elipse_pt(c,ix,iy,a1))}Z")
    return f'<path fill-rule="evenodd" d="{path_a_bezier(d)}"/>'

def arco_a_bezier(x1,y1,rx,ry,large,sweep,x2,y2,maxdeg=100):
    dx,dy=(x1-x2)/2,(y1-y2)/2; lam=(dx/rx)**2+(dy/ry)**2
    if lam>1: rx*=math.sqrt(lam); ry*=math.sqrt(lam)
    num=rx*rx*ry*ry-rx*rx*dy*dy-ry*ry*dx*dx; den=rx*rx*dy*dy+ry*ry*dx*dx
    co=math.sqrt(max(0,num/den))*(-1 if large==sweep else 1)
    cx,cy=co*rx*dy/ry+(x1+x2)/2,-co*ry*dx/rx+(y1+y2)/2
    t1=math.atan2((y1-cy)/ry,(x1-cx)/rx); dt=math.atan2((y2-cy)/ry,(x2-cx)/rx)-t1
    if sweep and dt<0: dt+=2*math.pi
    if not sweep and dt>0: dt-=2*math.pi
    n=max(1,math.ceil(abs(dt)/math.radians(maxdeg)-1e-6)); d=dt/n; k=4/3*math.tan(d/4); out=[]
    for i in range(n):
        a,b=t1+i*d,t1+(i+1)*d
        p1=(cx+rx*(math.cos(a)-k*math.sin(a)),cy+ry*(math.sin(a)+k*math.cos(a)))
        p2=(cx+rx*(math.cos(b)+k*math.sin(b)),cy+ry*(math.sin(b)-k*math.cos(b)))
        p3=(x2,y2) if i==n-1 else (cx+rx*math.cos(b),cy+ry*math.sin(b))
        out.append(f"C{fmt(p1[0])},{fmt(p1[1])} {fmt(p2[0])},{fmt(p2[1])} {fmt(p3[0])},{fmt(p3[1])}")
    return "".join(out)

def path_a_bezier(d):
    """Convierte comandos A (absolutos, con M/L/H/V/C/Z absolutos) en C. Deja el resto igual."""
    if 'A' not in d: return d
    t=re.findall(r'[MLHVCAZ]|-?[\d.]+(?:e-?\d+)?',d); i=0; x=y=0; sx=sy=0; out=[]; cmd=None
    while i<len(t):
        if t[i].isalpha(): cmd=t[i]; i+=1
        if cmd in 'ML': x,y=float(t[i]),float(t[i+1]); i+=2; out.append(f"{cmd}{fmt(x)},{fmt(y)}"); sx,sy=(x,y) if cmd=='M' else (sx,sy); cmd='L' if cmd=='M' else cmd
        elif cmd=='H': x=float(t[i]); i+=1; out.append(f"H{fmt(x)}")
        elif cmd=='V': y=float(t[i]); i+=1; out.append(f"V{fmt(y)}")
        elif cmd=='C': v=list(map(float,t[i:i+6])); i+=6; x,y=v[4],v[5]; out.append("C"+" ".join(f"{fmt(v[j])},{fmt(v[j+1])}" for j in (0,2,4)))
        elif cmd=='A': rx,ry,_,la,sw,x2,y2=map(float,t[i:i+7]); i+=7; out.append(arco_a_bezier(x,y,rx,ry,int(la),int(sw),x2,y2)); x,y=x2,y2
        elif cmd=='Z': out.append('Z'); x,y=sx,sy; cmd=None
    return "".join(out)

def cuadrantes(al,cx,cy,a0,a1):
    angs=np.arange(a0,a1,0.5); rmax=float(max(al.shape))
    I,O,ok=_rayos(al,cx,cy,angs,rmax)
    res={}
    for nm,P in (('exterior',O),('interior',I)):
        P=np.array([(p[0],p[1]) for p in P if p]); x,y=P[:,0],P[:,1]
        r0=float(np.median(np.hypot(x-cx,y-cy)))
        # params: puntos extremos arriba(xt,yt) derecha(xr,yr) abajo(xb,yb) izquierda(xl,yl)
        p=np.array([cx,cy-r0,cx+r0,cy,cx,cy+r0,cx-r0,cy],float)
        def err(p):
            xt,yt,xr,yr,xb,yb,xl,yl=p; e=np.zeros(len(x))
            Q=[((xt,yr),xr-xt,yr-yt,(x>=xt)&(y<=yr)),((xb,yr),xr-xb,yb-yr,(x>=xb)&(y>yr)),
               ((xb,yl),xb-xl,yb-yl,(x<xb)&(y>yl)),((xt,yl),xt-xl,yl-yt,(x<xt)&(y<=yl))]
            for (qx,qy),rx,ry,m in Q:
                if not m.any(): continue
                if rx<=0 or ry<=0: return 1e12
                e[m]=(np.sqrt(((x[m]-qx)/rx)**2+((y[m]-qy)/ry)**2)-1)*(rx+ry)/2
            return float((e**2).sum())
        st=np.ones(8); e=err(p); it=0
        while st.max()>0.005 and it<4000:
            it+=1
            mej=False
            for i in range(8):
                for sg in (1,-1):
                    q=p.copy(); q[i]+=sg*st[i]; eq=err(q)
                    if eq<e: p,e,mej=q,eq,True
            if not mej: st/=2
        res[nm]=dict(zip(['xt','yt','xr','yr','xb','yb','xl','yl'],[round(float(v),2) for v in p])); res[nm]['rms']=round(math.sqrt(e/len(x)),3)
    return res

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('modo'); ap.add_argument('dir'); ap.add_argument('id',type=int)
    ap.add_argument('--color'); ap.add_argument('--centro'); ap.add_argument('--ang',default='0,360'); a=ap.parse_args()
    js=json.load(open(os.path.join(a.dir,'analisis.json'))); lab=np.load(os.path.join(a.dir,'lab.npy'))
    from comun import cargar
    al=cargar(js['img'])[...,3]*(lab==a.id)
    if a.modo=='auto':
        g=ajustar_anillo(al)
        if not g: print('sin forma geométrica simple (usa cuadrantes o potrace)'); sys.exit()
        info={k:(round(v,2) if isinstance(v,float) else v) for k,v in g.items() if k not in('c','ro','ri')}
        print(json.dumps(info)); s=path_geom(g)
        col=a.color or next(c['color'] for c in js['componentes'] if c['id']==a.id)
        print(s.replace('<path ',f'<path fill="{col}" ').replace('<ellipse ',f'<ellipse fill="{col}" '))
    else:
        cx,cy=map(float,a.centro.split(',')); a0,a1=map(float,a.ang.split(','))
        print(json.dumps(cuadrantes(al,cx,cy,a0,a1),indent=0))
