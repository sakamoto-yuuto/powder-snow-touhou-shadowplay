"""Inspect the real hand surfaces against the thin stem centre line."""
import numpy as np
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parents[1]/'look'),str(HERE.parent)]
from core import load,actors
from race import run, twig

def hand(who):
    m=load(actors[who]+'.npz')
    part=next(i for i,name in enumerate(m['mesh_names']) if 'Hand.R.Skin' in name)
    a,b=m['vert_offsets'][part:part+2]
    weights=m['weights'][a:b]
    ids=m['ids'][a:b]
    verts=m['verts'][a:b]
    dom=ids[np.arange(len(ids)),weights.argmax(axis=1)]
    chunks=[]
    for j in np.unique(ids):
        w=(weights*(ids==j)).sum(1)
        n=np.nonzero(w>0)[0]
        if len(n): chunks.append((j,n,np.c_[verts[n],np.ones(len(n))]*w[n,None]))
    def geometry(p,frame):
        points=np.zeros_like(verts,dtype=float)
        for j,n,v in chunks:
            points[n]+=v@p.skin[j,:3].T
        rel=(points-frame[:3,3])@frame[:3,:3]
        rel[:,2]-=np.clip(rel[:,2],-6.,35.)
        d=np.linalg.norm(rel,axis=1)
        i=np.argmin(d)
        return d[i],dom[i],(points[i]-frame[:3,3])@frame[:3,2],np.array([d[dom==j].min() for j in range(43,58)])
    return geometry

if __name__=='__main__':
    g=run(441.,'G')
    print("grip",hand('G')(g,twig(g)))
    geom=hand('B')
    for t in np.arange(445.208,445.355,.004):
        g,b=run(t,'G'),run(t,'B')
        d,j,z,_=geom(b,twig(g))
        print(f"{t:.4f}  stem-hand surface {d:.3f}  bone {j}  axial {z:.2f}")
