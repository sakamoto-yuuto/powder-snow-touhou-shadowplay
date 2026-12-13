"""A closed curtain and a winter recital house. Native centimetres, sRGB, no textures."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='2'
from pathlib import Path
import hashlib,json,math
from math import pi,sin,cos,radians,tau
import numpy as np

HERE=Path(__file__).resolve().parent
GRAND=HERE.parent.parent/'Film'/'artkeys'/'piano.npz'
Z=np.array([0.,0.,1.])
ORIGIN_Y=-325.
LIP_Y=1139.
STAGE_ARC=1.462
RNG_SEED=19791231


def rgb(code):
    if not isinstance(code,str):
        return np.asarray(code,float)
    return np.array([int(code[i:i+2],16) for i in (0,2,4)])/255.


def unit(v):
    q=np.asarray(v,dtype=float)
    return q/np.maximum(np.linalg.norm(q,axis=-1,keepdims=True),1e-12)


def point(r,a,z=0.,cy=ORIGIN_Y):
    return np.array([r*sin(a),cy+r*cos(a),z])


def smooth(a,b,x):
    u=np.clip((x-a)/(b-a),0,1)
    return u*u*(3.-2.*u)


class Hall:
    def __init__(self):
        self.blocks=[]
        self.indices=[]
        self.count=0
        self.lamps=[]
        self.labels={}

    def mark(self,label):
        self.labels[label]=(self.count,sum(len(f) for f in self.indices))

    def mesh(self,p,n,colour,m,e,kind,tri):
        p=np.asarray(p).reshape(-1,3)
        v=np.empty((len(p),12),dtype='f')
        v[:,:3]=p
        v[:,3:6]=unit(n).reshape(-1,3)
        v[:,6:9]=np.clip(rgb(colour).reshape(-1,3),0,1)
        v[:,9]=m
        v[:,10]=e
        v[:,11]=kind
        self.blocks.append(v)
        self.indices.append(np.asarray(tri,dtype='u4').reshape(-1,3)+self.count)
        self.count+=len(v)

    def flat(self,pts,tri,c,m,e,kind):
        t=np.asarray(pts)[tri]
        n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        self.mesh(t,np.repeat(unit(n),3,axis=0),c,m,e,kind,np.arange(len(t)*3))

    def grid(self,p,c,m,e,kind,normal=None,flip=False,folded=False):
        """Rows run from the hem upwards. Column tangents cross row tangents."""
        if normal is None:
            dr,du=np.gradient(p,axis=(0,1))
            normal=np.cross(du,dr)
        i=np.arange(p.shape[0]*p.shape[1]).reshape(p.shape[:2])
        a,b,c0,d=i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]
        tri=np.stack((a,b,c0,a,c0,d),axis=-1).reshape(-1,3)
        if folded:
            # Deep parts of the gathered curtain may curl through more than 90 degrees.
            # Make every smooth corner normal face the same hemisphere as its triangle.
            q=p.reshape(-1,3).astype('f').astype('d')[tri]
            fn=unit(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]))
            normal=unit(normal.reshape(-1,3))
            for _ in range(16):
                dot=np.sum(normal[tri]*fn[:,None,:],axis=-1)
                a,b=np.where(dot<.08)
                if not len(a):break
                adjust=np.zeros_like(normal)
                np.add.at(adjust,tri[a,b],fn[a]*(.095-dot[a,b,None]))
                normal=unit(normal+adjust)
            assert dot.min()>.075
        self.mesh(p,-normal if flip else normal,c,m,e,kind,tri[:,::-1] if flip else tri)

    def arc(self,span,r0,z0,r1,z1,c,m=0.,e=0.,kind=3,n=128,cy=ORIGIN_Y):
        a=np.linspace(*span,n+1)
        p=np.array([np.stack([r*np.sin(a),cy+r*np.cos(a),np.full_like(a,z)],axis=-1)
                    for r,z in ((r0,z0),(r1,z1))])
        self.grid(p,c,m,e,kind)

    def turn(self,o,axis,profile,kind=4,n=16):
        """Rotated section. Each entry gives axial station, radius and surface finish ahead."""
        z=unit(axis)
        x=unit(np.cross([1,0,0] if abs(z[2])>.91 else Z,z))
        y=np.cross(z,x)
        a=tau*np.arange(n)/n
        r=x*np.cos(a)[:,None]+y*np.sin(a)[:,None]
        k=np.arange(n)
        nxt=(k+1)%n
        for (s,w,c,m,e),(t,v,*_) in zip(profile,profile[1:]):
            a=o+z*s
            b=o+z*t
            if w==0:
                p=np.vstack([a,b+v*r])
                normal=np.tile(-z,(n+1,1))
                f=np.stack([np.zeros(n,int),1+nxt,1+k],-1)
            elif v==0:
                p=np.vstack([b,a+w*r])
                normal=np.tile(z,(n+1,1))
                f=np.stack([np.zeros(n,int),1+k,1+nxt],-1)
            else:
                p=np.vstack([a+w*r,b+v*r])
                normal=np.tile(unit((t-s)*r-(v-w)*z),(2,1))
                f=np.stack([k,nxt,nxt+n,k,nxt+n,k+n],-1)
            self.mesh(p,normal,c,m,e,kind,f)


def grand(g):
    """Reuse the film's complete static instrument, bench, pins and copper bass strings."""
    g.mark('Grand, seat and 88 keys')
    source=np.load(GRAND,allow_pickle=False)
    a=radians(127.)
    transform=np.array([[cos(a),sin(a),0],[-sin(a),cos(a),0],[0,0,1]])
    p=source['verts']@transform+[-340.,135.,0.]
    f=source['tris']
    values=source['value']
    # Material cuts are keyed by the original engraving groups, not lighting from a photo.
    channel=np.searchsorted(source['ranges'][:,1],np.arange(len(p)),side='right')-1
    colour=np.tile(rgb('182339'),(len(p),1))
    metal=np.full(len(p),.39)
    def paint(mask,c,m):
        colour[mask]=rgb(c)
        metal[mask]=m
    gold='B09259'
    trim='857256'
    paint(values>.04,'29354F',.39)
    paint(values>.17,'323B51',.55)
    paint(values>.4,'495674',.64)
    paint(values>.69,'888599',.79)
    paint(values>.88,'A99576',.67)
    keys=channel<88
    paint(keys&(values>.60),'DDD8CE',.08)
    paint(keys&(values>.8),'F5F0E0',.08)
    paint(keys&(values<=.06),'0E1422',.19)
    # The lid and the bent shell share a dark lacquer, with a slightly bluer topcoat.
    # Keep control of reflectivity in the main shader, independent of the source value mask.
    raw=source['verts'].astype(float)
    lid=(channel==93)&(values<.07)
    rim=np.isin(channel,[88,89,90])&(values<.07)
    colour[lid]+=smooth(99.,180.,raw[lid,2])[:,None]*rgb('08112A')
    colour[rim]+=smooth(66.,102.,raw[rim,2])[:,None]*rgb('0A0F18')
    metal[lid|rim]=.33
    paint((channel==91),'684F45',.14)
    paint((channel==107)&(values<.2),'282639',.1)
    paint((channel==107)&(values>.2),'3D3543',.18)
    paint(np.isin(channel,[92,94,99,101,103,104,105])&(values>.055),gold,.78)
    paint(np.isin(channel,[108,109,114]),trim,.71)
    paint(np.isin(channel,[108,109,114])&(values>.15),gold,.78)
    paint(channel==110,'867D78',.68)
    paint(channel==111,'AFAD9F',.81)
    paint(channel==112,'B67456',.81)
    paint((channel==113)&(values<.35),'571F2C',.07)
    # Preserve the naturally sharp edges between the separate panels.
    g.flat(p,f,colour[f.reshape(-1)],metal[f.reshape(-1)],0.,2)
    return dict(source='../../Film/artkeys/piano.npz',
                sha256=hashlib.sha256(GRAND.read_bytes()).hexdigest(),
                transform=dict(rotate_z_deg=127.,offset=[-340.,135.,0.]),
                bench=(source['bench']@transform+[-340.,135.,0.]).tolist(),
                min=p.min(0).tolist(),max=p.max(0).tolist(),triangles=len(f))


def velvet(g):
    """Curved Roman folds. The crown is more tightly gathered than the relaxed hem."""
    g.mark('Velvet cyclorama')
    height=np.array([53.,55.,58.,63.,71.,89.,119.,151.,184.,224.,265.,308.,
                     352.,397.,444.,492.,543.,596.,651.,708.,759.,804.,842.])
    a=np.linspace(-STAGE_ARC+.003,STAGE_ARC-.003,1249)[None,:]
    t=(height[:,None]-53.)/789.
    u=a*989.
    # A family of deep rolls over finer counterfolds. A little bias prevents straight tubes.
    phi=tau*u/59.2+.87*np.sin(.029*u)+.27*np.sin(.066*u)+.41*np.sin(.009*u)
    phi=phi+.34*np.sin(.022*u+4.1*t)+.32*np.cos(.011*u-6.4*t)+.42*(1.-t)**2*np.sin(.081*u)
    amp=(12.1+3.1*np.sin(.016*u)+1.4*np.cos(.043*u+1.04))*(1.+.20*t)
    ridge=np.cos(phi+.248*np.sin(phi-.12))+.095*np.cos(phi*2.-.52)+.044*np.sin(phi*3.)
    radius=992.-amp*ridge+2.3*np.sin(.021*u+3.2*t)-5.1*np.exp(-t*19.)
    z=height[:,None]+(1.22*np.sin(.54*phi)+.84*np.cos(.24*phi))*np.exp(-t*38.)
    xyz=np.stack([radius*np.sin(a),ORIGIN_Y+radius*np.cos(a),z],-1)
    # Woven cool-to-warm colour, darkest in the valley of the fold.
    light=smooth(-1.12,1.05,ridge)
    pool=sum(strength*np.exp(-((np.abs(u)-at)/(w+75.*t))**2)
             for at,w,strength in [(118.,64.,1.),(279.,47.,.44),(532.,79.,.88),(741.,56.,.65)])
    pool=pool*(.81+.19*np.sin(u/89.+1.4))
    bloom=np.exp(-((z-79.)/(133.+18.*np.sin(.016*u)))**2)
    upper=smooth(75.,530.,z)
    falloff=np.exp(-(u/840.)**4)
    tone=rgb('101831')+light[...,None]*rgb('0E1D3E')
    tone+=((.26+.74*pool)*bloom*falloff)[...,None]*rgb('1C3951')
    tone+=((.34+.66*pool)*(1.-upper)*light*falloff)[...,None]*rgb('131D29')
    tone+=(np.cos(.015*u+.47)*light*(1.-upper))[...,None]*rgb('040305')
    tone*=1.-.32*upper[...,None]
    tone*=(1.+.009*np.cos(5.*phi+.1*np.sin(3.*t)))[...,None]
    g.grid(xyz,tone,0.035,0.,1)
    # Backing is slightly proud of the back of the woven panel. It cannot z-fight.
    d=np.stack([np.sin(a),np.cos(a),a*0],-1)
    g.grid(xyz+1.38*d,'101329',.0,0.,1,flip=True)
    # Dark, heavier wings gathered at the sides. Their lower edges fall on the top landing.
    g.mark('Gathered velvet returns')
    for sign in (-1,1):
        az=np.linspace(.91,STAGE_ARC-.005,265)[None,:]
        q=(az-.91)/(STAGE_ARC-.005-.91)
        drift=.18*np.exp(-((z[:,:1]-318.)/191.)**2)-.13*smooth(388.,710.,z[:,:1])
        b=sign*(az+drift*(1.-q)**1.64)
        f=q*22.*tau+.29*np.sin(31.*q+3.*t)+.46*np.sin(55.*q-5.*t)
        waves=np.cos(f+.25*np.sin(f))+.12*np.sin(2.*f)
        rd=932.-(10.3+2.4*np.sin(q*17.6))*waves-27.*(1.-q)*np.exp(-((t-.33)/.24)**2)
        zz=height[:,None]+1.33*np.sin(f*.36)*np.exp(-t*34.)
        pos=np.stack([rd*np.sin(b),ORIGIN_Y+rd*np.cos(b),zz],-1)
        paint=rgb('0C1125')+smooth(-1.,1.,waves)[...,None]*rgb('111937')
        g.grid(pos,paint,.045,0.,1,flip=sign<0,folded=True)
        # Lead edge gives the side curtain a weighty turned seam.
        edge=pos[:,0,:]
        left=pos[:,1,:]-edge
        rolled=np.stack((edge,edge+left*.36,edge+left*.66),axis=1)
        rolled[:,:,:2]-=np.stack((np.sin(b[:,0]),np.cos(b[:,0])),axis=1)[:,None,:]*1.2
        g.grid(rolled,'5B5466',.31,0.,1,flip=sign<0)



def steps(g):
    g.mark('Four marble risers and champagne inlays')
    span=(-STAGE_ARC,STAGE_ARC)
    for j in range(4):
        r=751.+48.*j
        z=14.*j
        # Each ledge has a black reveal, a champagne bead and an eased stone nosing.
        profile=[(r+.8,z,'111C32',.1),(r+.8,z+1.07,'242E4C',.1),
                 (r+.55,z+1.35,'1B2642',.07),(r+.55,z+9.43,'0D142A',.15),
                 (r+.62,z+10.25,'725F49',.54),(r-.46,z+10.49,'9A825F',.59),
                 (r-.46,z+11.28,'897D68',.58),(r+.06,z+11.56,'2E3956',.17),
                 (r-.56,z+12.84,'3D5071',.16),(r-.56,z+13.42,'60769A',.19),
                 (r+.09,z+14.,'38486B',.12),(r+4.26,z+14.,'2E3E5C',.11),
                 ((r+48.83) if j<3 else 1016.,z+14.)]
        for (rr,zz,c,m),(rr1,zz1,*_) in zip(profile,profile[1:]):
            g.arc(span,rr,zz,rr1,zz1,c,m,0.,3,n=172)
    # The splayed return at either end keeps the open side of each step out of view.
        for a in span:
            L=np.array([point(r0,a,z0) for r0,z0,*_ in profile])
            R=point(profile[-1][0],a,z)
            p=np.vstack([L,R])
            i=np.arange(len(L)-1)
            cut=np.stack((i,i+1,np.full_like(i,len(L))),-1)
            g.flat(p,cut if a<0 else cut[:,::-1],'192036',.11,0.,3)
    # Inlaid deck lip frames the footlights from the reverse angle.
    g.mark('Orchestra lip')
    span=(pi-.46,pi+.46)
    for r0,z0,r1,z1,c,m in [(1349.,.08,1349.,1.3,'10182A',.18),
                            (1349.,1.3,1350.,1.82,'967950',.57),
                            (1350.,1.82,1351.36,1.82,'76624B',.57),
                            (1351.36,1.82,1351.8,1.49,'3D3D47',.62),
                            (1351.8,1.49,1364.2,1.48,'151E34',.33),
                            (1364.2,1.48,1364.86,1.10,'94795B',.64),
                            (1364.86,1.10,1364.86,.08,'151B30',.2)]:
        g.arc(span,r0,z0,r1,z1,c,m,0.,0,n=106,cy=LIP_Y)


def gold_fixture(g,foot,aim,scale=1.,colour='FFD593',power=1.75):
    f=unit(np.asarray(aim)-foot)
    p=foot+Z*scale*7.21
    def body(origin,axis,rings,n=16):
        g.turn(origin,axis,[(h*scale,w*scale,*rest) for h,w,*rest in rings],4,n)
    body(foot,Z,[(0,0,'0D1422',.3,0.),(0,5.83,'232A42',.4,0.),
                 (.93,5.83,'80654A',.65,0.),(1.27,5.35,'121B2E',.18,0.),
                 (1.37,2.25,'13192D',.52,0.),(6.12,1.99,'13192D',.4,0.),(6.12,0)],12)
    body(p,f,[(-5.63,0,'101726',.45,0.),(-5.63,2.38,'162139',.44,0.),
              (-4.82,3.67,'222B45',.48,0.),(-.89,5.02,'1F2538',.27,0.),
              (2.93,5.08,'907455',.77,0.),(3.32,5.32,'BA9A63',.71,0.),
              (3.98,5.32,'7A6649',.65,0.),(4.31,4.76,'1A1C2A',.38,0.),
              (4.31,4.04,'544633',.4,0.),(3.60,3.73,'BD8F52',.43,.08),
              (3.96,3.58,colour,.07,power*.43),(4.50,3.01,colour,.07,power),
              (4.90,1.84,'FFF0CA',.0,power*1.16),(5.03,0)],18)
    g.lamps.append([*list(p+f*scale*4.62),3.8*scale,power])


def lamps(g):
    g.mark('Footlights and upstage lamps')
    for sign in (-1,1):
        for j,a in enumerate((.063,.123,.178,.229,.281,.329,.373,.415,.445)):
            p=point(1357.,pi-sign*a,1.47,LIP_Y)
            gold_fixture(g,p,[sign*20.,0.,155.],1.04,
                         'FFE2A7' if j%3!=1 else 'FFD3A0',1.42+.24*cos(j*2.63))
        # A few pairs placed at the back of the last tread light the hem.
        for j,a in enumerate((.105,.140,.285,.522,.556,.734,.766,.943,1.284,1.331)):
            p=point(872.,sign*a,41.99)
            gold_fixture(g,p,point(1005.,sign*a,194.),.92,'ADCDF6',.92+.13*sin(3.*j))
        # Quiet opal studs break the repetition of the narrow metal step edges.
        for j,a in enumerate(np.linspace(.068,1.428,13)):
            for r,z in ((750.5,5.76),(846.5,33.76)):
                p=point(r,sign*a,z)
                d=-unit([sin(sign*a),cos(sign*a),0])
                g.turn(p,d,[(-.95,2.23,'574B47',.5,0.),(.02,2.31,'9F8767',.7,0.),
                            (.49,2.12,'211E29',.2,0.),(.49,1.61,'DFB98B',.2,.39),
                            (.81,1.33,'FFE1AF',.05,1.20),(.91,0)],4,12)
                g.lamps.append([*list(p+d*.8),1.6,1.20])


def proscenium(g):
    """Side jambs and stepped capitals. Nothing crosses the singer's eyeline."""
    g.mark('Lateral fluted jambs')
    for side in (-1,1):
        for r,theta,span in ((860.,1.108,28.),(860.,1.205,19.),(860.,1.407,26.)):
            p=point(r,side*theta,42.)
            rings=[(-14.08,0,'161A28',.2,0.),(-14.08,span+6.,'1F2844',.2,0.),
                   (12.,span+6.,'675B4D',.55,0.),(15.,span+3.,'323C56',.26,0.),
                   (27.,span+3.,'A48D68',.71,0.),(28.3,span+3.,'18233A',.16,0.),
                   (34.,span,'1D2741',.28,0.),(412.,span,'584E54',.43,0.),
                   (419.,span+4.,'1B2840',.25,0.),(437.,span+4.,'806E54',.48,0.),
                   (439.,span+6.,'1B2643',.12,0.),(710.,span+5.,'101328',.18,0.),(710.,0)]
            g.turn(p,Z,rings,0,22)
            for a in np.linspace(-1.5,1.5,9):
                direct=np.array([-sin(side*theta+a),-cos(side*theta+a),0])
                stem=p+(span-.13)*direct
                g.turn(stem,Z,[(35.,1.18,'4C4F5D',.44,0.),(410.,1.18)],0,7)
            for height in (298.,309.,320.):
                base=p+Z*height
                to_centre=unit([-p[0],-p[1],0.])
                anchor=base+span*to_centre
                g.turn(anchor,to_centre,[(-.6,3.81,'433B38',.4,0.),(2.,3.79,'92785C',.61,0.),
                       (2.71,3.51,'AD937C',.6,0.),(2.71,2.93,'FFDEA2',.1,1.12),(4.33,0)],4,12)
                g.lamps.append([*list(anchor+to_centre*4.),2.93,1.12])


def auditorium(g):
    """Upholstered tiers and shaded glass bulbs. Each glint has a 3D cross-section."""
    rng=np.random.default_rng(RNG_SEED)
    g.mark('Stalls and galleries')
    # From the stage the seats form shallow arcs with two aisles and a narrow central gap.
    sectors=[(-1.331,-.99),(-.935,-.46),(-.412,-.047),(.047,.412),(.46,.935),(.99,1.331)]
    for level,(start,rows,rise,base,pitch) in enumerate(((747.,16,15.5,8.,83.),(2188.,9,27.,322.,97.))):
        for j in range(rows):
            r=start+j*pitch
            z=base+j*rise
            for k,(l,h) in enumerate(sectors):
                span=(pi+l,pi+h)
                n=16
                c=['101528','121831','0D1326','14192E'][(j+k+level)%4]
                g.arc(span,r,max(.1,z-rise*1.2),r,z+7.,c,.05,0.,5,n)
                g.arc(span,r,z+7.,r+pitch+.3,z+7.,'0D1020',.02,0.,5,n)
                g.arc(span,r+29.,z+7.1,r+34.,z+61.,'13172C',.03,0.,5,n)
                g.arc(span,r+34.,z+61.,r+38.,z+62.4,'282035',.11,0.,5,n)
                # Staggered points in the dark house. Rows vary in density, not all seats glow.
                seats=int((h-l)*r/50.)
                for a in l+(np.arange(seats)+rng.uniform(.23,.77,seats))*(h-l)/seats:
                    if rng.random()>.50:continue
                    z0=z+rng.uniform(70.,126.)
                    centre=point(r+rng.uniform(17.,56.),pi+a,z0)
                    d=unit([-.65*centre[0],-centre[1],151.-z0])
                    w=rng.uniform(1.45,3.68)*(.72+r/3690.)
                    power=min(2.98,.37+.42*rng.gamma(1.9))
                    c=rng.choice(['FFF2C9','FFE3A4','FFDA9B','FFBD83','C8D4F3'],p=[.11,.36,.31,.14,.08])
                    g.turn(centre,d,[(-w*.75,0,'564334',.1,.0),(-w*.18,w*.91,c,.02,power*.56),
                                     (w*.23,w,c,.04,power),(w*.79,0)],5,7)
        for l,h in sectors:
            for rr in (start-13.,start+rows*pitch-3.):
                height=(base+rows*rise if rr>start else base)
                g.arc((pi+l,pi+h),rr,max(.1,height-60.),rr,height+32.,'11172B',.06,0.,5,24)
                g.arc((pi+l,pi+h),rr,height+32.,rr+3.,height+35.,'463B40',.43,0.,5,24)
    # Dark vertical finish behind the upper gallery, within the 50 m camera far plane.
    g.arc((pi-1.76,pi+1.76),3240.,.2,3240.,1285.,'0A0F22',.0,0.,5,160)



def assemble():
    g=Hall()
    piano=grand(g)
    velvet(g)
    steps(g)
    lamps(g)
    proscenium(g)
    auditorium(g)
    v=np.vstack(g.blocks)
    f=np.vstack(g.indices)
    assert v.dtype==np.float32 and f.dtype==np.uint32
    assert np.isfinite(v).all() and f.max()<len(v)
    assert (v[:,6:10]>=0.).all() and (v[:,6:10]<=1.).all()
    assert (v[:,10]>=0.).all() and (v[:,10]<=4.).all()
    assert not np.ptp(v[f,11],axis=1).any()
    p=v[f,:3].astype(float)
    area=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)
    assert area.min()>1.e-9
    assert np.max(abs(np.linalg.norm(v[:,3:6],axis=1)-1.))<2.e-5
    normals=unit(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]))
    alignment=np.sum(v[f,3:6]*normals[:,None,:],axis=-1)
    assert alignment.min()>0.
    assert not np.any((p[:,:,2]==0.).all(1)&(v[f[:,0],11]!=2.))
    print('All corner normals face outward. Min dot',float(alignment.min()),flush=True)
    check={'min_corner_dot':float(alignment.min()),'vertices':len(v),'triangles':len(f),'piano':piano,
           'audience_points':int(np.sum((v[f[:,0],11]==5)&(v[f[:,0],10]>0.))//21),
           'classes':np.bincount(v[f[:,0],11].astype(int)).tolist(),
           'parts_first_v_and_f':g.labels,'fixtures':g.lamps,
           'min_area':float(.5*area.min()),
           'min':v[:,:3].min(0).tolist(),'max':v[:,:3].max(0).tolist(),
           'sha256_vf':hashlib.sha256(v.tobytes()+f.tobytes()).hexdigest()}
    print('Mesh',len(v),len(f),'by class',check['classes'],flush=True)
    print('Piano',piano,flush=True)
    if len(f)>350000:
        print('WARNING: check triangle budget')
    tmp=HERE/'House.next.npz'
    np.savez_compressed(tmp,v=v,f=f)
    tmp.replace(HERE/'House.npz')
    (HERE/'measure.json').write_text(json.dumps(check,indent=1),encoding='utf-8')
    print('Bytes',(HERE/'House.npz').stat().st_size,flush=True)


if __name__=='__main__':
    assemble()
