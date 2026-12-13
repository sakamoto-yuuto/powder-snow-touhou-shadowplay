"""Audit contact time, finger side, pickup and trajectory with 60 Hz samples."""
from probe import *
import ctypes as ct
take=dict(np.load(here/'study.npz'))
F=np.arange(index(432.7),index(441.37)+1,dtype=int)
def audit(a,t):
    A,O=links(a)
    P=np.ascontiguousarray(np.concatenate([A[F],O[F,...,None]],axis=3),dtype='f')
    pts,ids,W=cloud(a.r,t)
    pts=np.ascontiguousarray(pts);ids=np.ascontiguousarray(ids);W=np.ascontiguousarray(W)
    dll=ct.CDLL(str(here/'contact.dll'))
    result=np.full((len(F),27),99.,dtype='f')
    dll.audit(len(F),len(pts),27 if t=='.L' else 43,*[ct.c_void_p(v.ctypes.data) for v in [P,pts,ids,W,result]])
    return result
def bounds(flags):
    if not np.any(flags):return []
    idx=np.flatnonzero(flags)
    return [(round(float(T[F[v[0]]]),3),round(float(T[F[v[-1]]]),3)) for v in np.split(idx,np.flatnonzero(np.diff(idx)>1)+1)]
def main():
    results={}
    for tag,r,q in [('original','B',source),('giver','G',source),('new','B',take)]:
        a=rig(r,q)
        for s,t in sides:
            d=audit(a,t)
            results[tag+t]=d
            time=T[F]
            held=(time>=434.17)&(time<=440.57)
            print(tag,t,'grip per plane range',np.array([np.min(d[held,11:14],axis=0),np.max(d[held,11:14],axis=0)]).round(4))
            print('tip cover',d[held,24:27].max(axis=0).round(3),'nearest',d[np.flatnonzero(held)[0],14:23].round(3))
            print('thumb .5mm',bounds(np.abs(d[:,11])<.05),'index .5mm',bounds(np.abs(d[:,12])<.05))
            print('touch <.5mm',bounds(d[:,6]<.05),'overlaps >.20mm',bounds(d[:,6]<-.02))
            print('worst overlap',T[F[d[:,6].argmin()]],d[d[:,6].argmin(),6:11].round(4))
            if tag=='new':
                w=norm(rotvec(a['hand'+t]))[F]
                v=norm(rotvec(tr(a.q[:-1])@a.q[1:]))[F]
                for lo,hi in ((432.8,436.),(436.,440.6),(440.6,441.30)):
                    m=(time>=lo)&(time<hi)
                    print('window',lo,hi,'wrist max',round(w[m].max(),3),'speed max',round(v[m].max(),3))
                for j in np.where(((time>433.53)&(time<434.24)|(time>440.60)))[0][::3]:
                    print(round(time[j],3),'touch',d[j,:5].round(3),'signed',d[j,11:14].round(3))
    np.savez_compressed(here/'contact.npz',frames=F+24360,**results)
if __name__=='__main__':main()
