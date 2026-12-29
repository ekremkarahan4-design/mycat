"""Karakter kartlarından (kartlar/*.json) iskeletli 3D model üretir.
Çalıştır:  pip install bpy scikit-image && python3 uret.py
Çıktı: ../karakterler.js (oyun), blend/*.blend, onizleme/*.png"""
import json,glob,os,sys,base64,struct,math
import numpy as np
from skimage.measure import marching_cubes
import bpy,bmesh
from mathutils.bvhtree import BVHTree
from mathutils import Vector
H=os.path.dirname(os.path.abspath(__file__));rng=np.random.default_rng(7)
def hexc(h):h=h.lstrip('#');return np.array([int(h[i:i+2],16)/255 for i in (0,2,4)])
A=lambda *v:np.array(v,float)
# ---- mesafe fonksiyonları
def cap(a,b,ra,rb,sc=None):
    a,b=A(*a),A(*b)
    def f(p):
        d=b-a;q=p-a
        t=np.clip((q@d)/(d@d),0,1);v=q-t[:,None]*d
        if sc is not None:v=v/np.array(sc)
        n=np.linalg.norm(v,axis=1)-(ra+(rb-ra)*t)
        return n*(min(sc) if sc is not None else 1)
    return f,np.minimum(a,b)-max(ra,rb)*1.6-.1,np.maximum(a,b)+max(ra,rb)*1.6+.1
def ell(c,r,rx=0):
    c,r=A(*c),A(*r);ca,sa=math.cos(rx),math.sin(rx)
    def f(p):
        q=p-c
        if rx:q=np.stack([q[:,0],q[:,1]*ca+q[:,2]*sa,-q[:,1]*sa+q[:,2]*ca],1)
        k0=np.linalg.norm(q/r,axis=1);k1=np.linalg.norm(q/(r*r),axis=1)+1e-9
        return k0*(k0-1)/k1
    m=r.max();return f,c-m-.1,c+m+.1
class Shape:
    def __init__(s):s.p=[]
    def add(s,prim,bone,reg='renk',k=.07,sub=False):s.p.append((*prim,bone,reg,k,sub));return s
    def sdf(s,P):
        d=np.full(len(P),9.)
        for f,lo,hi,b,r,k,sub in s.p:
            m=((P>lo-.25)&(P<hi+.25)).all(1)
            if not m.any():continue
            e=f(P[m]);o=d[m]
            if sub:
                h=np.clip(.5-.5*(o+e)/k,0,1);d[m]=o*(1-h)-e*h+k*h*(1-h)
            else:
                h=np.clip(.5+.5*(o-e)/k,0,1);d[m]=o*(1-h)+e*h-k*h*(1-h)
        return d
    def bounds(s):
        a=[q for q in s.p if not q[6]];return np.min([q[1] for q in a],0),np.max([q[2] for q in a],0)
def mesh(shape,res,tris,disp=None,smooth=2):
    lo,hi=shape.bounds();n=np.ceil((hi-lo)/res).astype(int)+1
    g=np.stack(np.meshgrid(*[lo[i]+np.arange(n[i])*res for i in range(3)],indexing='ij'),-1).reshape(-1,3)
    d=np.concatenate([shape.sdf(c) for c in np.array_split(g,max(1,len(g)//400000))])
    if disp is not None:d=d+disp(g)
    v,f,_,_=marching_cubes(d.reshape(n),0,spacing=(res,)*3);v=v+lo
    me=bpy.data.meshes.new('m');me.from_pydata(v.tolist(),[],f[:,::-1].tolist());ob=bpy.data.objects.new('m',me);bpy.context.collection.objects.link(ob)
    if smooth:m=ob.modifiers.new('s','SMOOTH');m.iterations=smooth;m.factor=.5
    if len(f)>tris:m=ob.modifiers.new('d','DECIMATE');m.ratio=tris/len(f)
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m2=ev.to_mesh();m2.calc_loop_triangles()
    V=np.array([x.co[:] for x in m2.vertices]);F=np.array([t.vertices[:] for t in m2.loop_triangles]);bpy.data.objects.remove(ob)
    # dışa bakan yön
    fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])
    if (np.einsum('ij,ij->i',V[F[:,0]],fn)).sum()<0:F=F[:,::-1];fn=-fn
    N=np.zeros_like(V)
    for i in range(3):np.add.at(N,F[:,i],fn)
    N/=np.linalg.norm(N,axis=1)[:,None]+1e-9
    return V,F,N
def weights(shape,V,bones,soft=.05):
    D=np.full((len(V),len(bones)),9.)
    for f,lo,hi,b,r,k,sub in shape.p:
        if sub:continue
        j=bones.index(b);D[:,j]=np.minimum(D[:,j],f(V))
    W=np.exp(-(D-D.min(1)[:,None])/soft);return W
def pack(W):
    W=np.nan_to_num(W,nan=0.,posinf=0.);W[W.sum(1)<1e-6,0]=1;
    ix=np.argsort(-W,1)[:,:4]
    if ix.shape[1]<4:ix=np.pad(ix,((0,0),(0,4-ix.shape[1])))
    w=np.take_along_axis(W,ix,1);w[w<.02]=0;w/=w.sum(1)[:,None];wi=np.round(w*255).astype(int);wi[:,0]+=255-wi.sum(1);return ix.astype(np.uint8),wi.astype(np.uint8)
def ao(V,F,N,ground=True,dist=.9,rays=40):
    vs=V.tolist();fs=F.tolist()
    if ground:
        k=len(vs);vs+=[[-4,0,-4],[4,0,-4],[4,0,4],[-4,0,4]];fs+=[[k,k+1,k+2],[k,k+2,k+3]]
    t=BVHTree.FromPolygons(vs,fs);out=np.ones(len(V));R=rng.normal(size=(rays,3));R/=np.linalg.norm(R,axis=1)[:,None]
    for i in range(len(V)):
        o=Vector(V[i]+N[i]*.012);h=0;c=0
        for r in R:
            if r@N[i]<0:r=-r
            x=t.ray_cast(o,Vector(r),dist)
            w=r@N[i];c+=w
            if x[0] is not None:h+=w*(1-x[3]/dist)
        out[i]=1-h/max(c,1e-6)
    return out
def noise(P,s,seed=0):
    r=np.random.default_rng(seed);t=np.zeros(len(P))
    for i in range(7):
        k=r.normal(size=3);k/=np.linalg.norm(k);t+=np.sin(P@k*s*(1+.35*i)+r.uniform(0,6))
    return t/7
def region(shape,V,cols,soft=.03):
    regs=sorted({q[4] for q in shape.p if not q[6]});D=np.full((len(V),len(regs)),9.)
    for f,lo,hi,b,r,k,sub in shape.p:
        if not sub:j=regs.index(r);D[:,j]=np.minimum(D[:,j],f(V))
    W=np.exp(-(D-D.min(1)[:,None])/soft);W/=W.sum(1)[:,None];return W@np.array([cols[r] for r in regs])
def ball(c,r,cols,front=(0,0,1),n=14,pu=.24):
    """göz küresi: göz bebeği, iris, ak"""
    V=[];F=[];C=[];fr=A(*front);fr/=np.linalg.norm(fr);u=np.cross([0,1,0],fr);u/=np.linalg.norm(u);w=np.cross(fr,u)
    rings=[0,pu,pu+.02,.55 if pu<.5 else pu+.06,.6 if pu<.5 else .74,.66 if pu<.5 else .80,1.0,1.4,2.0,2.7,math.pi];ie=.6 if pu<.5 else .74
    for i,t in enumerate(rings):
        for j in range(n):
            a=j/n*2*math.pi;d=fr*math.cos(t)+(u*math.cos(a)+w*math.sin(a))*math.sin(t);V.append(A(*c)+d*r)
            C.append(cols[0] if t<=pu else cols[1]*(.72 if t>pu+.2 else 1.12) if t<=ie else cols[2])
    for i in range(len(rings)-1):
        for j in range(n):
            a,b=i*n+j,i*n+(j+1)%n;F+=[[a,a+n,b+n],[a,b+n,b]]
    V=np.array(V);N=(V-A(*c))/r;return V,np.array(F),N,np.array(C)
def slit(c,r,iris,front):
    return ball(c,r,[A(.02,.02,.02),iris,iris*.45],front,18,.42)
# ---- dört ayaklı
def quad(c):
    b=c['bas'];L=c['bacak'];g=c['govde'];s=c['burun'];R=c.get('kulak');s_=Shape();dy=(L-1)*.62;K=c['kuyruk'];rab=c['desen']=='tavsan';pan=c['desen']=='panda';lio=c['desen']=='aslan'
    Y=lambda y:y*L if y<.62 else y+dy
    bones=['kok','bas','on_sol','on_sol2','arka_sol','arka_sol2','arka_sag','arka_sag2','on_sag','on_sag2','kuyruk1','kuyruk2','kuyruk3']
    bx=.92+dy
    s_.add(ell((0,bx+.01,.36),(.335*g,.40*g,.46)),'kok');s_.add(ell((0,bx-.02,-.06),(.32*g,.35*g,.55)),'kok',k=.14)
    s_.add(ell((0,bx+(.02 if not rab else -.02),-.5),(.33*g*(1.12 if rab else 1),.38*g*(1.12 if rab else 1),.40)),'kok',k=.12)
    hc=A(0,1.52+dy+(.02 if lio else 0),.86+(.06 if pan else 0))
    if rab:hc=A(0,1.42+dy,.78)
    s_.add(cap((0,bx+.12,.48),hc-A(0,.06,.12),.27*g,.245*b),'bas',k=.12)
    h=lambda x,y,z:hc+A(x,y,z)*b
    s_.add(ell(hc,A(.355,.325,.35)*b),'bas',k=.09)
    s_.add(ell(h(0,.12,-.02),A(.30,.23,.28)*b),'bas',k=.08)
    mz=.30+.10*(s-1);ml=.10*s
    for x in(-1,1):
        s_.add(ell(h(.17*x,-.10,.17),A(.17,.15,.16)*b),'bas','karin' if c['desen'] in('tilki','tavsan','tekir') else 'renk',k=.07)
        s_.add(ell(h(.068*x,-.125,mz+.02),A(.095+.012*(s-1),.078,.10+.05*(s-1))*b),'bas','karin',k=.035)
    s_.add(cap(h(0,.02,.22),h(0,-.045,mz+.05+.06*(s-1)),.12*b,.062*b),'bas',k=.05)
    s_.add(ell(h(0,-.19,mz-.03),A(.085,.055,.09)*b),'bas','karin',k=.03)
    s_.add(ell(h(0,-.055,mz+.105+.075*(s-1)),A(.046,.034,.03)*b*(1.25 if s>1.3 or pan else 1)),'bas','burun',k=.012)
    for x in(-1,1): # göz çukuru + kaş çıkıntısı
        s_.add(ell(h(.150*x,.056,.305),A(.080,.078,.06)*b),'bas',k=.045,sub=True)
        s_.add(ell(h(.15*x,.158+(.02 if rab else 0),.235-(.03 if rab else 0)),A(.075,.028,.05)*b),'bas',k=.05)
    e=c['kulak_boy']
    for x in(-1,1):
        if R=='sivri':
            for t in np.linspace(0,1,4)[:-1]:pass
            s_.add(cap(h(.20*x,.22,-.02),h(.275*x,.22+.30*e,-.03),.145*b,.018*b,(1,1,.42)),'bas','kulak',k=.05)
            s_.add(cap(h(.205*x,.25,.075),h(.27*x,.22+.25*e,.05),.085*b,.008*b,(1,1,.5)),'bas','renk',k=.03,sub=True)
        elif R=='sarkik':
            s_.add(cap(h(.24*x,.20,-.02),h(.38*x,-.16,.03),.10*b,.115*b,(.5,1,1)),'bas','kulak',k=.05)
        elif R=='yuvarlak':
            s_.add(ell(h(.27*x,.29,-.04),A(.125,.135,.065)*b),'bas','kulak',k=.04);s_.add(ell(h(.27*x,.29,.04),A(.075,.08,.05)*b),'bas',k=.03,sub=True)
        else:
            s_.add(cap(h(.12*x,.24,-.08),h(.23*x,.84,-.24),.115*b,.075*b,(1,1,.5)),'bas','kulak',k=.05);s_.add(cap(h(.13*x,.34,-.01),h(.225*x,.78,-.155),.070*b,.045*b,(1,1,.6)),'bas',k=.02,sub=True)
    if lio:
        s_.add(ell(hc-A(0,.02,.17),(.56,.58,.30)),'bas','yele',k=.05);s_.add(ell((0,1.12+dy,.60),(.40,.42,.36)),'kok','yele',k=.10)
    q=1.28 if pan else 1.12 if lio else 1
    for x,n in((-1,'sol'),(1,'sag')):
        ox=.19*g*x
        s_.add(cap((ox,bx-.02,.42),(ox*1.05,Y(.50),.36),.155*q,.105*q),'on_'+n,'bacak',k=.10);s_.add(cap((ox*1.05,Y(.50),.36),(ox*1.05,Y(.15),.42),.10*q,.072*q),'on_'+n+'2','bacak',k=.05)
        s_.add(ell((ox*1.05,.068*q,.475),(.098*q,.068*q,.135*q)),'on_'+n+'2','pati',k=.05)
        for t in(-.045,.045):s_.add(ell((ox*1.05+t*q,.05,.575*1+(q-1)*.1),(.035*q,.04*q,.04*q)),'on_'+n+'2','pati',k=.02)
        hz=-.5;s_.add(cap((ox*1.02,bx-.04,hz),(ox*1.18,Y(.52),hz+.15),.225*q*(1.15 if rab else 1),.135*q),'arka_'+n,'bacak',k=.10)
        s_.add(cap((ox*1.18,Y(.52),hz+.15),(ox*1.18,Y(.27),hz-.16),.115*q,.07*q),'arka_'+n+'2','bacak',k=.06);s_.add(cap((ox*1.18,Y(.27),hz-.16),(ox*1.18,.09,hz-.06),.068*q,.066*q),'arka_'+n+'2','bacak',k=.04)
        s_.add(ell((ox*1.18,.066*q,hz+.0),(.10*q,.066*q,.15*q*(1.5 if rab else 1))),'arka_'+n+'2','pati',k=.05)
    tb=A(0,bx+.17,-.80)
    if K in('kedi','aslan'):
        P=[tb,tb+A(0,.02,-.22),tb+A(0,.14,-.42),tb+A(0,.40,-.52),tb+A(0,.66,-.44)] if K=='kedi' else [tb,tb+A(0,-.08,-.18),tb+A(0,-.30,-.30),tb+A(0,-.46,-.44),tb+A(0,-.40,-.66)]
        r=[.10,.085,.08,.078,.05] if K=='kedi' else [.08,.055,.045,.04,.04]
        for i in range(4):s_.add(cap(P[i],P[i+1],r[i],r[i+1]),'kuyruk%d'%(min(3,i+1)),'kuyruk',k=.05)
        if K=='aslan':s_.add(ell(P[4],(.085,.085,.15),.5),'kuyruk3','yele',k=.03)
    elif K=='tilki':
        P=[tb,tb+A(0,-.06,-.26),tb+A(0,-.12,-.58),tb+A(0,-.02,-.95),tb+A(0,.10,-1.18)]
        for i,(a_,b_) in enumerate([(.10,.16),(.16,.205),(.205,.17),(.17,.03)]):s_.add(cap(P[i],P[i+1],a_,b_),'kuyruk%d'%min(3,i+1),'uc' if i==3 else 'renk',k=.06)
    else:
        P=[tb+A(0,-.05,-.04)]*3;s_.add(ell(tb+A(0,-.06,-.05),(.12,.12,.11) if K=='ponpon' else (.10,.10,.08)),'kuyruk1','karin',k=.03)
    piv={'kok':(0,bx,0),'bas':(0,bx+.22,.55),'on_sol':(-.19*g,bx-.02,.42),'on_sol2':(-.2*g,Y(.5),.36),'on_sag':(.19*g,bx-.02,.42),'on_sag2':(.2*g,Y(.5),.36),'arka_sol':(-.19*g,bx-.04,-.5),'arka_sol2':(-.22*g,Y(.52),-.35),'arka_sag':(.19*g,bx-.04,-.5),'arka_sag2':(.22*g,Y(.52),-.35),'kuyruk1':tuple(P[0]),'kuyruk2':tuple(P[1]),'kuyruk3':tuple(P[2])}
    par={'kok':None,'on_sol2':'on_sol','on_sag2':'on_sag','arka_sol2':'arka_sol','arka_sag2':'arka_sag','kuyruk2':'kuyruk1','kuyruk3':'kuyruk2'}
    c1,c2,cb=hexc(c['renk']),hexc(c['renk2']),hexc(c['karin']);bc=hexc(c['burun_renk']);d=c['desen']
    cols=dict(renk=c1,karin=cb,burun=bc,kulak=c1,bacak=c1,pati=c1,kuyruk=c1,yele=c2,uc=cb)
    if d=='van':cols.update(kuyruk=c2)
    if d=='panda':cols.update(bacak=c2,pati=c2,kulak=c2)
    if d=='tilki':cols.update(pati=c2,kulak=c1)
    if d=='tekir':cols.update(pati=c1*.5+cb*.5)
    V,F,N=mesh(s_,.021,7200,(lambda p:noise(p,26,3)*.012*(np.linalg.norm(p-(hc-A(0,.1,.2)),axis=1)<.8)) if lio else None,smooth=1)
    C=region(s_,V,cols,.018);z=V[:,2];y=V[:,1];x=np.abs(V[:,0]);q_=(V-hc)/b
    mix=lambda C,m,col:C*(1-m[:,None])+col*m[:,None];st=lambda a,b_,t:np.clip((t-a)/(b_-a),0,1)
    under=st(-.35,-.85,N[:,1])*(y<bx+.05)*(y>.45)
    if d!='panda':C=mix(C,under*.85,cb)
    headm=(np.linalg.norm(V-hc,axis=1)<.62*b)
    if d=='tekir':
        w=np.sin(z*21+np.sin(y*7)*1.1+noise(V,8,1)*2.2);m=st(.25,.75,w)*(y>.5)*(~headm)*(1-under);C=mix(C,m*.8,c2)
        w=np.sin(y*30+noise(V,7,2)*2);m=st(.3,.8,w)*((y<=.62)&(y>.14)&(z>-1));C=mix(C,m*.6,c2)
        m=st(.2,.7,np.sin(V[:,0]*42))*(q_[:,1]>.12)*(q_[:,2]>-.1)*headm*(np.abs(q_[:,0])<.18);C=mix(C,m*.75,c2)
        m=st(.2,.7,np.sin(q_[:,1]*38+x*12))*(np.abs(q_[:,0])>.24)*headm*(q_[:,1]<.1);C=mix(C,m*.6,c2)
        m=st(.1,.6,np.sin(z*19+y*14))*(z<-.95);C=mix(C,m*.8,c2)
    if d=='van':
        m=headm*st(.06,.16,q_[:,1]+noise(V,9,4)*.05)*st(.03,.08,np.abs(q_[:,0]));C=mix(C,m,c2);m=st(.2,.7,np.sin(z*17+y*13))*(z<-1.);C=mix(C,m*.35,c2*.7)
    if d=='tilki':
        m=st(.34,.26,y)*(z>-1.0)*(y<.4);C=mix(C,m,c2);m=headm*st(-.02,-.09,q_[:,1])*(q_[:,2]>-.05);C=mix(C,m,cb);m=st(.42,.5,q_[:,1])*headm*(q_[:,2]<.0);C=mix(C,m,c2);m=((z>.5)&(z<.95)&(y<bx+.25)&(N[:,2]>.2)&~headm);C=mix(C,m*1.,cb)
    if d=='panda':
        for sx in(-1,1):m=st(1.15,.85,np.linalg.norm((q_-A(.155*sx,.02,.30))/A(.105,.135,.2),axis=1));C=mix(C,m,c2)
        m=st(.13,.22,z)*st(.72,.6,z)*(~headm);C=mix(C,m,c2)
    if d=='aslan':m=st(.0,.12,-q_[:,2])*0
    if d in('tavsan',):m=st(-.2,.8,noise(V,30,5))*.35;C=mix(C,m,c2);m=((np.abs(q_[:,0])>.05)&(q_[:,1]>.62));C=mix(C,m*.6,c2)
    if d=='duz':C=C*(1+noise(V,5,1)[:,None]*.08)
    # kulak içi, ağız çizgisi
    ear=headm&(q_[:,1]>.24)&(N[:,2]>.25)&(np.abs(q_[:,0])>.12)&(q_[:,2]<.12) if R not in('uzun','sarkik') else np.zeros(len(V),bool) if R=='sarkik' else (q_[:,1]>.30)&(q_[:,1]<.86)&(N[:,2]>.55)&(np.abs(q_[:,0])>.04)
    if d!='panda' :C=mix(C,ear*.6,A(.80,.58,.53) if d not in('duz',) else A(.25,.2,.2))
    m=st(.022,.006,np.abs(q_[:,1]+.165))*(q_[:,2]>mz-.03)*(np.abs(q_[:,0])<.13);C=mix(C,m*.75,A(.2,.12,.1));m=st(.014,.004,np.abs(q_[:,0]))*(q_[:,1]<-.08)*(q_[:,1]>-.165)*(q_[:,2]>mz);C=mix(C,m*.7,A(.25,.15,.13))
    # tüy boyu: burun/pati/kulak kısa, yele uzun
    fur=np.ones(len(V))*.8;fur[headm]=.42;face=headm&(q_[:,2]>.12);fur[face]=.2;fur[np.linalg.norm(q_-A(0,-.055,mz+.1+.075*(s-1)),axis=1)<.06]=0;fur[(y<.14)&(z>-.95)]=.25;fur[(y<.55)&(y>=.14)&(z>-.95)]=.45;fur[ear]=.1
    for x in(-1,1):fur[np.linalg.norm((q_-A((.145 if not rab else .185)*x,.06,.27))*A(1,.9,.8),axis=1)<.115]=.05
    if lio:
        near=region(s_,V,{**{k:A(0,0,0) for k in cols},'yele':A(1,1,1)},.02)[:,0];fur=np.maximum(fur*(1-near),near)*1.0;fur=np.where(near>.5,1.0,fur*.35)
    if K=='kedi':fur[z<-.98]=.95
    if R=='uzun':fur[q_[:,1]>.33]=.2
    W=weights(s_,V,bones);a_=ao(V,F,N);C=np.clip(C*(.45+.55*a_[:,None]),0,1)
    parts=[('govde',V,F,N,C,fur,W)]
    er=.086*b*(1.0 if not pan else .72)*(1.05 if rab else 1);ir=hexc(c['goz']);
    for sx in(-1,1):
        fr=A(.26*sx if not rab else .6*sx,.03,1);ec=h(.145*sx if not rab else .185*sx,.045,.243 if not rab else .228);ev,ef,en,ecol=slit(ec,er,ir,fr);w=np.zeros((len(ev),len(bones)));w[:,1]=1;parts.append(('goz',ev,ef,en,ecol,np.zeros(len(ev)),w))
    # bıyık
    if d not in('panda',):
        wv=[];wf=[]
        for sx in(-1,1):
            for i,an in enumerate((-.12,.02,.16)):
                p0=h(.10*sx,-.115+an*.12,mz+.04);p1=h(.44*sx,-.10+an*1.0,mz-.06);k=len(wv);wv+=[p0+A(0,.005,0),p0-A(0,.005,0),(p0+p1)/2+A(0,.020,.02),(p0+p1)/2+A(0,.013,.02),p1];wf+=[[k,k+1,k+2],[k+1,k+3,k+2],[k+2,k+3,k+4],[k,k+2,k+1],[k+1,k+2,k+3],[k+2,k+4,k+3]]
        wv=np.array(wv);w=np.zeros((len(wv),len(bones)));w[:,1]=1;parts.append(('biyik',wv,np.array(wf),np.tile(A(0,1,0),(len(wv),1)),np.tile(A(.93,.92,.9) if d not in('duz',) else A(.5,.5,.5),(len(wv),1)),np.zeros(len(wv)),w))
    return bones,piv,par,parts,dict(bas=hc.tolist(),basr=.355*b,goz=[.145*b,hc[1]+.035*b,hc[2]+.30*b],sirt=bx+.36*g,gen=.33*g,boyun=[0,bx+.26,.60],boyr=.285*max(g*.95,b),tuy=c['tuy']*(3.2 if lio else 1))
def penguin(c):
    s=Shape();bones=['kok','bas','ayak_sol','kanat_sol','ayak_sag','kanat_sag'];bones=['kok','bas','ayak_sol','kanat_sag','kanat_sol','ayak_sag']
    s.add(ell((0,.80,0),(.43,.62,.40)),'kok');s.add(ell((0,1.18,.02),(.33,.42,.31)),'kok',k=.15);hc=A(0,1.78,.05)
    s.add(cap((0,1.3,.02),(0,1.72,.04),.27,.21),'bas',k=.12);s.add(ell(hc,(.245,.235,.265)),'bas',k=.08);s.add(cap(hc+A(0,-.02,.2),hc+A(0,-.075,.52),.075,.018,(1,.7,1)),'bas','gaga',k=.04)
    s.add(cap((0,.30,-.32),(0,.10,-.52),.12,.04),'kok',k=.08)
    for x,n in((-1,'sol'),(1,'sag')):
        s.add(cap((.36*x,1.28,0),(.56*x,.62,.02),.11,.05,(.45,1,1)),'kanat_'+n,k=.04);s.add(ell((.18*x,.06,.14),(.13,.06,.23)),'ayak_'+n,'ayak',k=.03);s.add(cap((.18*x,.1,.0),(.18*x,.3,0),.09,.14),'ayak_'+n,'ayak',k=.05)
        for t in(-.07,0,.07):s.add(ell((.18*x+t,.045,.34),(.035,.04,.07)),'ayak_'+n,'ayak',k=.02)
        s.add(ell(hc+A(.13*x,.05,.19),(.05,.045,.04)),'bas',k=.03,sub=True)
    c1,c2,cb=hexc(c['renk']),hexc(c['renk2']),hexc(c['karin']);cols=dict(renk=c1,gaga=A(.16,.14,.14),ayak=A(.17,.16,.17));V,F,N=mesh(s,.02,6500,smooth=2);C=region(s,V,cols,.015);st=lambda a,b_,t:np.clip((t-a)/(b_-a),0,1);mix=lambda C,m,col:C*(1-m[:,None])+col*m[:,None]
    bel=st(-.02,.10,V[:,2]-.02-np.abs(V[:,0])*.55)*(V[:,1]<1.52)*(V[:,1]>.16)*(np.abs(V[:,0])<.36);C=mix(C,bel,cb);m=st(1.25,1.5,V[:,1])*bel;C=mix(C,m*.8,c2)
    m=st(1.,.7,np.linalg.norm((np.abs(V)*A(1,0,0)+V*A(0,1,1)-A(.21,1.70,-.0))/A(.10,.16,.10),axis=1));C=mix(C,m,c2);m=((V[:,2]>.30)&(V[:,1]<1.75)&(V[:,1]>1.6)&(np.abs(V[:,0])<.07)&(N[:,1]<-.2));C=mix(C,m*.8,A(.85,.45,.25))
    fur=np.where((V[:,1]<.14)|(V[:,2]>.27)&(V[:,1]>1.55),0,.6);W=weights(s,V,bones,.04);C=np.clip(C*(.45+.55*ao(V,F,N)[:,None]),0,1);parts=[('govde',V,F,N,C,fur,W)]
    for x in(-1,1):
        v,f,n,k=ball(hc+A(.125*x,.045,.165),.042,[A(.02,.02,.02),hexc(c['goz']),A(.1,.08,.07)],(.55*x,0,1));w=np.zeros((len(v),6));w[:,1]=1;parts.append(('goz',v,f,n,k,np.zeros(len(v)),w))
    piv=dict(kok=(0,.8,0),bas=(0,1.45,.02),ayak_sol=(-.18,.3,0),ayak_sag=(.18,.3,0),kanat_sol=(-.35,1.28,0),kanat_sag=(.35,1.28,0))
    return bones,piv,{'kok':None},parts,dict(bas=hc.tolist(),basr=.245,goz=[.125,hc[1]+.045,hc[2]+.21],sirt=1.35,gen=.36,boyun=[0,1.46,.03],boyr=.26,tuy=c['tuy'],dik=True)
# ---- insan (parça parça: ten, giysiler, saçlar)
def human(c):
    Hh=c['boy'];hh=c['bas_oran']*Hh;kid=c['id']=='insan_cocuk';hy=c['kalca']*Hh;sy=c['omuz']*Hh;sw=c['omuz_gen']*Hh;u=Hh/2.36
    bones=['kok','bas','bacak_sol','diz_sol','bacak_sag','diz_sag','kol_sol','dirsek_sol','kol_sag','dirsek_sag'];lx=.105*u*(1.0 if not kid else .95);hc=A(0,Hh-hh*.5,.01);r=hh*.5
    kn=hy*.52;an=.10*u;el=sy-(sy-hy)*.98*.62;wr=el-(sy-hy)*.62;ax=sw+.055*u
    h=lambda x,y,z:hc+A(x,y,z)*r
    parts=[]
    def emit(name,s,res,tris,colf,disp=None,soft=.05,sm=1):
        tris=int(tris*(.75 if kid else .85 if name=='bas' else .5))
        V,F,N=mesh(s,res,tris,disp,sm);C=np.broadcast_to(colf(V,N) if callable(colf) else colf,V.shape).copy();parts.append([name,V,F,N,C,np.zeros(len(V)),weights(s,V,bones,soft)])
    W1=A(1,1,1)
    # baş
    s=Shape();s.add(ell(h(0,.10,-.08),A(.76,.86,.90)*r),'bas');s.add(ell(h(0,-.38,.14),A(.58,.58,.62)*r),'bas',k=.25*r);s.add(ell(h(0,-.80,.40),A(.22,.17,.20)*r),'bas',k=.2*r)
    s.add(cap(h(0,.02,.74),h(0,-.27,.92),.07*r,.115*r),'bas',k=.12*r)
    for x in(-1,1):
        s.add(ell(h(.10*x,-.29,.82),A(.075,.065,.09)*r),'bas',k=.05*r);s.add(ell(h(.36*x,-.30,.56),A(.24,.22,.22)*r),'bas',k=.18*r);s.add(ell(h(.31*x,.02,.80),A(.19,.12,.16)*r),'bas',k=.09*r,sub=True);s.add(ell(h(.30*x,.19,.70),A(.24,.06,.13)*r),'bas',k=.10*r)
        s.add(ell(h(.78*x,-.10,-.04),A(.07,.21,.14)*r,-.2),'bas',k=.05*r)
        s.add(ell(h(.31*x,.105 if not kid else .125,.745),A(.180,.062 if not kid else .052,.115)*r),'bas',k=.02*r);s.add(ell(h(.31*x,-.105,.745),A(.155,.032,.085)*r),'bas',k=.03*r)
    s.add(ell(h(0,-.525,.76),A(.17,.036,.09)*r),'bas','dudak',k=.03*r);s.add(ell(h(0,-.60,.745),A(.145,.048,.09)*r),'bas','dudak',k=.03*r)
    s.add(cap((0,sy-.02*u,-.02*u),h(0,-.55,-.10),.082*u*(1.1 if not kid else 1.0),.40*r),'bas',k=.05*u)
    def hcol(V,N):
        q=(V-hc)/r;C=region(s,V,dict(renk=W1,dudak=A(.90,.71,.69)),.02*r);st=lambda a,b_,t:np.clip((t-a)/(b_-a),0,1)
        for x in(-1,1):m=st(1,.2,np.linalg.norm((q-A(.44*x,-.30,.68))/A(.26,.2,.3),axis=1));C=C*(1-m[:,None]*A(.0,.09,.08))
        m=st(.03,.008,np.abs(q[:,1]+.562))*(np.abs(q[:,0])<.21)*(q[:,2]>.6);C*=1-m[:,None]*.45;return C
    emit('bas',s,r*.055,5200,hcol,sm=1)
    for x in(-1,1):
        v,f,n,k=ball(h(.31*x,-.010,.655 if not kid else .652),(.152 if not kid else .176)*r,[A(.02,.015,.01),A(.36,.21,.11),A(.93,.92,.90)],(.03*x,0,1),16);w=np.zeros((len(v),10));w[:,1]=1;parts.append(['goz',v,f,n,k,np.zeros(len(v)),w])
    s=Shape()
    for x in(-1,1):s.add(cap(h(.17*x,.235,.835),h(.34*x,.295,.79),.020*r,.026*r),'bas',k=.02);s.add(cap(h(.34*x,.295,.79),h(.50*x,.235,.67),.026*r,.010*r),'bas',k=.01)
    emit('kas',s,r*.022,500,W1,sm=0)
    # eller+ön kol, bacak teni
    s=Shape()
    for x,n in((-1,'sol'),(1,'sag')):
        X=ax*x;s.add(cap((X*.98,sy-.095*u,-.01),(X*1.14,el,-.02*u),.050*u,.040*u),'kol_'+n);s.add(cap((X*1.14,el,-.02*u),(X*1.18,wr,.035*u),.040*u,.029*u),'dirsek_'+n,k=.03);s.add(ell((X*1.19,wr-.06*u,.045*u),A(.022,.055,.042)*u),'dirsek_'+n,k=.02)
        for i in range(4):s.add(cap((X*1.19,wr-.09*u,.045*u+(i-1.5)*.021*u),(X*1.165,wr-.165*u+abs(i-1.4)*.01*u,.055*u+(i-1.5)*.023*u),.013*u,.010*u),'dirsek_'+n,k=.006)
        s.add(cap((X*1.17,wr-.04*u,.08*u),(X*1.14,wr-.105*u,.115*u),.014*u,.011*u),'dirsek_'+n,k=.01)
    emit('kol',s,.0125*u,3000,W1,sm=0)
    s=Shape()
    for x,n in((-1,'sol'),(1,'sag')):
        s.add(cap((lx*x,hy,0),(lx*x*1.02,kn,.015*u),.098*u,.062*u),'bacak_'+n);s.add(cap((lx*x*1.02,kn,.015*u),(lx*x*1.02,an,-.02*u),.060*u,.036*u),'diz_'+n,k=.04);s.add(ell((lx*x*1.03,kn*.68,-.03*u),A(.05,.12,.055)*u),'diz_'+n,k=.05)
    emit('bacak',s,.016*u,1300,W1)
    # ayakkabı
    s=Shape()
    for x,n in((-1,'sol'),(1,'sag')):
        X=lx*x*1.04;s.add(ell((X,.055*u,.05*u),A(.058,.055,.145)*u),'diz_'+n);s.add(cap((X,.05*u,-.03*u),(X,.125*u,-.025*u),.058*u,.052*u),'diz_'+n,k=.03*u);s.add(ell((X,.018*u,.045*u),A(.064,.020,.155)*u),'diz_'+n,'taban',k=.006*u)
    emit('ayakkabi',s,.011*u,1500,lambda V,N:np.where((V[:,1]<.030*u)[:,None],A(1.9,1.9,1.9),W1),sm=0)
    fold=lambda amp,seed:(lambda p:noise(p*A(1,1,1),30/u,seed)*amp*u+noise(p*A(1.6,.6,1.6),52/u,seed+1)*amp*.5*u)
    # pantolon
    s=Shape();s.add(ell((0,hy+.02*u,0),A(.150 if not kid else .140,.115,.108)*u),'kok')
    for x,n in((-1,'sol'),(1,'sag')):
        s.add(cap((lx*x*.86,hy-.03*u,0),(lx*x*1.02,kn,.015*u),.100*u,.078*u),'bacak_'+n,k=.05*u);s.add(cap((lx*x*1.02,kn,.015*u),(lx*x*1.03,an*1.25,-.012*u),.082*u,.066*u),'diz_'+n,k=.05*u)
    emit('pantolon',s,.0155*u,2400,W1,fold(.007,3),.06)
    # üstler
    def torso(s,infl=1.,neck=True):
        cy=(hy+sy)/2;fm=0 if kid else .012;s.add(cap((0,sy-.15*u,.0),(0,hy+.10*u,.006*u),.146*u*infl,.148*u*infl,(1.10+fm*3,1,.82)),'kok');s.add(ell((0,hy+.03*u,.0),A(.178,.135,.136)*u*infl),'kok',k=.10*u);s.add(ell((0,hy-.055*u,.0),A(.172,.05,.132)*u*infl),'kok',k=.05*u);[s.add(cap((sw*.15*x,sy-.045*u,-.012*u),(sw*.98*x,sy-.085*u,-.012*u),.062*u*infl,.060*u*infl),'kok',k=.08*u) for x in(-1,1)];neck and s.add(cap((0,sy-.05*u,-.01*u),(0,sy+.012*u,-.012*u),.095*u,.080*u),'kok',k=.05*u)
    def sleeve(s,long,f=1.):
        for x,n in((-1,'sol'),(1,'sag')):
            X=ax*x
            if long:s.add(cap((X*.90,sy-.095*u,-.01),(X*1.14,el,-.02*u),.078*u*f,.066*u*f),'kol_'+n,k=.05*u);s.add(cap((X*1.14,el,-.02*u),(X*1.18,wr+.01*u,.03*u),.066*u*f,.052*u*f),'dirsek_'+n,k=.04*u)
            else:s.add(cap((X*.90,sy-.095*u,-.01),(X*1.10,el+(sy-el)*.42,-.015*u),.078*u,.074*u),'kol_'+n,k=.05*u)
    s=Shape();torso(s);sleeve(s,False);emit('ust_kisa',s,.0145*u,2600,W1,fold(.006,11))
    s=Shape();torso(s,1.03);sleeve(s,True);emit('ust_uzun',s,.0145*u,3200,W1,fold(.0075,21))
    if kid:
        s=Shape();torso(s);sleeve(s,False);s.add(cap((0,hy+.12*u,0),(0,kn+.04*u,.01),.13*u,.285*u,(1,1,.86)),'kok',k=.07*u)
        s.add(ell((0,kn-.12*u,.0),A(.34,.155,.31)*u),'kok',k=.02*u,sub=True)
        emit('elbise',s,.0165*u,3000,W1,lambda p:np.sin(np.arctan2(p[:,0],p[:,2])*11)*.012*u*np.clip((hy+.1*u-p[:,1])/(.4*u),0,1)+fold(.004,5)(p),.05)
    s=Shape();s.add(cap((0,sy-.012*u,-.012*u),(0,sy+.040*u,-.020*u),.112*u,.099*u),'kok');s.add(cap((0,sy-.05*u,-.012*u),(0,sy+.09*u,-.022*u),.090*u,.082*u),'kok',k=.006*u,sub=True);s.add(cap((0,sy+.05*u,.10*u),(0,sy-.03*u,.12*u),.050*u,.012*u),'kok',k=.01*u,sub=True)
    for x in(-1,1):s.add(cap((.030*x*u,sy-.005*u,.092*u),(.062*x*u,sy-.050*u,.108*u),.016*u,.008*u),'kok',k=.012*u)
    emit('yaka',s,.0062*u,2600,W1,sm=1)
    s=Shape();s.add(ell((0,sy-.25*u,-.215*u),A(.155,.200,.085)*u),'kok');s.add(ell((0,sy-.32*u,-.285*u),A(.110,.100,.050)*u),'kok',k=.02*u)
    for x in(-1,1):s.add(cap((.105*x*u,sy-.055*u,-.10*u),(.110*x*u,sy-.035*u,.055*u),.020*u,.020*u),'kok',k=.01*u);s.add(cap((.110*x*u,sy-.035*u,.055*u),(.125*x*u,sy-.30*u,.125*u),.020*u,.018*u),'kok',k=.01*u);s.add(cap((.125*x*u,sy-.30*u,.125*u),(.17*x*u,sy-.38*u,-.12*u),.016*u,.014*u),'kok',k=.01*u)
    emit('canta',s,.013*u,1800,W1,fold(.004,31))
    if not kid:
        def open_(s,bot):s.add(cap((0,sy-.0*u,.145*u),(0,sy-.27*u,.185*u),.090*u,.075*u),'kok',k=.008*u,sub=True);s.add(cap((0,sy-.27*u,.185*u),(0,bot,.205*u),.075*u,.100*u),'kok',k=.008*u,sub=True)
        def lapel(s):
            for x in(-1,1):s.add(cap((.080*x*u,sy+.012*u,.030*u),(.100*x*u,sy-.13*u,.128*u),.024*u,.026*u,(1,1,.6)),'kok',k=.012*u);s.add(cap((.100*x*u,sy-.13*u,.128*u),(.050*x*u,sy-.30*u,.142*u),.026*u,.010*u,(1,1,.6)),'kok',k=.012*u)
        s=Shape();torso(s,1.10,False);s.add(ell((0,hy-.09*u,0),A(.196,.085,.150)*u),'kok',k=.05*u);sleeve(s,True,1.12);open_(s,hy-.22*u);lapel(s);emit('ceket',s,.0105*u,6400,W1,fold(.0035,41))
        s=Shape();torso(s,1.10,False);sleeve(s,True,1.12);s.add(cap((0,hy+.02*u,0),(0,kn+.10*u,.0),.165*u,.200*u,(1.12,1,.86)),'kok',k=.05*u);s.add(ell((0,kn-.10*u,0),A(.34,.15,.31)*u),'kok',k=.01*u,sub=True);open_(s,hy-.10*u);s.add(cap((0,hy-.05*u,.20*u),(0,kn-.1*u,.24*u),.055*u,.10*u),'kok',k=.01*u,sub=True);lapel(s);emit('onluk',s,.0115*u,6400,W1,fold(.0035,51))
        s=Shape();torso(s,1.09,False);s.add(ell((0,hy-.05*u,0),A(.192,.075,.146)*u),'kok',k=.05*u);open_(s,hy-.2*u);emit('yelek',s,.0105*u,4200,W1,fold(.003,61))
        s=Shape();s.add(cap((0,hy+.075*u,0),(0,kn+.03*u,.005),.150*u,.215*u,(1.10,1,.88)),'kok');s.add(ell((0,kn-.135*u,0),A(.36,.15,.33)*u),'kok',k=.015*u,sub=True)
        emit('etek',s,.0145*u,3000,W1,lambda p:np.sin(np.arctan2(p[:,0],p[:,2])*13)*.010*u*np.clip((hy-p[:,1])/(.3*u),0,1)+fold(.004,71)(p),.05)
        def sak(s):
            s.add(ell(h(0,-.40,.13),A(.625,.60,.665)*r),'bas');s.add(ell(h(0,-.80,.40),A(.27,.22,.25)*r),'bas',k=.2*r);s.add(ell(h(0,.10,.45),A(1.1,.42,1.2)*r),'bas',k=.06*r,sub=True);s.add(ell(h(0,-.555,.90),A(.215,.095,.30)*r),'bas',k=.03*r,sub=True);s.add(ell(h(0,-.30,.95),A(.40,.16,.45)*r),'bas',k=.05*r,sub=True);s.add(ell(h(0,-.5,-.62),A(.95,.8,.62)*r),'bas',k=.05*r,sub=True)
        def biy(s):
            for x in(-1,1):s.add(cap(h(.02*x,-.425,.955),h(.17*x,-.455,.885),.050*r,.045*r),'bas');s.add(cap(h(.17*x,-.455,.885),h(.27*x,-.53,.79),.045*r,.018*r),'bas',k=.03*r)
    # saçlar
    strand=lambda f,am:(lambda p:np.sin(np.arctan2(p[:,0],p[:,2]-hc[2]+.0)*f+noise(p,14/u,9)*2.4)*am*r)
    def scalp(s,front=.30,vol=1.):
        s.add(ell(h(0,.20,-.14),A(.86,.88,.97)*r*vol),'bas');s.add(ell(h(0,-.44,.62),A(.70,.80,.72)*r),'bas',k=.10*r,sub=True)
        for x in(-1,1):s.add(ell(h(.92*x,-.42,.20),A(.24,.52,.36)*r),'bas',k=.05*r,sub=True)
    hv=lambda V,N:W1*(1+noise(V*A(1,.35,1),70/u,4)[:,None]*.28)
    def hair(name,fn,tris,f=34,am=.022,res=.05):
        s=Shape();fn(s);emit(name,s,r*res,tris,hv,strand(f,am),sm=0)
    def kisa(s):scalp(s,vol=1.);s.add(ell(h(0,-.62,-.35),A(.95,.35,.8)*r),'bas',k=.05*r,sub=True);[s.add(cap(h(x,.90,.42),h(x*1.25+.12,.55,.80),.17*r,.05*r),'bas',k=.08*r) for x in(-.38,-.12,.14,.38)]
    def uzun(s):
        scalp(s);s.add(cap(h(0,.0,-.42),h(0,-1.55,-.52),.80*r,.46*r,(1,1,.55)),'bas',k=.2*r)
        for x in(-1,1):s.add(cap(h(.62*x,.45,.12),h(.80*x,-1.10,-.02),.26*r,.16*r),'bas',k=.12*r);s.add(cap(h(.08*x,.98,.36),h(.62*x,.30,.62),.17*r,.12*r),'bas',k=.08*r)
    def orgu(s):
        scalp(s);[s.add(cap(h(.06*x,.98,.36),h(.62*x,.32,.60),.17*r,.12*r),'bas',k=.08*r) for x in(-1,1)]
        for x in(-1,1):
            for i in range(6):s.add(ell(h((.80+.10*math.sin(i*.6))*x,-.18-i*.24,-.22+.03*i),A(.18-.010*i,.17,.17-.010*i)*r),'bas',k=.035*r)
            s.add(cap(h(.86*x,-1.62,-.08),h(.88*x,-1.92,-.06),.07*r,.11*r),'bas',k=.02*r)
    def atk(s):
        scalp(s);[s.add(cap(h(.06*x,.98,.36),h(.62*x,.32,.60),.17*r,.12*r),'bas',k=.08*r) for x in(-1,1)];s.add(ell(h(0,.42,-1.06),A(.17,.17,.16)*r),'bas',k=.05*r);s.add(cap(h(0,.42,-1.12),h(0,-.35,-1.45),.22*r,.27*r),'bas',k=.08*r);s.add(cap(h(0,-.35,-1.45),h(0,-1.20,-1.28),.27*r,.06*r),'bas',k=.1*r)
    def kiv(s):
        scalp(s,vol=1.02);R_=np.random.default_rng(3)
        for i in range(70):
            d=R_.normal(size=3);d/=np.linalg.norm(d)
            if d[2]>.45 and d[1]<.55 or d[1]<-.55:continue
            s.add(ell(h(d[0]*.95,.22+d[1]*.92,-.12+d[2]*1.0),A(1,1,1)*R_.uniform(.17,.25)*r),'bas',k=.03*r)
    hair('sac_kisa',kisa,1900);hair('sac_uzun',uzun,2300)
    if kid:hair('sac_orgu',orgu,2600);hair('sac_atkuyrugu',atk,2300);hair('sac_kivircik',kiv,3000,20,.01)
    else:
        def topuz(s):scalp(s);s.add(ell(h(0,.62,-.98),A(.34,.32,.30)*r),'bas',k=.05*r)
        hair('sac_topuz',topuz,2000);hair('sac_sakal',sak,2200,60,.010,.045);hair('sac_biyik',biy,700,40,.004,.03)
        s=Shape();s.add(ell(h(0,.36,-.10),A(1.03,.82,1.15)*r),'bas');s.add(ell(h(0,-.36,-.1),A(1.4,.62,1.5)*r),'bas',k=.02*r,sub=True);s.add(ell(h(0,.30,.95),A(.66,.06,.42)*r,.18),'bas',k=.03*r);emit('sapka',s,r*.05,1200,W1)
    # ortam gölgesi: giyinik bütün üzerinden
    base=[p for p in parts if p[0] in('bas','kol','ayakkabi','pantolon','ust_uzun')];
    for p in parts:
        if p[0]=='goz':continue
        others=[q for q in base if q[0]!=p[0] and not(p[0].startswith('ust') and q[0].startswith('ust')) and not(p[0]=='elbise' and q[0] in('ust_uzun','pantolon')) and not(p[0]=='bacak' and q[0]=='pantolon') and not(p[0]=='kol' and q[0]=='ust_uzun') and not(p[0] in('ceket','onluk','yelek','etek','yaka','canta') and q[0] in('ust_uzun','pantolon'))];Vs=[p[1]];Fs=[p[2]];k=len(p[1])
        for q in others:Vs.append(q[1]);Fs.append(q[2]+k);k+=len(q[1])
        a=ao_multi(p[1],p[3],np.concatenate(Vs),np.concatenate(Fs));p[4]=p[4]*(.5+.5*a[:,None])
    piv=dict(kok=(0,hy,0),bas=(0,sy+.03*u,-.01),bacak_sol=(-lx,hy,0),bacak_sag=(lx,hy,0),diz_sol=(-lx,kn,.01),diz_sag=(lx,kn,.01),kol_sol=(-ax*.90,sy-.095*u,-.01),kol_sag=(ax*.90,sy-.095*u,-.01),dirsek_sol=(-ax*1.14,el,-.02*u),dirsek_sag=(ax*1.14,el,-.02*u))
    return bones,piv,dict(kok=None,diz_sol='bacak_sol',diz_sag='bacak_sag',dirsek_sol='kol_sol',dirsek_sag='kol_sag'),[tuple(p) for p in parts],dict(bas=hc.tolist(),basr=r*.95,goz=[.31*r,hc[1]-.015*r,hc[2]+.86*r],sirt=sy,gen=sw*1.1,gogus=[0,sy-.16*u,.135*u],boyun=[0,sy,0],boyr=.1,tuy=0,insan=True,sirtz=-.15*u,kalca=hy)
def ao_multi(V,N,AV,AF,dist=.35,rays=32):
    t=BVHTree.FromPolygons(AV.tolist(),AF.tolist());out=np.ones(len(V));R=rng.normal(size=(rays,3));R/=np.linalg.norm(R,axis=1)[:,None]
    for i in range(len(V)):
        o=Vector(V[i]+N[i]*.01);h=c=0
        for r in R:
            if r@N[i]<0:r=-r
            x=t.ray_cast(o,Vector(r),dist);w=r@N[i];c+=w
            if x[0] is not None:h+=w*(1-x[3]/dist)
        out[i]=1-h/max(c,1e-6)
    return out
def main(only=None):
    os.makedirs(H+'/onizleme',exist_ok=True);os.makedirs(H+'/ara',exist_ok=True)
    for f in sorted(glob.glob(H+'/kartlar/*.json')):
        c=json.load(open(f));id=c['id']
        if only and id not in only:continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bones,piv,par,parts,info=(quad if c['tur']=='dört ayaklı' else penguin if c['tur']=='penguen' else human)(c)
        out=dict(info=info,bones=[[b,(-1 if par.get(b,'kok') is None else bones.index(par.get(b,'kok'))),[round(float(x),4) for x in piv[b]]] for b in bones],parts=[]);tot=0
        for name,V,F,N,C,fur,W in parts:
            C=np.clip(C,0,2)/2 if name in('ayakkabi',) or name.startswith('sac') else np.clip(C,0,1)
            ix,w=pack(W);sc=float(np.abs(V).max());P=np.round(V/sc*32767).astype('<i2');n8=np.round(N*127).astype('i1');c8=np.round(np.concatenate([C,np.clip(fur,0,1)[:,None]],1)*255).astype('u1')
            b=P.tobytes()+n8.tobytes()+c8.tobytes()+ix.tobytes()+w.tobytes();b+=b'\0'*((2-len(b)%2)%2)+F.astype('<u2').tobytes()
            out['parts'].append(dict(ad=name,n=len(V),t=len(F),s=round(sc,5),d=base64.b64encode(b).decode()));tot+=len(F)
            me=bpy.data.meshes.new(name);me.from_pydata([(v[0],-v[2],v[1]) for v in V.tolist()],[],F.tolist());ca=me.color_attributes.new('Renk','FLOAT_COLOR','POINT');ca.data.foreach_set('color',np.concatenate([np.clip(C,0,1)**2.2,np.ones((len(C),1))],1).ravel());ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob)
            for p in me.polygons:p.use_smooth=True
            for j,bn in enumerate(bones):
                g=ob.vertex_groups.new(name=bn)
                for i in np.nonzero(W[:,j]>.02)[0]:g.add([int(i)],float(W[i,j]/W[i].sum()),'REPLACE')
        json.dump(out,open(f'{H}/ara/{id}.json','w'));os.makedirs(H+'/blend',exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=f'{H}/blend/{id}.blend',compress=True)
        print(id,'üçgen',tot,flush=True)
    m={os.path.basename(f)[:-5]:json.load(open(f)) for f in sorted(glob.glob(H+'/ara/*.json'))}
    s='window.MYCAT_MODELS='+json.dumps(m,separators=(',',':'))+';';open(H+'/../karakterler.js','w').write(s);print('karakterler.js',len(s)//1024,'KB')
if __name__=='__main__':main(sys.argv[1:])
