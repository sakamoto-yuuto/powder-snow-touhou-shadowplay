"""Keep the two-handed catch and the boy's physically held cord in a single delivery take."""
from pathlib import Path
from hashlib import sha256
import numpy as np, json, sys, os
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]))
from medallion.strand.apply import grasp
def digest(p):return sha256(p.read_bytes()).hexdigest()
src=here/'both.npz'
patch=here.parent/'strand'/'strand.npz'
assert digest(src)=='084de2a43f96607ffc33867fed8f6af6ec491a0978b65ec78da9b6fb65db296f'
assert digest(patch)=='82a4434b29dfbc86ff8be40c591642949d3b315f1d98f7569d30445924afd852'
original=dict(np.load(src))
q=grasp(original)
dest=here/'souvenir.npz'
tmp=dest.with_suffix('.next.npz')
np.savez_compressed(tmp,**q)
changed={}
with np.load(tmp) as p:
    for k,m in original.items():
        if k not in ('b','cord','cord_verts'):assert np.array_equal(m,p[k]),k
        else:
            ids=np.flatnonzero(np.any(m!=p[k],axis=tuple(range(1,m.ndim))))
            assert len(ids)==(47 if k=='b' else 94)
            assert np.all((ids>2098)&(ids<=2192))
            assert np.all(np.isfinite(p[k]))
            changed[k]=[int(len(ids)),int(ids[0]+24360),int(ids[-1]+24360)]
    assert np.array_equal(p['cord'][:,[0,64]],original['cord'][:,[0,64]])
    assert np.array_equal(p['b'][:,np.r_[0:7,10:27,42:58]],original['b'][:,np.r_[0:7,10:27,42:58]])
os.replace(tmp,dest)
record={'both':digest(src),'strand':digest(patch),'sha256':digest(dest),'changes':changed}
print(record)
dest.with_suffix('.json').write_text(json.dumps(record,indent=2))
