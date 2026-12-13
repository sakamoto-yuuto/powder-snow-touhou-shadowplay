"""Current Q3 grip in medal-local coordinates. 60 Hz, centimetres."""
import sys,os
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from fk import *
from grip import diskdist
from scipy.spatial import cKDTree
source=read('medallion/acting/Q3.npz')
def cloud(r,side):
    a=read('summer/couture/'+r+'.npz')
    n=list(a['mesh_names']).index(r+' · Hand'+side+'.Skin')
    w=slice(*a['vert_offsets'][n:n+2])
    return a['verts'][w].astype('f'),a['ids'][w].astype('i'),a['weights'][w].astype('f')
def rig(r='B',src=source):
    b=Rig(r)
    b.q=mat(src[r.lower()]);b.loc=src[r.lower()+'_loc'].astype(float);b.solve()
    return b
index=lambda t:round((t-406.)*60)
pin=source['medal'][:,:3,3].astype(float)
M=source['medal'][:,:3,:3].astype(float)
def links(a):
    A=tr(M)[:,None]@a.world@tr(a.R)
    O=mv(tr(M)[:,None],a.pos-pin[:,None])-mv(A,a.H)
    return A,O
def skin(m,i,hand):
    A,O=m
    p,ids,w=hand
    out=np.zeros_like(p)
    for k in range(4):
        j=ids[:,k]
        out+=w[:,k,None]*(mv(A[i,j],p)+O[i,j])
    return out
def inspect(r='B',src=source):
    a=rig(r,src);m=links(a)
    for s,t in sides:
        hand=cloud(r,t)
        j=0 if s>0 else 1
        digits=(hand[1][:,0]-27-j*16)//3
        print(r,t,'thumb...little signed distances, nearest thumb and index, wrist bend, elbow angle, wrist pos')
        for time in [433.53,433.68,433.76,433.83,433.87,433.93,434.0,434.17,434.31,434.4,434.45,434.5,434.62,434.78,435.1,435.66,436.2,437.]:
            i=index(time)
            p=skin(m,i,hand);d=diskdist(p)
            ids=[np.where(digits==k)[0][d[digits==k].argmin()] for k in range(5)]
            wrist=norm(rotvec(a['hand'+t][i]))
            W=a.p('hand'+t)[i];H=a.p('upper_arm'+t)[i];E=a.p('forearm'+t)[i]
            elbow=np.rad2deg(np.arccos(dot(unit(E-H),unit(W-E))))
            print(f'{time:.2f}',d[ids].round(3),p[ids[:2]].round(2).ravel(),round(wrist,1),round(elbow,1),(M[i].T@(W-pin[i])).round(1))
if __name__=='__main__':
    print('pid',os.getpid())
    inspect();inspect('G')
    q2=read('medallion/acting/Q2.npz')
    for k in ('g','b'):
        delta=np.abs(source[k]-q2[k]).max(axis=(1,2))
        print(k,'component max diff Q2 v Q3',delta[(T>=432.25)&(T<=436.5)].max())
