"""Blender 5.2.2 actual triangles. Full cloth pass, close paper and hand-contact windows."""
from mathutils.bvhtree import BVHTree
from mathutils import Quaternion
from pathlib import Path
import numpy as np,sys,time,os
here=Path(__file__).resolve().parent
root=here.parent.parent
read=lambda x:dict(np.load(x))
z=read(here/'study.npz')
if 'Q4' in sys.argv:
    other=read(here.parent/'acting'/'Q4.npz')
    assert np.array_equal(other['medal'][1608:2119],z['medal'][1608:2119])
    z['g']=other['g'];z['g_loc']=other['g_loc']
med=read(root/'props/medal.npz')
def tree(P,F):
    return BVHTree.FromPolygons(P.tolist(),F.tolist(),all_triangles=True)
disk=tree(med['verts'],med['tris'][med['part'][med['tris'][:,0]]<2])
class Body:
    def __init__(self,r):
        self.name=r
        d=self.d=read(root/'summer'/'couture'/(r+'.npz'))
        self.rest=d['rest'].astype(float);self.inv=np.linalg.inv(self.rest)
    def track(self,i):
        d=self.d;r=self.name
        q=np.broadcast_to(np.eye(4),self.rest.shape).copy()
        q[:,:3,:3]=[np.array(Quaternion(t).normalized().to_matrix()) for t in z[r.lower()][i]]
        q[0,:3,3]=z[r.lower()+'_loc'][i]
        m=self.rest@q@self.inv
        for j,k in enumerate(d['parents']):
            if k>=0:m[j]=m[k]@m[j]
        self.world=np.linalg.inv(z['medal'][i].astype(float))@m
    def group(self,names,forearm=False):
        d=self.d;part=[];idx=[];count=0
        for j,n in enumerate(d['mesh_names']):
            if not n[4:].startswith(names):continue
            a,b=d['vert_offsets'][j:j+2];l,r=d['tri_offsets'][j:j+2]
            tri=d['tris'][l:r].astype(int)
            if forearm:
                elbow=self.rest[8 if n.endswith('.L') else 15,2,3]
                tri=tri[d['verts'][tri,2].max(1)<elbow+5.]
            part.append(tri-a+count)
            idx.append(np.arange(a,b));count+=b-a
        I=np.concatenate(idx);F=np.vstack(part)
        ids=d['ids'][I];weights=d['weights'][I];V=d['verts'][I]
        sets=[]
        for j in np.unique(ids):
            w=np.where(ids==j,weights,0).sum(1);k=np.flatnonzero(w>0)
            if len(k):sets.append((j,k,np.c_[V[k],np.ones(len(k))]*w[k,None]))
        def deform():
            v=np.zeros_like(V,dtype=float)
            for j,k,p in sets:v[k]+=p@self.world[j,:3].T
            return v,F,ids[:,0].astype(int)
        return deform
def overlap(A,B):
    if not len(A[1]) or not len(B[1]):return 0
    a,b=A[0],B[0]
    lo=np.maximum(a.min(0),b.min(0))-.01
    hi=np.minimum(a.max(0),b.max(0))+.01
    if np.any(lo>hi):return 0
    def box(obj):
        p,f=obj[:2];close=np.all((p>=lo)&(p<=hi),axis=1)
        # Keep crossing triangles conservatively by broadening the box.
        tri=p[f];take=f[np.all(tri.min(1)<hi,axis=1)&np.all(tri.max(1)>lo,axis=1)]
        if len(take)==0:return None
        pts,tris=np.unique(take.ravel(),return_inverse=True)
        return tree(p[pts],tris.reshape(-1,3))
    x=box(A);y=box(B)
    return len(x.overlap(y)) if x and y else 0
def paper(hand):
    p,f=hand[:2]
    near=(np.abs(p[:,1])<1.2)&(np.linalg.norm(p[:,[0,2]],axis=1)<9.)
    face=f[near[f].any(1)]
    if not len(face):return 0
    v,t=np.unique(face.ravel(),return_inverse=True)
    hits=tree(p[v],t.reshape(-1,3)).overlap(disk)
    if hits and 'where' in sys.argv:
        fids=np.array(hits)[:,0]
        points=p[face[fids].ravel()]
        print('overlap geometry',np.unique(hand[2][face[fids].ravel()]).tolist(),points.mean(0).round(4),
              np.percentile(points[:,1],[0,100]).round(4),'radius',np.percentile(np.linalg.norm(points[:,[0,2]],axis=1),[0,100]).round(4))
    return len(hits)
def between(hand,joint):
    p,f,ids=hand
    group=(ids[f]-joint)//3
    trees=[]
    for j in range(5):
        face=f[(group==j).all(1)]
        v,t=np.unique(face.ravel(),return_inverse=True)
        trees.append(tree(p[v],t.reshape(-1,3)))
    return [(j+1,k+1,len(hits)) for j in range(5) for k in range(j) if (hits:=trees[j].overlap(trees[k]))]
boy=Body('B');girl=Body('G')
arms=boy.group(('Arms.L','Arms.R'),True)
clothes=boy.group(('Henley · soft','Shorts'))
boys=[boy.group('Hand.'+s+'.') for s in 'LR']
girls=[girl.group('Hand.'+s+'.') for s in 'LR']
sample=[432.8,433.,433.28,433.45,433.53,433.6,433.65,433.72,433.8,433.85,433.9,
        433.97,434.04,434.13,434.23,434.36,434.42,434.46,434.55,434.65,434.78,435.13,
        435.42,435.83,436.33,437.,438.,439.,439.48,440.12,440.62,440.72,440.81,440.9,
        441.02,441.09,441.15,441.21,441.29]
sx=set(round(t*60)-24360 for t in sample)
full='full' in sys.argv
frames=range(1608,2119) if full else sorted(sx)
onpaper=[]
def pad(hand,j):
    p,f,ids=hand
    result=[]
    for k in range(3):
        cand=p[(ids==27+16*j+2+3*k)&(p[:,0]**2+p[:,2]**2<7.71**2)]
        if not len(cand):
            result.append(99.)
            continue
        y=cand[:,1]*(1. if k else -1.)
        close=(y>=0)&(y<=y.min()+.05)
        result.append(min((disk.find_nearest(v.tolist())[3] for v in cand[close]),default=99.)*10.)
    return result
if 'Q4' in sys.argv:
    sx=set(range(25990-24360,26117-24360))
    frames=sorted(sx)
stats=dict(arms=0,paper=0,fingers=0,hands=0,children=0,cord=0)
print('PID',os.getpid(),len(frames),'frames',flush=True)
for i in frames:
    t=406+i/60;boy.track(i)
    if (h:=overlap(arms(),clothes())):stats['arms']+=1;print(round(t,3),'arms',h,flush=True)
    hands=[fn() for fn in boys]
    for j,hand in enumerate(hands):
        if (h:=paper(hand)):stats['paper']+=1;print(round(t,3),'paper',j,h,flush=True)
        if i in sx and (h:=between(hand,27+16*j)):stats['fingers']+=1;print(round(t,3),'fingers',j,h,flush=True)
    if 433.6<t<=441.1:onpaper.append([t,*pad(hands[0],0),*pad(hands[1],1)])
    if i in sx:
        if (h:=overlap(*hands)):stats['hands']+=1;print(round(t,3),'hands',h,flush=True)
        if t<435.3:
            girl.track(i);others=[fn() for fn in girls]
            for j in range(2):
                for k in range(2):
                    if (h:=overlap(hands[j],others[k])):stats['children']+=1;print(round(t,3),'children',j,k,h,flush=True)
        cord=((z['cord_verts'][i]-z['medal'][i,:3,3])@z['medal'][i,:3,:3],z['cord_tris'])
        for j,H in enumerate(hands):
            if (h:=overlap(H,cord)):stats['cord']+=1;print(round(t,3),'cord',j,h,flush=True)
a=np.array(onpaper)
b=a[(a[:,0]>=434.15)&(a[:,0]<=440.6),1:]
print('actual nearest triangles pad mm',np.percentile(b,[0,50,100],axis=0).round(4))
np.savetxt(here/('pad_Q4.csv' if 'Q4' in sys.argv else ('pad_all.csv' if full else 'pad.csv')),a,delimiter=',',fmt='%.6f',header='second,L_thumb_mm,L_index_mm,L_middle_mm,R_thumb_mm,R_index_mm,R_middle_mm',comments='')
print('report',stats,flush=True)
