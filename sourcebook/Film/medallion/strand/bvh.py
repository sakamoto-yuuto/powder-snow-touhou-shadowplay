"""Hand and ribbon intersections on the actual meshes in world coordinates."""
from mathutils.bvhtree import BVHTree
from mathutils import Quaternion
from pathlib import Path
import numpy as np,sys,time,os
here=Path(__file__).resolve().parent
root=here.parent.parent
read=lambda x:dict(np.load(x))
z=read(here.parent/'final'/'both.npz')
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
        self.world=m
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

import csv
boy=Body('B')
R=boy.group('Hand.R.')
L=boy.group('Hand.L.')
patch='patch' in sys.argv
tag='edit' if patch else 'original'
if patch:
    q=read(here/'strand.npz')
    for k in ['cord','cord_verts']:
        z[k][q['i']]=q[k]
    if 'b' in q:z['b'][np.ix_(q['i'],q['ids'])]=q['b']
frames=np.arange(2094,2203)
cache=[]
def dist(tree,v):
    res=[]
    for p in v:
        h,n,j,d=tree.find_nearest(p)
        res.append(d if (p-np.array(h))@np.array(n)>0 else -d)
    return np.array(res)
if __name__=='__main__':
 with (here/(tag+'.csv')).open('w',newline='') as file:
    w=csv.writer(file)
    w.writerow(['idx','sec','right','left','first','last','bones','depth','d32','dMin','sMin','nearL','self','halfA','halfB','width'])
    for i in frames:
        boy.track(i)
        v,f,dom=R()
        if not patch:cache.append(v.astype('f'))
        t=tree(v,f)
        c=z['cord'][i];p=z['cord_verts'][i];r=tree(p,z['cord_tris'])
        pL,fL,_=L();l=tree(pL,fL)
        pairs=np.array(t.overlap(r)).reshape(-1,2).astype(int)
        lp=len(l.overlap(r))
        ids=np.unique(dom[f[pairs[:,0],0]]).tolist()
        first,last=(pairs[:,1].min()//2,pairs[:,1].max()//2) if len(pairs) else (-1,-1)
        s=dist(t,np.vstack((c,p)))
        a=np.abs(s[:65])
        nl=np.min(np.abs(dist(l,p)))
        si=sum(abs(j//2-k//2)>1 for j,k in r.overlap(r))//2
        lengths=np.linalg.norm(np.diff(c,axis=0),axis=1)
        width=np.linalg.norm(p[1::2]-p[::2],axis=1)
        row=[i,round(i/60+406,4),len(pairs),lp,first,last,'_'.join(map(str,ids)),*np.round([min(s),s[32],min(abs(s)),np.argmin(a),nl],4),si,round(sum(lengths[:32]),4),round(sum(lengths[32:]),4),round(min(width),4)]
        w.writerow(row)
        if i%8==0:print(*row,flush=True)
 if not patch:np.savez(here/'hands.npz',i=frames,v=cache,f=f,d=dom)
 print('Checked',len(frames),tag)
