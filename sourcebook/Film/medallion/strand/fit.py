"""Fit the two 18.34 cm halves to the gripped ribbon on the supplied animation."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bvh import *
def norm(x): return np.linalg.norm(x,axis=-1)
def U(x): return x/np.maximum(1.e-10,norm(x)[...,None])
def dot(a,b):return np.sum(a*b,axis=-1)
def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)
def without(x,n):return x-dot(x,n)[...,None]*n
def mix(a,b,w):return a+(b-a)*w
def mesh(c,i):
    v=U(np.gradient(c,axis=-2))
    # Genus-zero strip, width folds toward the bent grasp. Transport the section
    # across the tip instead of taking the cross product with the world vertical.
    binorm=U(np.cross(c[...,28,:]-c[...,32,:],c[...,36,:]-c[...,32,:]))
    safe=U(without(binorm[...,None,:],v))
    delta=np.abs(np.arange(65)-32)
    n=U(np.cross(v,[.068,1.,.02]))
    n=np.where((dot(n,safe)<0)[...,None],-n,n)
    f=.68*smooth((i-2114)/13)
    a=f+(1-f)*smooth((delta-1)/4)
    n=U(mix(safe,n,a[:,None]))
    # Keep adjacent triangles ordered when the perspective width crosses its pole.
    order=np.where(dot(n[...,1:,:],n[...,:-1,:])<0,-1.,1.)
    n[...,1:,:]*=np.cumprod(order,axis=-1)[...,None]
    width=.46*(.53+f*.21+(.47-f*.21)*smooth(delta/4))
    off=n*width[:,None]
    return np.stack((c-off,c+off),axis=-2).reshape(c.shape[:-2]+(130,3))
A=read(here/'assist.npz')
z['b'][:,A['ids']]=A['b']
x=z['cord'].astype(float)
E=x[:,[0,64]]
H=x[:,32]
W=x[:,[16,48]]-.5*(E+H[:,None])
plate=z['medal'].astype(float)
# The ribbon clearances are defined in disk coordinates. Raise its free loops
# as the disk tilts through the handover from palm to shoulder.
for i in range(2098,2131):
    local=W[i]@plate[i,:3,:3]
    local[:,0]+=np.array([-2.8,3.6])*np.exp(-.5*((i-2110.5)/2.8)**2)
    local[1,1]+=3.9*np.exp(-.5*((i-2108.7)/2.3)**2)
    local[0,1]+=5.7*np.exp(-.5*((i-2124.15)/1.75)**2)
    local[1,1]+=3.7*np.exp(-.5*((i-2125.15)/.94)**2)
    local[1,1]+=4.8*np.exp(-.5*((i-2126.4)/.83)**2)
    local[1,2]+=5.3*np.exp(-.5*((i-2127.05)/.9)**2)
    # Separate the two carrying folds before the disk rolls through.
    local[:,1]+=np.array([.74,-.74])*np.exp(-.5*((i-2110.)/.76)**2)
    local[0,1]+=1.15*np.exp(-.5*((i-2122.85)/.85)**2)
    # Clear the crossover at the two contact transitions.
    if i==2109:local[:,1]+=[-.30,.30]
    if i==2123:local[:,1]+=[2.60,-2.60]
    W[i]=local@plate[i,:3,:3].T
u=U((x[:,[26,38]]-H[:,None]).mean(1)*.63+.37*(E-H[:,None]).mean(1))
u=U(u+.36*np.roll(u,1,0)+.36*np.roll(u,-1,0))
# Stay against the initial thumb for two more samples before seating in the curve.
u[2108]=U(.7*u[2108]+.3*u[2105])
u[2109]=U(.4*u[2109]+.6*u[2106])
uu=np.linspace(0.,1.,33)[:,None]
parabola=4*uu*(1-uu)
def arc(i,d,rounded=True):
    p=H[i]+np.array(d)[...,None]*u[i]
    # Keep original bow directions and arc lengths, with a soft bight at midpoint.
    dp=p[...,None,:]-E[i]
    n=U(dp)
    a=U(without(W[i],n))
    start=E[i,:,None,:]+uu*dp[...,None,:]
    sep=smooth((6.2-norm(dp))/4.)*1.9
    start-=parabola*np.sin(uu*2*np.pi)*(sep[...,None]*n)[...,None,:]
    step=parabola*a[...,None,:]
    low=np.zeros(a.shape[:-1]+(1,1))
    high=low+13.
    up=plate[i,:3,1]
    # Route each edge through its mount and up around the top lip.
    lift=np.array([0.,.49,.56,.56,.56,.56,.56,.52,.34,.2,.1,0.])
    R=plate[i,:3,:3]
    pressure=smooth((i-2098)/2)*smooth((2193-i)/3)
    for j in range(16):
        mid=(high+low)*.5
        part=start+step*mid
        q=(part[...,:12,:]-plate[i,:3,3])@R
        dy=np.maximum(0.,(.60+lift)-q[...,1])*smooth((8.86-np.hypot(q[...,0],q[...,2]))/.61)
        dy[...,0]=0.
        dy[...,1:3]=np.maximum(dy[...,1:3],(.6+lift[1:3])-q[...,1:3,1])
        part[...,:12,:]+=pressure*dy[...,None]*up
        short=(norm(np.diff(part,axis=-2)).sum(-1)<18.34)[...,None,None]
        low=np.where(short,mid,low)
        high=np.where(short,high,mid)
    c=np.concatenate((part[...,0,:,:],part[...,1,-2::-1,:]),axis=-2)
    p=mesh(c,i)
    rev=dot(p[...,64,:]-c[...,32,:],z['cord_verts'][i,64]-x[i,32])<0
    p=np.where(rev[...,None,None],p.reshape(c.shape[:-2]+(65,2,3))[...,::-1,:].reshape(p.shape),p)
    return c,p
def collision(t,p):
    return bool(t.overlap(tree(p,z['cord_tris'])))
def fit(i,t):
    d=np.linspace(4.12 if i==2124 else 5.2,-.4,25)
    c,p=arc(i,d)
    for k in range(len(d)):
        if collision(t,p[k]):break
    if k==0 or k==len(d)-1:
        print('boundary',i,k,flush=True)
    if k==0:return d[0]
    a,b=d[k],d[k-1]
    for j in range(8):
        m=.5*(a+b)
        if collision(t,arc(i,m)[1]):a=m
        else:b=m
    return b+.0025
ix=np.arange(2098,2193)
out={k:z[k][ix].copy() for k in ['cord','cord_verts']}
with (here/'tension.csv').open('w') as log:
    print('i,offset,tiperror,self,intersections,handDistance',file=log)
    for j,i in enumerate(ix):
        boy.track(i)
        v,f,dom=R()
        t=tree(v,f)
        d=fit(i,t) if i>=2102 else 0.
        c,p=arc(i,d)
        w=smooth((i-2098)/4)
        c=mix(x[i],c,w)
        # Orientation already included in arc() so the exact triangles are fitted.
        p=mix(z['cord_verts'][i],p,w)
        r=tree(p,z['cord_tris'])
        si=sum(abs(jj//2-k//2)>1 for jj,k in r.overlap(r))//2
        cross=len(t.overlap(r))
        near=min(abs(dist(t,np.vstack((c[23:42],p[46:84])))))
        pmed=(p-plate[i,:3,3])@plate[i,:3,:3]
        diskidx=sorted(set(b//2 for a,b in disk.overlap(tree(pmed,z['cord_tris'])) if 1<=b//2<=62))
        if diskidx: print('disk',i,diskidx,flush=True)
        if si:print('self',i,[(a//2,b//2) for a,b in r.overlap(r) if abs(a//2-b//2)>1][:6],flush=True)
        print(i,round(d,3),round(norm(c[32]-H[i]),3),si,cross,round(near,4),sep=',',file=log,flush=True)
        out['cord'][j]=c
        out['cord_verts'][j]=p
        if i%10==0:print(i,round(d,2),si,cross,round(near,4),flush=True)
np.savez_compressed(here/'strand.npz',i=ix,ids=A['ids'],b=A['b'][ix],**out)
