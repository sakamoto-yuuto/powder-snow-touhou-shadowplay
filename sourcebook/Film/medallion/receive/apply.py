"""Overlay the receive-only arm take on a compatible child performance dictionary."""
import numpy as np
from pathlib import Path
here=Path(__file__).resolve().parent
def receive(original):
    """Return a shallow copy and a new B quaternion array. All other channels are shared."""
    package=dict(original)
    with np.load(here/'arms.npz') as p:
        local=p['frames']-int(package['start_frame'])
        if not np.array_equal(local,p['local']) or int(package['fps'])!=60:
            raise ValueError('Expected child take at 60 Hz, start_frame 24360')
        package['b']=package['b'].copy()
        package['b'][np.ix_(local,p['bones'])]=p['q']
    return package
if __name__=='__main__':
    import hashlib
    pack=dict(np.load(here/'study.npz'))
    for version in ('Q3','Q4'):
        src=dict(np.load(here.parent/'acting'/(version+'.npz')))
        target=receive(src)
        for k in src:
            if k!='b':assert np.array_equal(target[k],src[k])
        assert np.array_equal(target['b'],pack['b'])
        changed=np.flatnonzero(np.any(target['b']!=src['b'],axis=(1,2)))
        assert np.array_equal(changed,np.arange(1609,2118))
        for k in ('b_loc','medal','cord','cord_verts'):
            assert np.array_equal(target[k][changed],pack[k][changed])
        assert np.array_equal(target['b'][:,np.r_[0:7,10:14,17:27,42]],src['b'][:,np.r_[0:7,10:14,17:27,42]])
        assert np.array_equal(target['b'][round((441.08333-406)*60):,np.r_[14:17,43:58]],src['b'][round((441.08333-406)*60):,np.r_[14:17,43:58]])
        assert np.min(np.sum(target['b'][1:]*target['b'][:-1],axis=-1))>0.
        print(version,'verified frames',len(changed),changed[[0,-1]]+int(src['start_frame']))
    for name in ('arms.npz','detail.py'):
        print(name,hashlib.sha256((here/name).read_bytes()).hexdigest())
