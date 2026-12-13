"""Apply the boy's short wind-up overlay to the frozen 60 fps child take."""
from pathlib import Path
import numpy as np
import hashlib

here=Path(__file__).resolve().parent
source=here.parent/'final'/'both.npz'
expected='084de2a43f96607ffc33867fed8f6af6ec491a0978b65ec78da9b6fb65db296f'

def grasp(original):
    """Return a new dictionary. Only b, cord and cord_verts are copied."""
    q=dict(original)
    if int(q['fps'])!=60 or int(q['start_frame'])!=24360:
        raise ValueError('Expected 60 fps child take starting at frame 24360')
    with np.load(here/'strand.npz') as p:
        i=p['i']
        if not np.array_equal(i,np.arange(2098,2193)):raise ValueError('Ribbon range')
        if not np.array_equal(p['ids'],np.r_[7:10,27:42]):raise ValueError('Left-arm bone ids')
        for k in ('b','cord','cord_verts'):
            q[k]=q[k].copy()
        q['b'][np.ix_(i,p['ids'])]=p['b']
        q['cord'][i]=p['cord']
        q['cord_verts'][i]=p['cord_verts']
    return q

if __name__=='__main__':
    assert hashlib.sha256(source.read_bytes()).hexdigest()==expected
    with np.load(source) as f:src=dict(f)
    q=grasp(src)
    for k in src:
        if k not in ('b','cord','cord_verts'):assert np.array_equal(q[k],src[k])
        else:
            rows=np.flatnonzero(np.any(q[k]!=src[k],axis=tuple(range(1,q[k].ndim))))
            print(k,'changed',len(rows),'first/last',rows[[0,-1]]+24360)
            assert np.all((rows>2098)&(rows<=2192))
            assert np.isfinite(q[k][rows]).all()
    assert np.array_equal(q['b'][:,:7],src['b'][:,:7])
    assert np.array_equal(q['b'][:,np.r_[10:27,42:58]],src['b'][:,np.r_[10:27,42:58]])
    assert np.array_equal(q['cord'][:,[0,64]],src['cord'][:,[0,64]])
    assert np.min(np.sum(q['b'][1:]*q['b'][:-1],axis=-1))>0.
    c=q['cord'][2102:2193]
    L=np.linalg.norm(np.diff(c,axis=1),axis=2).reshape(len(c),2,32).sum(2)
    print('arc cm',L.min(),L.max())
    assert np.max(np.abs(L-18.34))<.001
    print('sha256',hashlib.sha256((here/'strand.npz').read_bytes()).hexdigest())
