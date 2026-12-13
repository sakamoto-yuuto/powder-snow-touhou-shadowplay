"""Raised ink, note paper and a felt-tip marker. Coordinates are centimetres."""
import sys
sys.dont_write_bytecode=True
import numpy as np
from pathlib import Path
import argparse
def norm(v):return np.linalg.norm(v,axis=-1)
from math import pi
W,H=16.15,21.8
# Neutral fixtures. The first drawing is a tent, the second a pair of chevrons.
ONE=[[(205,224),(303,85),(401,224),(205,224)],[(303,85),(303,224)]]
TWO=[[(222,146),(306,86),(390,146)],[(222,242),(306,182),(390,242)]]
class Mesh:
    def __init__(self):
        self.p=[];self.t=[];self.v=[];self.id=[]
    def piece(self,p,t,g,c):
        self.t.extend(np.asarray(t)+len(self.p));self.p.extend(p)
        self.id.extend([g]*len(p));self.v.extend([c]*len(p))
    def box(self,x,y,z,w,d,h,g,c):
        p=[(x+i*w/2,y+j*d/2,z+k*h/2) for k in [-1,1] for j in [-1,1] for i in [-1,1]]
        faces=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(3,2,6,7),(2,0,4,6),(1,3,7,5)]
        self.piece(p,[v for a,b,c0,d0 in faces for v in [(a,b,c0),(a,c0,d0)]],g,c)
    def turn(self,rings,g,c,n=32):
        t=np.arange(n)*2*pi/n
        p=np.vstack([np.stack([r*np.cos(t),r*np.sin(t),np.full(n,z)],-1) for z,r in rings])
        f=[]
        for j in range(len(rings)-1):
            for i in range(n):
                a=j*n+i;b=j*n+(i+1)%n
                f.extend(((a,b,b+n),(a,b+n,a+n)))
        k=(len(rings)-1)*n
        f.extend([(0,i+1,i) for i in range(1,n-1)])
        f.extend([(k,k+i,k+i+1) for i in range(1,n-1)])
        self.piece(p,f,g,c)
    def save(self,name,**kw):
        np.savez_compressed(HERE/(name+'.npz'),verts=np.array(self.p,'f4'),tris=np.array(self.t,'u4'),
                             part=np.array(self.id,'i4'),value=np.array(self.v,'f4'),**kw)
def pen():
    m=Mesh()
    m.turn([(0,.011),(.09,.052),(.40,.079),(.57,.125),(.72,.13),(1.05,.30),(1.18,.36),
            (2,.36),(2.04,.372),(9.66,.372),(9.94,.386),(12.74,.385),(13.64,.38),(13.84,.35),(14.0,.24),(14.03,.13)],0,0.)
    m.turn([(1.18,.363),(1.32,.37)],1,1.)
    m.turn([(9.8,.396),(10.04,.40)],1,1.)
    m.turn([(13.08,.405),(13.30,.405)],1,1.)
    m.box(.43,0,11.83,.13,.22,2.6,2,0.)
    m.box(.47,0,10.56,.16,.22,.24,2,0.)
    m.save('pen',tip=np.zeros(3,'f4'),tail=np.array([0,0,14.03],'f4'),grip=np.array([0,0,6.25],'f4'),radius=np.float32(.372))
def ink(m,raw,n):
    tr=[]
    for i,path in enumerate(raw):
        v=np.array(path,float)
        p=np.stack([(v[:,0]-303)*(.052 if n==1 else .054),(170-v[:,1])*.054],-1)
        tr.append(p)
    marks=[];entry=[];points=[];distance=0;first=len(m.t)
    for i,p in enumerate(tr):
        if i:
            distance+=.43+.075*norm(tr[i-1][-1]-p[0])
        for j,(a,b) in enumerate(zip(p,p[1:])):
            l=norm(b-a)
            for k in range(int(np.ceil(l/.13))):
                div=int(np.ceil(l/.13))
                a1=a+(b-a)*k/div
                b1=a+(b-a)*(k+1)/div
                t=(j+(k+.5)/div)/(len(p)-1)
                r=(.106 if n==1 else .082)*(.74+.31*np.sin(pi*t)**.6+.09*np.sin(2*pi*t+i))
                u=(b-a)/l
                v=np.array([-u[1],u[0]])
                s=[a1-r*u*.6-r*v,b1+r*u*.6-r*v,b1+r*u*.6+r*v,a1-r*u*.6+r*v]
                for flip in [1.,-1.]:
                    m.piece([(x*flip,-.187*flip,z) for x,z in s],[(0,1,2),(0,2,3)],n+1,0.)
                if j==0 and k==0:entry.append((distance,len(m.t)-4,*a1,i))
                distance+=l/div
                entry.append((distance,len(m.t),*b1,i))
    a=np.array(entry)
    a[:,0]/=distance
    return first,a
def paper():
    m=Mesh()
    m.box(0,0,0,W,.26,H,0,0.)
    m.box(0,-.139,-.03,W-.66,.046,H-.74,1,1.)
    m.box(0,.139,-.03,W-.66,.046,H-.74,1,1.)
    # The small top seam keeps the sheet visible over white.
    for flip in [-1.,1.]:
        m.box(0,.167*flip,H/2-.79,W-.66,.027,.085,0,0.)
    n=len(m.t)
    ia,a=ink(m,ONE,1)
    ib,b=ink(m,TWO,2)
    m.save('paper',base_count=np.int32(n),stroke1=a.astype('f4'),stroke2=b.astype('f4'),
           width=np.float32(W),height=np.float32(H),front=np.array([0,-.162,0],'f4'))
    print('page',len(m.p),len(m.t),n,ia,ib)
if __name__=='__main__':
    cli=argparse.ArgumentParser(description="Build two neutral geometry fixtures without a character rig.")
    cli.add_argument("output",type=Path)
    HERE=cli.parse_args().output.resolve()
    HERE.mkdir(parents=True,exist_ok=False)
    pen();paper()
