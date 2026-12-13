"""Snowfall. Analytic half planes connected by an orbital and an oral O-grid.
Only scalar construction math and numpy here. Blender adapter is portrait.py.
"""
from math import pi,cos,sin,sqrt,atan2,tau
from functools import lru_cache
from collections import Counter
from atlas import front,back,section,blend,soft
import numpy as np
MID=142.979
LIP=26
AF,AB=90,36
N=2*(AF+AB)
LOW=139.
TOP=161.55
def samples(stations):
    vals=[stations[0][0]]
    for (a,_),(b,n) in zip(stations,stations[1:]):vals.extend(a+(b-a)*i/n for i in range(1,n+1))
    return vals
def boundary(x0,x1,y0,y1):
    return ([(x1,j)for j in range(y0,y1)]+[(i,y1)for i in range(x1,x0,-1)]+
            [(x0,j)for j in range(y1,y0,-1)]+[(i,y0)for i in range(x0,x1)])
def edge_cycle(seq,start=0):
    return seq[start:]+seq[:start]
def softtheta(s,t):
    return s*sqrt(max(0.,1.-.5*t*t)),t*sqrt(max(0.,1.-.5*s*s))
def squareangle(u,v):
    a,b=softtheta(u,v)
    return atan2(b,a)
def edge_angle(j,n):
    a=tau*j/n
    return a+.137*sin(2.*a)
def interp(a,b,t):
    return a+(b-a)*t
def phases(a,b):
    return a+atan2(sin(b-a),cos(b-a))
def trial_point(role,phi,z):
    rr,f,b=section(role,z)
    x=rr*sin(phi)
    y=(front if cos(phi)>0 else back)(role,x,z)
    return x,y,z
def sculpt(role,x,z,recess=None):
    y=front(role,x,z)
    if recess and .75<abs(x)<6.69 and 145.93<z<150.85:
        y+=recess(role,x,z)
    return x,y,z
def key_controls(label):
    sh={'Y':[(1.164,.142,.145,.023,.0),(1.388,1.105,.129,.108,.425),
             (.781,.842,.046,.113,.274),(1.376,.106,.244,.054,.035)],
        'R':[(1.119,.161,.117,.022,.0),(1.339,1.068,.096,.084,.394),
             (.739,.811,.034,.092,.244),(1.309,.095,.218,.044,.027)]}
    return sh[label]
def lip_surface(role,mode,t,stage):
    # Layers run outwards to inwards. The lip margin shields the line in profile.
    w,h,sm,p,d=key_controls(role)[mode]
    x=cos(t);v=sin(t);k=abs(v);u=x*x
    # Warm but restrained smile. Upper contour has a smooth bow, not a pinched cusp.
    z0=MID+sm*(u**1.28-.282)-h*.244
    z0+=.033*soft(x,0.,.255)*(.5-u)
    base=w*x
    is_top=v>=0.
    lift=k**1.41
    if is_top:yaw=.372*lift
    else:yaw=-.628*lift
    z=z0+yaw*h
    # shape-defined variations, deliberately not a circular hole
    if is_top:z+=(.021*soft(abs(x),.418,.236)-.011*soft(x,.0,.155))*k*min(h/.334,1.)
    else:z-=.037*k*min(h/.544,1.)
    tuck=(.519-.151*min(mode,1))*u**1.136
    roll=(.046+.097*h+p*.31)*(1.-.605*u)
    xp=base
    if stage<5:
        # successive support rings, darkening only near the inner edge
        s=(1.,.688,.34,.15,.051)[stage]
        xp+=x*s*.302
        z+=v*s*(.308+.062*h)+sm*(min(1.15,abs(xp)/w)**2.56-u**1.28)*(.98-s*.34)
        y=front(role,xp,z)
        y+=tuck*(1.-s*.88)-roll*(.01,.228,.606,.947,.748)[stage]
        y+=.035*k*max(0.,h-.2)
    else:
        y=front(role,xp,z)+tuck+roll*.023
    return xp,y,z
def boundary_lip(role,mode,t):
    return lip_surface(role,mode,t,5)
def throat(role,mode,t,l):
    a=boundary_lip(role,mode,t)
    b=(.0,front(role,0.,MID)+.322+.54*key_controls(role)[mode][1],MID-key_controls(role)[mode][1]*.317)
    # Retain chord depth and a tapered recess; no flat cap at the lips.
    return (interp(a[0],b[0],l),interp(a[1],b[1],l**.56),interp(a[2],b[2],l))
class Skull:
    def __init__(self,role,recess=None):
        self.role=role
        self.r=recess
        self.verts=[]
        self.faces=[]
        self.assign=[]
        self.rings={}
        self.lipkeys={}
        self.pressure=[]
        self.themes={}
    def put(self,p,line=1):
        k=len(self.verts)
        self.verts.append(p)
        self.pressure.append(line)
        return k
    def add(self,f,m=0):
        self.faces.append(tuple(f))
        self.assign.append(m)
    def patch(self,jac):
        self.add(jac)
    def join(self,r,s,m=0,inv=False):
        assert len(r)==len(s)
        for k in range(len(r)):
            g=(r[k-1],r[k],s[k],s[k-1])
            if inv:g=g[::-1]
            self.add(g,m)
    def neck(self,r,s,inv=False):
        # Three to one, all quad. The end of each reduction is a pair of opposing poles.
        assert len(r)==3*len(s)
        for k in range(len(s)):
            a,b,c,d=(r[(3*k+i)%len(r)] for i in range(4))
            p,q=s[k],s[(k+1)%len(s)]
            # Avoid a flat face at the pole by turning the flow in the cross section.
            for f in ((a,b,c,p),(c,d,q,p)):
                self.add(f[::-1] if inv else f)
    def cap(self,prev,zs,reverse=False):
        n=N
        for z,ratio in zs:
            n//=ratio
            ring=[]
            for j in range(n):
                a=N*j//n
                theta=((a/AF)-1.)*pi*.5 if a<=2*AF else ((a-2*AF)/AB+1.)*pi*.5
                q=trial_point(self.role,theta,z)
                ring.append(self.put(q))
            if ratio==3:self.neck(prev,ring,reverse)
            else:self.join(prev,ring,inv=reverse)
            prev=ring
        j=self.put((0,-7.139 if self.role=='Y' else -7.215,LOW) if reverse else (0,.58,TOP))
        for i in range(n):
            f=(prev[i-1],prev[i],j)
            self.add(f[::-1] if reverse else f)
    def orbit(self,sgn,entry):
        a,b=(4,68) if sgn>0 else (-68,-4)
        w=b-a;h=48
        coords=boundary(a,b,0,h)
        prev=[entry(x,j)for x,j in coords]
        # Parametrise in true arc space at the orbital margin, compensating for
        # the nonuniform samples where the surface turns towards the temple.
        cx=sgn*(3.74 if self.role=='Y' else 3.72)
        cz=148.47 if self.role=='Y' else 148.39
        rx,rz=2.834,2.229
        angles=[];square=[]
        for (x,j),v in zip(coords,prev):
            xx,_,zz=self.verts[v]
            a0=atan2((zz-cz)/rz,(xx-cx)/rx)
            b0=squareangle(2.*(x-a)/w-1.,2.*j/h-1.)
            angles.append(a0);square.append(phases(a0,b0))
        baseline=[self.verts[q]for q in prev]
        key='Orbit'+('L'if sgn>0 else 'R')
        for i in range(1,9):
            u=i/8.
            ring=[]
            for (x0,_,z0),t in zip(baseline,angles):
                xx=interp(x0,cx+rx*cos(t),u);zz=interp(z0,cz+rz*sin(t),u)
                ring.append(self.put(sculpt(self.role,xx,zz,self.r)))
            self.join(prev,ring);prev=ring
        self.rings[key]=prev[:]
        for i in range(1,13):
            u=i/12.
            radius=interp(1.,.648,u)
            ring=[]
            for t0,t1 in zip(angles,square):
                t=interp(t0,t1,blend(u))
                ring.append(self.put(sculpt(self.role,cx+radius*rx*cos(t),cz+radius*rz*sin(t),self.r)))
            self.join(prev,ring);prev=ring
        data=dict(zip(coords,prev))
        for j in range(1,h):
            for x in range(a+1,b):
                u,v=softtheta(2.*(x-a)/w-1.,2.*j/h-1.)
                data[x,j]=self.put(sculpt(self.role,cx+radius*rx*u,cz+radius*rz*v,self.r))
        for j in range(h):
            for x in range(a,b):
                self.add((data[x,j],data[x+1,j],data[x+1,j+1],data[x,j+1]))
    def okey(self,positions,line=0.):
        k=self.put(positions[0],line)
        self.lipkeys[k]=positions
        return k
    def mouth(self,entry):
        # O-grid around the labial commissures. Draw back a pair of control loops
        # at each corner rather than merging a whole pout into a single vertex.
        minor=26
        start=minor//2
        pts=edge_cycle(boundary(-LIP,LIP,0,minor),start)
        prev=[entry(x,z)for x,z in pts]
        anchor=[self.verts[i] for i in prev]
        n=len(pts);theta=[]
        for k,(x,_,z) in enumerate(anchor):
            # Interpolate the guide angles to avoid folds across the smile.
            a=atan2((z-MID)/1.38,x/2.31)
            theta.append(interp(a,phases(a,tau*k/n),.41))
        # Enforce mirror symmetry at the two cross-sectional seam vertices.
        for j in [0,n//4,n//2,3*n//4]:
            theta[j]=tau*j/n
        for i in range(1,10):
            s=i/9.
            ring=[]
            for (x0,_,z0),t in zip(anchor,theta):
                xx=interp(x0,1.781*cos(t),s)
                zz=interp(z0,MID+1.464*sin(t),s)
                ring.append(self.put(sculpt(self.role,xx,zz),1.-s*.62))
            self.join(prev,ring)
            prev=ring
        base=[self.verts[i]for i in prev]
        self.rings['Speech']=prev[:]
        for i in range(1,10):
            v=i/9.
            ring=[]
            for j,((x0,_,z0),t) in enumerate(zip(base,theta)):
                ang=interp(t,phases(t,edge_angle(j,n)),v)
                targets=[]
                for mode in range(4):
                    x,y,z=lip_surface(self.role,mode,ang,0)
                    xx=interp(x0,x,v);zz=interp(z0,z,v)
                    yy=front(self.role,xx,zz)+(y-front(self.role,x,z))*blend(v)
                    targets.append((xx,yy,zz))
                ring.append(self.okey(targets,.38*(1.-v)))
            self.join(prev,ring);prev=ring
        for step in range(1,6):
            ring=[]
            for j in range(n):
                ang=edge_angle(j,n)
                ring.append(self.okey([lip_surface(self.role,mode,ang,step) for mode in range(4)]))
            if step==5:self.rings['Mouth']=ring[:]
            for j in range(n):
                top=(j-1)%n<n//2
                self.add((prev[j-1],prev[j],ring[j],ring[j-1]),0 if step<4 else (1 if top else 2))
            prev=ring
        # Bridge the two arches inside the mouth. Widen to reveal tooth and tongue
        # behind the lip in the open shapes. Opposite corners have rounded returns.
        half=n//2
        arcs=[prev[:half+1]]
        self.rings['Vermilion']=prev[:]
        for y in (.076,.16,.235,.35,.54,.68,.82,.925):
            row=[prev[0]]
            for j in range(1,half):
                t=edge_angle(j,n)
                control=[]
                for mode in range(4):
                    p0=boundary_lip(self.role,mode,t);p1=boundary_lip(self.role,mode,-t)
                    xx,yy,zz=[interp(a,b,y) for a,b in zip(p0,p1)]
                    q=(4*y*(1.-y))**.52*sin(t)**1.34
                    yy+=(.105+.49*key_controls(self.role)[mode][1])*q
                    control.append((xx,yy,zz))
                row.append(self.okey(control))
            arcs.append(row+[prev[half]])
        arcs.append([prev[0]]+prev[:half-1:-1])
        for j,(top,bottom) in enumerate(zip(arcs,arcs[1:])):
            for i in range(half):
                material=3
                if j in (0,1)and 10<i<half-11:material=4
                if j in(6,7) and 10<i<half-11:material=5
                f=(top[i],top[i+1],bottom[i+1],bottom[i])
                self.add(tuple(dict.fromkeys(f)),material)
    def model(self):
        role=self.role
        lo,hi=MID-1.765,MID+1.765
        z0,z1=145.734,151.174
        heights=samples([(139.928,0),(140.991,9),(lo,5),(hi,26),(z0,13),(z1,48),
                        (153.57,17),(157.37,19),(159.572,13),(160.506,6)])
        mouth_y=min(range(len(heights)),key=lambda i:abs(heights[i]-lo))
        eye_y=min(range(len(heights)),key=lambda i:abs(heights[i]-z0))
        mask=lambda k,j: (abs(k)<LIP and mouth_y<j<mouth_y+26) or (4<abs(k)<68 and eye_y<j<eye_y+48)
        rows=[]
        for j,z in enumerate(heights):
            ring=[]
            for x in range(N):
                k=x-AF
                if mask(k,j):ring.append(-1);continue
                phi=(k/AF)*pi*.5 if k<=AF else (1.+(k-AF)/AB)*pi*.5
                p=trial_point(role,phi,z)
                xx,yy,zz=p
                # Separate chin pressure from the nasolabial marks.
                line=1.08-.37*soft(zz,140.,1.63)+.106*soft(zz,144.,1.53)
                if k<=AF:line-=.28*soft(xx,0.,1.15)*soft(zz,145.4,2.6)
                ring.append(self.put(p,line))
            if j:
                prev=rows[-1]
                for a in range(N):
                    f=(prev[a-1],prev[a],ring[a],ring[a-1])
                    if min(f)>=0:self.add(f)
            rows.append(ring)
        for s in [-1,1]:self.orbit(s,lambda x,j:rows[eye_y+j][x+AF])
        self.mouth(lambda x,j:rows[mouth_y+j][x+AF])
        self.cap(rows[0],[(139.798,3),(139.65,1),(139.52,1),(139.397,1),(139.273,1),
                          (139.173,3),(139.083,1),(139.022,1)],True)
        self.cap(rows[-1],[(160.683,3),(160.843,1),(161.019,1),(161.173,1),(161.29,1),
                           (161.398,3),(161.481,1),(161.533,1)])
        self.rings['Brow_plane']=rows[eye_y+48][AF-69:AF+70]
        return self
    def states(self):
        base=np.asarray(self.verts,dtype='f8')
        positions=np.broadcast_to(base[None,:,:],(4,*base.shape)).copy()
        for k,keys in self.lipkeys.items():positions[:,k]=keys
        xx,yy,zz=base.T
        q=np.clip((144.2-zz)/4.27,0.,1.)
        p=np.clip((1.6-yy)/6.,0.,1.)
        jaw=(q*q*(3.-2.*q))*(p*p*(3.-2.*p))
        for i,(_,_,_,_,s)in enumerate(key_controls(self.role)):
            positions[i,:,2]-=jaw*s
            positions[i,:,1]+=jaw*s*.393
        return positions
    def tris(self):
        return np.array([(poly[0],poly[j-1],poly[j])for poly in self.faces for j in range(2,len(poly))],dtype='i4')
    def check(self):
        f=self.faces
        assert min(map(min,f))==0 and max(map(max,f))==len(self.verts)-1
        edge=Counter((poly[k-1],poly[k])for poly in f for k in range(len(poly)))
        gaps=[(a,b) for (a,b),n in edge.items() if edge[b,a]!=1 or n!=1]
        assert not gaps,gaps[:4]
        assert len(self.verts)-len(edge)//2+len(f)==2
        tri=self.tris()
        print(self.role,len(self.verts),len(f),Counter(map(len,f)),'oriented, genus zero')
        for label,vertices in zip(('Rest','Ah','Oh','Smile'),self.states()):
            a,b,c=vertices[tri.T]
            cross=np.cross(b-a,c-a)
            mag=np.linalg.norm(cross,axis=1)
            vol=(a*cross).sum()/6
            assert vol>0
            eye=abs(a[:,0]-3.72)<3.
            fronttri=(np.max(a[:,1:],axis=1)>0.)&(a[:,1]<-3.37)&(abs(a[:,0])<7.)&(a[:,2]>140.35)&(a[:,2]<152.5)
            neg=(cross[:,1]>0)&fronttri
            print(label,'vol',round(vol,3),'min area',np.min(mag)/2,'flips',len(a[neg]),'median',np.round(a[neg].mean(axis=0),3) if neg.any() else '-')
            for l in [neg & (a[:,2]>145.0),neg & (a[:,2]<=145.)]:
                if l.any():print(' ',np.sum(l),a[l].min(axis=0).round(3),a[l].max(axis=0).round(3))
if __name__=='__main__':
    for name in 'YR':Skull(name).model().check()
