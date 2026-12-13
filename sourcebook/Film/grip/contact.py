"""Exact triangle overlap, including hand self contacts and forearm against the chest."""
import sys,json
from pathlib import Path
home=Path(__file__).resolve().parent
sys.dont_write_bytecode=True;sys.path.insert(0,str(home))
from replay import *
from mathutils.bvhtree import BVHTree
from collections import Counter
def bvh(p,t):
    used,idx=np.unique(t.ravel(),return_inverse=True)
    return BVHTree.FromPolygons(p[used].tolist(),idx.reshape(-1,3).tolist(),all_triangles=True)
def inside(p,t,lo,hi):
    hit=np.all((p>=lo)&(p<=hi),axis=1)
    return hit[t].any(1)
def contact(tag):
    D,Q,V,G,M,C,W=load(tag)
    T=D['tris'];m=M['tris'];N=D['mesh_names'].tolist();tv=D['vert_offsets'];tt=D['tri_offsets']
    dk=D['ids'][:,0].astype('i')
    group=np.where(dk>=43,1+(dk-43)//3,0)
    def names(ix):return np.array(N)[np.searchsorted(tt,ix,'right')-1]
    A=bvh(W,m)
    vi=np.flatnonzero(inside(V,T,W.min(0)-3.,W.max(0)+3.))
    hits=np.asarray(A.overlap(bvh(V,T[vi])),int)
    hit_mic={}
    if len(hits):
        hit_mic=Counter(names(vi[hits[:,1]]))
    main=N.index(tag+'.Hand.R.'+('Skin' if tag=='Y' else 'Glove'))
    ab=tv[main:main+2];v=V[slice(*ab)];ix=np.arange(*tt[main:main+2])
    vi2=ix[(group[T[ix]].max(1)>0)|(dk[T[ix]]==16).any(1)]
    H=bvh(V,T[vi2])
    def selfhit(V):
        A=bvh(V,T[vi2])
        f=np.array(A.overlap(A),int).reshape(-1,2)
        f=f[f[:,0]<f[:,1]]
        m,n=vi2[f[:,0]],vi2[f[:,1]]
        ok=~(T[m,:,None]==T[n,None,:]).any((1,2))
        m,n=m[ok],n[ok]
        g=np.median(group[T[m]],1).astype('i')
        h=np.median(group[T[n]],1).astype('i')
        pairs=Counter(f'{min(u,w)}-{max(u,w)}' for u,w in zip(g,h))
        examples=[(int(i),int(j)) for i,j in zip(m[:4],n[:4])]
        return dict(count=len(m),by_pair=dict(pairs),examples=examples)
    closed=selfhit(V)
    rest=selfhit(D['verts'])
    sel=((dk>=15)&(dk<=16))|(dk>=43)
    arm_id=np.flatnonzero(sel[T].all(1))
    lo=V[T[arm_id]].min((0,1));hi=V[T[arm_id]].max((0,1))
    torso_id=np.flatnonzero(inside(V,T,lo-2,hi+2)&(~(sel|(dk==14)))[T].all(1))
    arm=bvh(V,T[arm_id]);torso=bvh(V,T[torso_id])
    h=np.array(arm.overlap(torso),int)
    crossed=Counter()
    if len(h):
        crossed=Counter(a+' / '+b for a,b in zip(names(arm_id[h[:,0]]),names(torso_id[h[:,1]])))
    fingers={}
    for j,part in enumerate(('palm','thumb','index','middle','ring','little')):
        sub=v[group[slice(*ab)]==j]
        dis=np.array([A.find_nearest(q)[-1] for q in sub])
        fingers[part]={'min_cm':float(dis.min()),'n_below_1mm':int((dis<.1).sum())}
    lip=Q['mouth']
    dist=float(A.find_nearest(lip)[-1])
    F=dict(mic_contacts=dict(hit_mic),skin_self=closed,skin_rest=rest,arm_torso=dict(crossed),gap=fingers,
                    tip_lip_cm=float(np.linalg.norm(Q['tip']-lip)),nearest_lip_cm=dist)
    print(tag,F,flush=True)
    return F
if __name__=='__main__':
    result={t:contact(t) for t in 'YR'}
    (home/'contacts.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
