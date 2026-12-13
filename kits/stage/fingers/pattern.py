"""Palm plates, forked finger webs, tapering pads and a true thenar branch.
Local right-handed S,U,V = wrist to finger, index to little, palm to dorsum (cm).
"""
from math import cos, sin, pi, exp, tanh, sqrt, radians
from mathutils import Vector

D = ('index','middle','ring','little')
edges = [-3.07,-1.49,.12,1.66,3.00]
centers = [(u+v)/2 for u,v in zip(edges,edges[1:])]
lengths = [(3.38,2.21,1.95),(3.65,2.46,2.13),(3.46,2.28,2.04),(2.86,1.79,1.74)]
bases = [7.72,7.95,7.74,7.28]
radii = [.686,.716,.667,.568]
heights = [.00,.17,.06,-.25]
thumbj = [(2.35,-1.22,-.25),(6.08,-3.86,-1.79),(8.39,-4.18,-1.99),(10.59,-3.81,-2.21)]
armprofile = [(84.47,1.57,1.99),(85.5,1.56,1.97),(86.5,1.60,1.99),(87.5,1.66,2.03),(88.5,1.73,2.09),(89.5,1.81,2.16)]


def mix(a,b,t):
    return a+(b-a)*t


def smooth(x):
    t=min(1.,max(0.,x))
    return t*t*(3-2*t)


def interp(x,table):
    for a,b in zip(table,table[1:]):
        if x<=b[0]:
            return tuple(mix(u,v,max(0.,(x-a[0])/(b[0]-a[0]))) for u,v in zip(a[1:],b[1:]))
    return table[-1][1:]


def section(z):
    t=z-84.47
    return 26.16-.382*t,-1.51+.156*t,*interp(z,armprofile)


def frame(side):
    a=radians(28.6)
    b=radians(24.5)
    U=Vector((side*sin(a),cos(a),0))
    V=Vector((side*cos(a)*cos(b),-sin(a)*cos(b),sin(b)))
    S=Vector((side*cos(a)*sin(b),-sin(a)*sin(b),-cos(b)))
    return S,U,V


def makepoint(side):
    W=Vector((side*26.16,-1.51,84.47))
    S,U,V=frame(side)
    return lambda s,u,v:W+S*s+U*u+V*v


def bones():
    data=[('wrist',None,(0,0,0),(3.35,0,0))]
    for i,d in enumerate(D):
        s,u,v=bases[i],centers[i],heights[i]
        root=(1.28,.55*u,-.02)
        data.append(('arch.'+d,'wrist',root,(s,u,v)))
        for j,L in enumerate(lengths[i]):
            data.append((f'{d}.{j+1:02}',f'{d}.{j:02}' if j else 'arch.'+d,(s,u,v),(s+L,u,v)))
            s+=L
    for j in range(3):
        data.append((f'thumb.{j+1:02}',f'thumb.{j:02}' if j else 'wrist',thumbj[j],thumbj[j+1]))
    return data


class Surface:
    def __init__(self):
        self.pts=[]; self.weights=[]; self.faces=[]; self.regions=[]; self.nails=[]

    def add(self,p,w,region):
        idx=len(self.pts)
        self.pts.append(tuple(p)); self.regions.append(region)
        wt={k:v for k,v in w.items() if v>1.e-8}
        assert abs(sum(wt.values())-1)<1e-5 and len(wt)<=4,wt
        self.weights.append(wt)
        return idx

    def bridge(self,a,b,skip=()):
        assert len(a)==len(b)
        for k in range(len(a)):
            if k in skip:continue
            n=(k+1)%len(a)
            self.faces.append((a[k],a[n],b[n],b[k]))

    def cap(self,loop,tip,w,region):
        pole=self.add(tip,w,region)
        for i,j in zip(loop,loop[1:]+loop[:1]):
            self.faces.append((i,j,pole))


def wt(i,s):
    name=D[i] if i!=4 else 'thumb'
    if i==4:
        joints=[thumbj[j][0] for j in range(3)]
        a=smooth((s-1.85)/2.6)
        b=min(1.,max(0.,.5+(s-joints[1])/1.80))
        c=min(1.,max(0.,.5+(s-joints[2])/1.42))
        return {'wrist':1-a,'thumb.01':a-b,'thumb.02':b-c,'thumb.03':c}
    L,M,N=lengths[i]
    t=s-bases[i]
    f=smooth((s-1.2)/3.7)
    a=smooth((t+1.24)/2.42)
    b=min(1.,max(0.,.5+(t-L)/(2.15*radii[i])))
    c=min(1.,max(0.,.5+(t-L-M)/(1.92*radii[i])))
    return {'wrist':1-f,'arch.'+name:f-a,name+'.01':a-b,name+'.02':b-c,name+'.03':c}


def blend_weights(a,b,t):
    return {k:mix(a.get(k,0.),b.get(k,0.),t) for k in a.keys()|b.keys()}


def palm_weights(s,u,v):
    near=sorted(range(4),key=lambda i:abs(centers[i]-u))[:2]
    i,j=near
    t=smooth((u-centers[i])/(centers[j]-centers[i]))
    w=blend_weights(wt(i,s),wt(j,s),t)
    amount=smooth((-u-1.18)/1.62)*smooth((s-1.45)/2.3)*(1-smooth((s-5.1)/1.9))*.70
    if amount>0:
        w=blend_weights(w,{'thumb.01':1.},amount)
    w=sorted(w.items(),key=lambda kv:(-kv[1],kv[0]))[:4]
    return {k:v/sum(x for _,x in w) for k,v in w}


def outline(i):
    # Dorsal rim 0..16, ulnar edge 16..20, palmar 20..36, radial 36..40.
    if 0<=i<=16 or 20<=i<=36:
        a=i if i<=16 else 36-i
        k=min(a//4,3)
        return mix(edges[k],edges[k+1],(a-4*k)/4),1 if i<=16 else -1
    if i<20:return 3.0+.13*sin((i-16)*pi/4),cos((i-16)*pi/4)
    return -3.07-.13*sin((i-36)*pi/4),-cos((i-36)*pi/4)


def hand(side,role):
    h=Surface()
    h.side=side
    world=makepoint(side)
    profiles=[(0,.67,1.44),(1.6,.79,1.35),(3.2,.91,1.37),(4.9,.99,1.26),(6.5,1.03,1.13),
              (7.8,1.03,.94),(8.8,1.,.76)]
    stations=[-1.05,-.78,-.45,-.18,0.,.19,.52,.94,1.50,2.2,3.,3.8,4.6,5.4,6.15,6.88,7.48,7.95,8.33,8.72]
    loops=[]
    for j,s in enumerate(stations):
        loop=[]
        for i in range(40):
            u,q=outline(i)
            width,depth=interp(s,profiles)
            x=u*width+.48*smooth((-u-1.60)/1.4)*exp(-((s-6.15)/1.81)**2)
            a=abs(u)/3.08
            ridge=max(exp(-((u-c)/.48)**2) for c in centers)
            bow=interp(u,list(zip(centers,heights)))[0]
            arch=mix(.12-.33*a*a,bow,smooth((s-5.7)/2.9))
            dyd=depth*(1-.28*a**4)
            bulb=.34*exp(-((u+1.62)/1.18)**2-((s-3.98)/2.05)**2)
            hollow=.35*exp(-((u+.06)/1.59)**2-((s-5.05)/2.19)**2)
            pad=.16*exp(-((s-7.5)/.72)**2)*(.50+.50*ridge)
            tendon=.182*ridge*exp(-((s-7.25)/1.14)**2)+.066*ridge*exp(-((s-5.2)/2.)**2)
            y=arch+q*dyd+max(q,0.)*tendon+max(-q,0.)*(hollow-bulb-pad)
            stagger=interp(u,list(zip(centers,[b-7.90 for b in bases])))[0]
            ripples=(1-ridge)*.09
            t=s+smooth((s-6.4)/2.2)*(stagger+.15*(1-q)-ripples)
            angle=(i-10)*pi/20
            z=84.47-s
            ax,ay,rx,ry=section(z)
            if s<0:
                scale=interp(s,[(-1.05,.06),(-.78,.62),(-.45,.92),(-.18,.985),(0,1.)])[0]
            else:
                scale=1.+.03*s
            join=Vector((side*(ax+scale*rx*cos(angle)),ay+scale*ry*sin(angle),z))
            p=join.lerp(world(t,x,y),smooth((s-.12)/3.72))
            loop.append(h.add(p,palm_weights(t,u,q),'palm'))
        if j>0:h.bridge(loops[-1],loop,range(36,40) if 8<j<=14 else ())
        loops.append(loop)
    h.cap(loops[0],(side*25.75,-1.34,85.53),{'wrist':1},'palm')
    # Bridge both sides of each web. Adjacent fingers share this row.
    a=loops[-1]
    joins=[[a[i] for i in (0,39,38,37,36)]]
    for k in (4,8,12):
        dorsal,palmar=a[k],a[36-k]
        row=[dorsal]
        for i in (1,2,3):
            p=Vector(h.pts[dorsal]).lerp(Vector(h.pts[palmar]),i/4)
            p-=frame(side)[0]*(sin(i*pi/4)*.20)
            row.append(h.add(p,blend_weights(h.weights[dorsal],h.weights[palmar],i/4),'web'))
        joins.append(row+[palmar])
    joins.append(a[16:21])
    for i in range(4):
        loop=a[i*4:i*4+4]+joins[i+1][:4]+[a[36-4*(i+1)+j] for j in range(4)]+list(reversed(joins[i][1:]))
        digit(h,world,i,loop,role)
    th=[loops[j][0] for j in range(8,15)]
    th+=[loops[14][k] for k in (39,38,37,36)]
    th+=[loops[j][36] for j in range(13,7,-1)]
    th+=[loops[8][k] for k in (37,38,39)]
    thumb(h,world,th,role)
    # Only the cutout boundary survives after the thumb is joined.
    used=sorted({k for face in h.faces for k in face})
    remap={v:j for j,v in enumerate(used)}
    h.pts=[h.pts[k] for k in used]
    h.regions=[h.regions[k] for k in used]
    h.weights=[h.weights[k] for k in used]
    h.faces=[tuple(remap[k] for k in face) for face in h.faces]
    # Relax the rim of the thumb aperture and thenar volume without changing the
    # matched wrist edge, joints or fingertip padding.
    edgeset=[set() for _ in h.pts]
    for face in h.faces:
        for a,b in zip(face,face[1:]+face[:1]):
            edgeset[a].add(b); edgeset[b].add(a)
    S,U,V=frame(side)
    mask={}
    for k,p in enumerate(h.pts):
        v=Vector(p)-world(0,0,0)
        s,u=v.dot(S),v.dot(U)
        a=smooth((s-.36)/1.32)*smooth((7.75-s)/2.4)*smooth((-u-.72)/1.6)
        if a>.001:mask[k]=a
    for _ in range(5):
        new=h.pts.copy()
        for k,a in mask.items():
            v=Vector(h.pts[k])
            p=sum((Vector(h.pts[j]) for j in sorted(edgeset[k])),Vector())/len(edgeset[k])
            new[k]=tuple(v.lerp(p,.50*a))
        h.pts=new
    return h



def terminal(t):
    # Distal pad tapers gently to a shorter, more squared nail edge.
    return interp(t,[(0.,.855,.84,0.),(.16,.802,.785,-.004),(.34,.785,.765,-.02),
                     (.55,.763,.75,-.040),(.71,.722,.68,-.047),(.82,.655,.60,-.045),
                     (.90,.550,.49,-.041),(.96,.395,.34,-.035),(.988,.226,.19,-.032),(1.,0.,0.,-.030)])


def digit(h,world,i,loop,role):
    L,M,N=lengths[i]
    S=bases[i]
    U,V=centers[i],heights[i]
    r=radii[i]*(1.017 if role=='R' else 1.)
    rows=[(1.26,1.02,1.10,-.022),(1.66,.974,1.,-.018),(.72*L,.94,.946,-.024),
          (L-.49,.943,.957,-.018),(L-.24,.977,1.007,-.007),(L,1.012,1.04,.022),
          (L+.23,.987,1.01,.015),(L+.50,.932,.921,-.006),(L+.48*M,.863,.869,-.030),
          (L+.65*M,.831,.818,-.042),(L+M-.36,.813,.782,-.026),(L+M-.19,.837,.820,-.014)]
    rows=[r for r in rows if r[0]>1.14]
    rows.sort()
    rows+= [(L+M+t*N,*terminal(t)) for t in (0.,.16,.34,.55,.71,.82,.90,.96,.988)]
    def coord(s,w,d,o,a):
        su,cv=sin(a),cos(a)
        # Slight ulnar drift distally and rounded, full pads on the palm side.
        drift=[.046,.022,-.046,-.084][i]*smooth((s-L)/(M+N))
        x=U+drift+w*r*su*(1+.09*cv*cv)
        y=V+o+r*d*cv*(1+.045*su*su)*(1.03 if cv<0 else .954)
        return world(S+s,x,y)
    for s,w,d,o in rows:
        nxt=[]
        for k in range(16):
            a=(k-2)*pi/8
            p=coord(s,w,d,o,a)
            nxt.append(h.add(p,wt(i,S+s),D[i]))
        h.bridge(loop,nxt)
        loop=nxt
    h.cap(loop,coord(L+M+N,0,0,-.03,0),wt(i,S+L+M+N),D[i])
    def nail(t,a):
        w,d,o=terminal(t)
        return coord(L+M+t*N,w,d,o,a)
    if role=='Y':make_nail(h,nail,D[i],r)


def thumb(h,world,loop,role):
    # CMC fans out into the thenar pad. Rings rotate towards the tip.
    profile=[
        (3.89,-3.24,-1.07,2.16,1.12,11,10),
        (4.65,-3.52,-1.42,1.49,1.04,27,17),
        (5.24,-3.65,-1.63,1.145,.995,43,25),
        (5.68,-3.75,-1.73,.959,.926,59,29),
        (6.08,-3.86,-1.79,.887,.893,67,32),
        (6.44,-3.93,-1.83,.849,.86,73,35),
        (6.92,-4.05,-1.91,.775,.795,77,36),
        (7.4,-4.11,-1.95,.733,.745,79,37),
        (7.82,-4.15,-1.98,.703,.71,82,39),
        (8.11,-4.18,-1.99,.72,.745,85,41),
        (8.39,-4.18,-1.99,.747,.766,88,43)]
    def distal(t):
        w,d,o=terminal(t)
        return (8.39+2.2*t,-4.18+.37*t,-1.99-.22*t+o,w*.87,d*.907,90+4*t,43+3*t)
    def xyz(row,a):
        s,u,v,w,d,tilt,twist=row
        t=radians(tilt); b=radians(twist)
        m=sin(a); n=cos(a)
        # Transport with minimal spin while the thumb leaves the palm.
        x=w*(m*cos(b)-n*sin(b))
        y=d*(m*sin(b)+n*cos(b))
        return world(s+cos(t)*x,u+sin(t)*x,v+y)
    profile+= [distal(t) for t in (.16,.34,.55,.71,.82,.90,.96,.988)]
    for row in profile:
        nxt=[]
        for i in range(20):
            a=(i-3)*pi/10
            p=xyz(row,a)
            nxt.append(h.add(p,wt(4,row[0]),'thumb'))
        h.bridge(loop,nxt)
        loop=nxt
    h.cap(loop,xyz(distal(1.),0),wt(4,10.4),'thumb')
    if role=='Y':make_nail(h,lambda t,a:xyz(distal(t),a-radians(45.)),'thumb',.900)


def make_nail(h,fn,digit,radius):
    cap=Surface()
    root={digit+'.03':1.}
    loops=[]
    for layer in (0.,1.):
        rows=[]
        for s,span in [(.346,.21),(.399,.60),(.43,.88),(.65,.96),(.79,.946),(.851,.84),(.893,.60),(.91,.38)]:
            row=[]
            for a in (-1.,-.84,-.56,0.,.56,.84,1.):
                pt=fn(s,a*span*.834)
                tangent=fn(s+.002,a*span*.834)-fn(s-.002,a*span*.834)
                width=fn(s,a*span*.834+.003)-fn(s,a*span*.834-.003)
                normal=tangent.cross(width).normalized()*h.side
                lift=mix(.028-.041*a*a,-.105,layer)
                row.append(cap.add(pt+normal*lift,root,'nail'))
            if rows:
                for k in range(len(row)-1):
                    cap.faces.append((rows[-1][k],rows[-1][k+1],row[k+1],row[k]))
            rows.append(row)
        loops.append(rows[0][:-1]+[r[-1] for r in rows[:-1]]+rows[-1][:0:-1]+[r[0] for r in rows[:0:-1]])
    cap.bridge(*loops)
    h.nails.append((digit,cap))
