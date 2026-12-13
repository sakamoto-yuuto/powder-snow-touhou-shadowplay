"""Freeze the one-handed carry, counter-swing, and the boy's receive take at 60 Hz."""
from pathlib import Path
import sys,hashlib,json,os
import numpy as np
here=Path(__file__).resolve().parent
src=here.parent/'acting'/'Q4.npz'
take=here.parent/'receive'
sys.path.insert(0,str(take))
from apply import receive
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(src)=='6a3b2ed29739049d7b4af08eeadb408c6f3500e34998927f5e0e55ed2f6cf402'
assert digest(take/'arms.npz')=='1b7ee05d47a358aa98f79ffdd8b24183235d60f894e9ebd63d65df06a5567a53'
q4=dict(np.load(src))
p=receive(q4)
with np.load(take/'arms.npz') as a:
    bone=a['bones']
    intervals=a['local']
    assert np.array_equal(a['q'],p['b'][np.ix_(intervals,bone)])
s=here/'both.tmp.npz'
np.savez_compressed(s,**p)
with np.load(s) as v:
    for k in v.files:
        if k!='b':assert np.array_equal(v[k],q4[k]),k
        assert np.isfinite(v[k]).all()
    diff=np.any(v['b']!=q4['b'],axis=2)
    mask=np.zeros_like(diff)
    mask[np.ix_(intervals,bone)]=True
    assert not diff[~mask].any()
    frames=np.flatnonzero(diff.any(axis=1))+int(q4['start_frame'])
    assert np.array_equal(frames,np.arange(25969,26478))
    for a in ('b','g'):
        assert abs(np.linalg.norm(v[a],axis=-1)-1.).max()<1.e-5
        assert np.min(np.sum(v[a][1:]*v[a][:-1],axis=-1))>0.
dest=here/'both.npz';os.replace(s,dest)
report=dict(acting=digest(src),arms=digest(take/'arms.npz'),composite=digest(dest),fps=int(p['fps']),sample_count=len(p['b']),changed_bones=bone.tolist(),affected_frames=[int(frames[0]),int(frames[-1])],unchanged=[k for k in p if k!='b'])
print(report)
(here/'both.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
